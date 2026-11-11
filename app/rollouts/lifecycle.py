"""Rollout lifecycle state machine, validation rules, and transition service."""

from __future__ import annotations

import enum
import logging
from datetime import datetime, timezone
from typing import Any, List, Optional, Set

from fastapi import HTTPException, status
from pydantic import BaseModel, ConfigDict, Field, computed_field, model_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.models import AdminUser
from app.rollouts.db_models import RolloutLifecycleTransitionRecord, RolloutRecord
from rampart.chronicle.models import EventType, EvidenceKind
from rampart.chronicle.repository import ChronicleRepository

logger = logging.getLogger(__name__)


class RolloutLifecycleState(str, enum.Enum):
    """Explicit operational rollout lifecycle states."""

    DRAFT = "DRAFT"
    GATE_EVALUATED = "GATE_EVALUATED"
    ACTIVE = "ACTIVE"
    PAUSED = "PAUSED"
    SUCCESSFULLY_COMPLETED = "SUCCESSFULLY_COMPLETED"
    STOPPED = "STOPPED"
    ROLLED_BACK = "ROLLED_BACK"
    CANCELLED = "CANCELLED"


# Terminal states cannot be transitioned out of
TERMINAL_STATES: Set[str] = {
    RolloutLifecycleState.SUCCESSFULLY_COMPLETED.value,
    RolloutLifecycleState.STOPPED.value,
    RolloutLifecycleState.ROLLED_BACK.value,
    RolloutLifecycleState.CANCELLED.value,
}

# Explicit state transition rules
VALID_LIFECYCLE_TRANSITIONS: dict[str, Set[str]] = {
    RolloutLifecycleState.DRAFT.value: {
        RolloutLifecycleState.GATE_EVALUATED.value,
        RolloutLifecycleState.CANCELLED.value,
    },
    RolloutLifecycleState.GATE_EVALUATED.value: {
        RolloutLifecycleState.ACTIVE.value,
        RolloutLifecycleState.DRAFT.value,
        RolloutLifecycleState.CANCELLED.value,
    },
    RolloutLifecycleState.ACTIVE.value: {
        RolloutLifecycleState.PAUSED.value,
        RolloutLifecycleState.SUCCESSFULLY_COMPLETED.value,
        RolloutLifecycleState.STOPPED.value,
        RolloutLifecycleState.ROLLED_BACK.value,
    },
    RolloutLifecycleState.PAUSED.value: {
        RolloutLifecycleState.ACTIVE.value,
        RolloutLifecycleState.STOPPED.value,
        RolloutLifecycleState.ROLLED_BACK.value,
    },
    RolloutLifecycleState.SUCCESSFULLY_COMPLETED.value: set(),
    RolloutLifecycleState.STOPPED.value: set(),
    RolloutLifecycleState.ROLLED_BACK.value: set(),
    RolloutLifecycleState.CANCELLED.value: set(),
}


class RolloutLifecycleTransitionRequest(BaseModel):
    """Payload to perform an explicit lifecycle transition on a rollout."""

    model_config = ConfigDict(extra="ignore")

    to_state: Optional[RolloutLifecycleState] = Field(default=None, description="Target lifecycle state")
    target_state: Optional[RolloutLifecycleState] = Field(default=None, description="Alias for to_state")
    reason: Optional[str] = Field(default=None, max_length=500, description="Optional operational context or rationale")

    @model_validator(mode="before")
    @classmethod
    def resolve_state(cls, data: Any) -> Any:
        if isinstance(data, dict):
            if "to_state" not in data and "target_state" in data:
                data["to_state"] = data["target_state"]
        return data

    @property
    def effective_target_state(self) -> RolloutLifecycleState:
        res = self.to_state or self.target_state
        if not res:
            raise ValueError("to_state or target_state must be specified.")
        return res


class RolloutLifecycleTransitionResponse(BaseModel):
    """Public representation of a rollout lifecycle transition event."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    rollout_id: str
    from_state: str
    to_state: str
    actor_id: Optional[int] = None
    actor_username: Optional[str] = None
    reason: Optional[str] = None
    created_at: datetime

    @computed_field
    @property
    def current_state(self) -> str:
        return self.to_state


class RolloutLifecycleService:
    """Dedicated service managing rollout lifecycle transitions and audit logging."""

    @classmethod
    def transition_rollout(
        cls,
        rollout_id: str,
        to_state: RolloutLifecycleState | str,
        actor: AdminUser,
        db: Session,
        chronicle_repo: ChronicleRepository,
        reason: Optional[str] = None,
    ) -> RolloutLifecycleTransitionRecord:
        """Enforce transition rules, mutate rollout status, record transition record, and emit Chronicle event."""
        target_state = to_state.value if isinstance(to_state, RolloutLifecycleState) else str(to_state).upper()

        rollout = db.execute(
            select(RolloutRecord).where(RolloutRecord.rollout_id == rollout_id)
        ).scalar_one_or_none()
        if not rollout:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Rollout '{rollout_id}' not found.",
            )

        current_state = rollout.status

        # 1. Enforce terminal state rules
        if current_state in TERMINAL_STATES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot transition rollout '{rollout_id}' from terminal state '{current_state}'.",
            )

        # 2. Enforce transition matrix
        allowed_targets = VALID_LIFECYCLE_TRANSITIONS.get(current_state, set())
        if target_state not in allowed_targets:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    f"Invalid lifecycle transition for rollout '{rollout_id}': "
                    f"cannot move from '{current_state}' to '{target_state}'. "
                    f"Allowed transitions: {sorted(allowed_targets) if allowed_targets else 'None'}."
                ),
            )

        now = datetime.now(timezone.utc)

        # 3. Update RolloutRecord status
        rollout.status = target_state
        rollout.updated_at = now

        # 4. Create transition record
        transition_record = RolloutLifecycleTransitionRecord(
            rollout_id=rollout_id,
            from_state=current_state,
            to_state=target_state,
            actor_id=actor.id,
            actor_username=actor.username,
            reason=reason.strip() if reason and reason.strip() else None,
            created_at=now,
        )
        db.add(transition_record)
        db.commit()
        db.refresh(transition_record)
        db.refresh(rollout)

        # 5. Append Chronicle event
        try:
            chronicle_repo.append_event(
                event_type=EventType.ROLLOUT_LIFECYCLE_TRANSITION,
                environment=rollout.environment,
                feature_name=rollout.feature_name,
                source_component="rollout_lifecycle",
                evidence_kind=EvidenceKind.OPERATOR_RECORDED,
                payload={
                    "rollout_id": rollout_id,
                    "from_state": current_state,
                    "to_state": target_state,
                    "actor_id": actor.id,
                    "actor_username": actor.username,
                    "actor_role": actor.role,
                    "reason": reason,
                },
                experiment_id=rollout.experiment_id,
                rollout_id=rollout_id,
                event_timestamp=now,
            )

            # Emit specific semantic events for key milestones
            if target_state == RolloutLifecycleState.ACTIVE.value:
                chronicle_repo.append_event(
                    event_type=EventType.ROLLOUT_STARTED,
                    environment=rollout.environment,
                    feature_name=rollout.feature_name,
                    source_component="rollout_lifecycle",
                    evidence_kind=EvidenceKind.OPERATOR_RECORDED,
                    payload={"rollout_id": rollout_id, "actor_username": actor.username, "reason": reason},
                    experiment_id=rollout.experiment_id,
                    rollout_id=rollout_id,
                    event_timestamp=now,
                )
            elif target_state == RolloutLifecycleState.PAUSED.value:
                chronicle_repo.append_event(
                    event_type=EventType.ROLLOUT_PAUSED,
                    environment=rollout.environment,
                    feature_name=rollout.feature_name,
                    source_component="rollout_lifecycle",
                    evidence_kind=EvidenceKind.OPERATOR_RECORDED,
                    payload={"rollout_id": rollout_id, "actor_username": actor.username, "reason": reason},
                    experiment_id=rollout.experiment_id,
                    rollout_id=rollout_id,
                    event_timestamp=now,
                )
            elif target_state == RolloutLifecycleState.SUCCESSFULLY_COMPLETED.value:
                chronicle_repo.append_event(
                    event_type=EventType.ROLLOUT_COMPLETED,
                    environment=rollout.environment,
                    feature_name=rollout.feature_name,
                    source_component="rollout_lifecycle",
                    evidence_kind=EvidenceKind.OPERATOR_RECORDED,
                    payload={"rollout_id": rollout_id, "actor_username": actor.username, "reason": reason},
                    experiment_id=rollout.experiment_id,
                    rollout_id=rollout_id,
                    event_timestamp=now,
                )
        except Exception as exc:
            logger.error("Failed to append lifecycle transition event to Chronicle: %s", exc)

        return transition_record

    @classmethod
    def list_lifecycle_history(
        cls,
        rollout_id: str,
        db: Session,
    ) -> List[RolloutLifecycleTransitionRecord]:
        """Retrieve chronological lifecycle transition history for a rollout."""
        rollout = db.execute(
            select(RolloutRecord.id).where(RolloutRecord.rollout_id == rollout_id)
        ).scalar_one_or_none()
        if not rollout:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Rollout '{rollout_id}' not found.",
            )

        stmt = (
            select(RolloutLifecycleTransitionRecord)
            .where(RolloutLifecycleTransitionRecord.rollout_id == rollout_id)
            .order_by(RolloutLifecycleTransitionRecord.created_at.asc())
        )
        return list(db.execute(stmt).scalars().all())

"""Service layer for persistent investigations, finding deduplication, notes, and audit logging."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Set
from uuid import uuid4

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth.models import AdminUser
from app.investigations.db_models import InvestigationNoteRecord, InvestigationRecord
from app.investigations.schemas import (
    CreateInvestigationRequest,
    InvestigationSeverity,
    InvestigationStatus,
    UpdateInvestigationRequest,
)
from app.rollouts.db_models import RolloutRecord
from rampart.chronicle.models import EventType, EvidenceKind
from rampart.chronicle.repository import ChronicleRepository
from rampart.guard.models import GuardAssessment, GuardStatus, NormalizedObservation

logger = logging.getLogger(__name__)

ACTIVE_INVESTIGATION_STATUSES: Set[str] = {
    InvestigationStatus.OPEN.value,
    InvestigationStatus.ACKNOWLEDGED.value,
    InvestigationStatus.INVESTIGATING.value,
}

VALID_INVESTIGATION_TRANSITIONS: dict[str, Set[str]] = {
    InvestigationStatus.OPEN.value: {
        InvestigationStatus.ACKNOWLEDGED.value,
        InvestigationStatus.INVESTIGATING.value,
        InvestigationStatus.RESOLVED.value,
        InvestigationStatus.DISMISSED.value,
    },
    InvestigationStatus.ACKNOWLEDGED.value: {
        InvestigationStatus.INVESTIGATING.value,
        InvestigationStatus.RESOLVED.value,
        InvestigationStatus.DISMISSED.value,
        InvestigationStatus.OPEN.value,
    },
    InvestigationStatus.INVESTIGATING.value: {
        InvestigationStatus.RESOLVED.value,
        InvestigationStatus.DISMISSED.value,
        InvestigationStatus.ACKNOWLEDGED.value,
    },
    InvestigationStatus.RESOLVED.value: set(),
    InvestigationStatus.DISMISSED.value: set(),
}


class InvestigationService:
    """Service handling investigation lifecycle, deduplication, notes, and Chronicle auditing."""

    @classmethod
    def record_guard_finding(
        cls,
        db: Session,
        chronicle_repo: ChronicleRepository,
        rollout: RolloutRecord,
        finding_key: str,
        title: str,
        description: str,
        severity: str,
        assessment: GuardAssessment,
        observation: Optional[NormalizedObservation] = None,
    ) -> InvestigationRecord:
        """Create a new investigation or update an existing active investigation for this finding key."""
        now = datetime.now(timezone.utc)

        # 1. Deduplication query: look for an existing non-terminal investigation for this rollout and finding key
        stmt = (
            select(InvestigationRecord)
            .where(
                InvestigationRecord.rollout_id == rollout.rollout_id,
                InvestigationRecord.finding_key == finding_key,
                InvestigationRecord.status.in_(ACTIVE_INVESTIGATION_STATUSES),
            )
            .limit(1)
        )
        existing = db.execute(stmt).scalar_one_or_none()

        eval_summary: Dict[str, Any] = {
            "assessment_id": assessment.assessment_id,
            "evaluated_at": now.isoformat(),
            "overall_status": assessment.overall_status.value,
            "recommendation": assessment.recommendation.value,
            "consecutive_breaches": assessment.consecutive_breaches,
            "reasons": assessment.reasons,
        }
        if observation is not None:
            eval_summary["window_start"] = observation.window_start.isoformat()
            eval_summary["window_end"] = observation.window_end.isoformat()

        if existing is not None:
            # Deduplicate: update existing active investigation
            existing.last_seen_at = now
            existing.occurrence_count += 1
            existing.severity = severity
            existing.evaluation_history = [*existing.evaluation_history, eval_summary]
            existing.updated_at = now
            db.commit()
            db.refresh(existing)
            return existing

        # 2. No active investigation found: create a new investigation record
        investigation_id = f"inv-{uuid4()}"
        record = InvestigationRecord(
            investigation_id=investigation_id,
            rollout_id=rollout.rollout_id,
            finding_key=finding_key,
            title=title,
            description=description,
            severity=severity,
            status=InvestigationStatus.OPEN.value,
            occurrence_count=1,
            evaluation_history=[eval_summary],
            first_seen_at=now,
            last_seen_at=now,
            created_at=now,
            updated_at=now,
        )
        db.add(record)
        db.commit()
        db.refresh(record)

        # 3. Emit Chronicle event
        try:
            chronicle_repo.append_event(
                event_type=EventType.INVESTIGATION_CREATED,
                environment=rollout.environment,
                feature_name=rollout.feature_name,
                source_component="guard_orchestrator",
                evidence_kind=EvidenceKind.PRODUCTION,
                payload={
                    "investigation_id": investigation_id,
                    "rollout_id": rollout.rollout_id,
                    "finding_key": finding_key,
                    "title": title,
                    "severity": severity,
                    "assessment_id": assessment.assessment_id,
                    "status": InvestigationStatus.OPEN.value,
                },
                experiment_id=rollout.experiment_id,
                rollout_id=rollout.rollout_id,
                event_timestamp=now,
            )
        except Exception as exc:
            logger.error("Failed to append INVESTIGATION_CREATED event to Chronicle: %s", exc)

        return record

    @classmethod
    def process_guard_assessment_findings(
        cls,
        db: Session,
        chronicle_repo: ChronicleRepository,
        rollout: RolloutRecord,
        assessment: GuardAssessment,
        observation: Optional[NormalizedObservation] = None,
    ) -> List[InvestigationRecord]:
        """Inspect Guard evaluation outcomes and record or deduplicate findings."""
        # Only create findings if risk was flagged or rules fired
        if assessment.status not in (GuardStatus.AT_RISK, GuardStatus.CRITICAL) and not assessment.triggered_rules:
            return []

        results: List[InvestigationRecord] = []

        if assessment.triggered_rules:
            for rule in assessment.triggered_rules:
                finding_key = f"guard:{rule.metric_name}:{rule.rule_id}"
                title = f"Guard {rule.severity.value}: {rule.metric_name} threshold breach"
                description = (
                    f"Policy rule '{rule.rule_id}' fired for metric '{rule.metric_name}': "
                    f"observed {rule.observed_value:.4f} vs threshold {rule.threshold:.4f}. "
                    f"{rule.message}"
                )
                rec = cls.record_guard_finding(
                    db=db,
                    chronicle_repo=chronicle_repo,
                    rollout=rollout,
                    finding_key=finding_key,
                    title=title,
                    description=description,
                    severity=rule.severity.value,
                    assessment=assessment,
                    observation=observation,
                )
                results.append(rec)
        else:
            finding_key = f"guard:risk:{assessment.status.value.lower()}"
            title = f"Guard risk detected: {assessment.status.value}"
            description = (
                "; ".join(assessment.reasons)
                if assessment.reasons
                else "Guard risk assessment detected elevated risk in evaluation window."
            )
            rec = cls.record_guard_finding(
                db=db,
                chronicle_repo=chronicle_repo,
                rollout=rollout,
                finding_key=finding_key,
                title=title,
                description=description,
                severity=assessment.status.value,
                assessment=assessment,
                observation=observation,
            )
            results.append(rec)

        return results

    @classmethod
    def create_manual_investigation(
        cls,
        rollout_id: str,
        payload: CreateInvestigationRequest,
        actor: AdminUser,
        db: Session,
        chronicle_repo: ChronicleRepository,
    ) -> InvestigationRecord:
        """Manually open an investigation for a rollout (Admin/Operator only)."""
        rollout = db.execute(
            select(RolloutRecord).where(RolloutRecord.rollout_id == rollout_id)
        ).scalar_one_or_none()
        if not rollout:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Rollout '{rollout_id}' not found.",
            )

        finding_key = payload.finding_key.strip() if payload.finding_key else f"manual:{uuid4().hex[:12]}"

        # Check for active duplicate finding key
        stmt = (
            select(InvestigationRecord)
            .where(
                InvestigationRecord.rollout_id == rollout_id,
                InvestigationRecord.finding_key == finding_key,
                InvestigationRecord.status.in_(ACTIVE_INVESTIGATION_STATUSES),
            )
            .limit(1)
        )
        existing = db.execute(stmt).scalar_one_or_none()
        if existing is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"An active investigation for finding '{finding_key}' already exists for rollout '{rollout_id}'.",
            )

        # Validate assignee if provided
        assignee_id = None
        if payload.assignee_id is not None:
            assignee = db.execute(
                select(AdminUser).where(AdminUser.id == payload.assignee_id)
            ).scalar_one_or_none()
            if not assignee:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Assignee user ID {payload.assignee_id} not found.",
                )
            if not assignee.is_active:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Cannot assign investigation to an inactive user.",
                )
            if assignee.role not in ("ADMIN", "OPERATOR"):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Cannot assign investigation to a DEVELOPER account. Assignee must be an active ADMIN or OPERATOR.",
                )
            assignee_id = assignee.id

        now = datetime.now(timezone.utc)
        investigation_id = f"inv-{uuid4()}"

        record = InvestigationRecord(
            investigation_id=investigation_id,
            rollout_id=rollout_id,
            finding_key=finding_key,
            title=payload.title,
            description=payload.description,
            severity=payload.severity.value,
            status=InvestigationStatus.OPEN.value,
            assignee_id=assignee_id,
            created_by_id=actor.id,
            occurrence_count=1,
            evaluation_history=[],
            first_seen_at=now,
            last_seen_at=now,
            created_at=now,
            updated_at=now,
        )
        db.add(record)
        db.commit()
        db.refresh(record)

        # Chronicle events
        try:
            chronicle_repo.append_event(
                event_type=EventType.INVESTIGATION_CREATED,
                environment=rollout.environment,
                feature_name=rollout.feature_name,
                source_component="investigation_api",
                evidence_kind=EvidenceKind.OPERATOR_RECORDED,
                payload={
                    "investigation_id": investigation_id,
                    "rollout_id": rollout_id,
                    "finding_key": finding_key,
                    "title": payload.title,
                    "severity": payload.severity.value,
                    "created_by": actor.username,
                    "status": InvestigationStatus.OPEN.value,
                },
                experiment_id=rollout.experiment_id,
                rollout_id=rollout_id,
                event_timestamp=now,
            )

            if assignee_id is not None:
                chronicle_repo.append_event(
                    event_type=EventType.INVESTIGATION_ASSIGNED,
                    environment=rollout.environment,
                    feature_name=rollout.feature_name,
                    source_component="investigation_api",
                    evidence_kind=EvidenceKind.OPERATOR_RECORDED,
                    payload={
                        "investigation_id": investigation_id,
                        "rollout_id": rollout_id,
                        "assigned_by": actor.username,
                        "assigned_to_id": assignee_id,
                    },
                    experiment_id=rollout.experiment_id,
                    rollout_id=rollout_id,
                    event_timestamp=now,
                )
        except Exception as exc:
            logger.error("Failed to append manual investigation event to Chronicle: %s", exc)

        return record

    @classmethod
    def update_investigation(
        cls,
        investigation_id: str | int,
        payload: UpdateInvestigationRequest,
        actor: AdminUser,
        db: Session,
        chronicle_repo: ChronicleRepository,
    ) -> InvestigationRecord:
        """Update investigation status, assignment, or details (Admin/Operator only)."""
        record = cls.get_investigation(investigation_id, db)

        rollout = db.execute(
            select(RolloutRecord).where(RolloutRecord.rollout_id == record.rollout_id)
        ).scalar_one_or_none()
        env = rollout.environment if rollout else "production"
        feat = rollout.feature_name if rollout else "unknown"
        exp_id = rollout.experiment_id if rollout else None

        now = datetime.now(timezone.utc)
        current_status = record.status

        # 1. Status Transition
        if payload.status is not None and payload.status.value != current_status:
            target_status = payload.status.value
            allowed_transitions = VALID_INVESTIGATION_TRANSITIONS.get(current_status, set())
            if target_status not in allowed_transitions:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=(
                        f"Invalid status transition for investigation '{record.investigation_id}': "
                        f"cannot move from '{current_status}' to '{target_status}'. "
                        f"Allowed transitions: {sorted(allowed_transitions)}."
                    ),
                )

            record.status = target_status

            if target_status == InvestigationStatus.RESOLVED.value:
                record.resolved_at = now
                reason = payload.resolution_reason or payload.dismissal_reason
                record.resolution_reason = (
                    reason.strip()
                    if reason and reason.strip()
                    else f"Resolved by {actor.username}"
                )
                try:
                    chronicle_repo.append_event(
                        event_type=EventType.INVESTIGATION_RESOLVED,
                        environment=env,
                        feature_name=feat,
                        source_component="investigation_api",
                        evidence_kind=EvidenceKind.OPERATOR_RECORDED,
                        payload={
                            "investigation_id": record.investigation_id,
                            "rollout_id": record.rollout_id,
                            "resolved_by": actor.username,
                            "reason": record.resolution_reason,
                        },
                        experiment_id=exp_id,
                        rollout_id=record.rollout_id,
                        event_timestamp=now,
                    )
                except Exception as exc:
                    logger.error("Failed to append INVESTIGATION_RESOLVED event to Chronicle: %s", exc)

            elif target_status == InvestigationStatus.DISMISSED.value:
                record.dismissed_at = now
                reason = payload.dismissal_reason or payload.resolution_reason
                record.dismissal_reason = (
                    reason.strip()
                    if reason and reason.strip()
                    else f"Dismissed by {actor.username}"
                )
                try:
                    chronicle_repo.append_event(
                        event_type=EventType.INVESTIGATION_DISMISSED,
                        environment=env,
                        feature_name=feat,
                        source_component="investigation_api",
                        evidence_kind=EvidenceKind.OPERATOR_RECORDED,
                        payload={
                            "investigation_id": record.investigation_id,
                            "rollout_id": record.rollout_id,
                            "dismissed_by": actor.username,
                            "reason": record.dismissal_reason,
                        },
                        experiment_id=exp_id,
                        rollout_id=record.rollout_id,
                        event_timestamp=now,
                    )
                except Exception as exc:
                    logger.error("Failed to append INVESTIGATION_DISMISSED event to Chronicle: %s", exc)

            elif target_status == InvestigationStatus.ACKNOWLEDGED.value:
                try:
                    chronicle_repo.append_event(
                        event_type=EventType.INVESTIGATION_ACKNOWLEDGED,
                        environment=env,
                        feature_name=feat,
                        source_component="investigation_api",
                        evidence_kind=EvidenceKind.OPERATOR_RECORDED,
                        payload={
                            "investigation_id": record.investigation_id,
                            "rollout_id": record.rollout_id,
                            "acknowledged_by": actor.username,
                        },
                        experiment_id=exp_id,
                        rollout_id=record.rollout_id,
                        event_timestamp=now,
                    )
                except Exception as exc:
                    logger.error("Failed to append INVESTIGATION_ACKNOWLEDGED event to Chronicle: %s", exc)
            else:
                try:
                    chronicle_repo.append_event(
                        event_type=EventType.INVESTIGATION_STATUS_CHANGED,
                        environment=env,
                        feature_name=feat,
                        source_component="investigation_api",
                        evidence_kind=EvidenceKind.OPERATOR_RECORDED,
                        payload={
                            "investigation_id": record.investigation_id,
                            "rollout_id": record.rollout_id,
                            "from_status": current_status,
                            "to_status": target_status,
                            "actor_username": actor.username,
                        },
                        experiment_id=exp_id,
                        rollout_id=record.rollout_id,
                        event_timestamp=now,
                    )
                except Exception as exc:
                    logger.error("Failed to append INVESTIGATION_STATUS_CHANGED event to Chronicle: %s", exc)

        # 2. Assignment & Reassignment
        if "assignee_id" in payload.model_fields_set:
            if payload.assignee_id is None or payload.assignee_id in (-1, 0):
                # Unassign
                prev_id = record.assignee_id
                record.assignee_id = None
                if prev_id is not None:
                    try:
                        chronicle_repo.append_event(
                            event_type=EventType.INVESTIGATION_ASSIGNED,
                            environment=env,
                            feature_name=feat,
                            source_component="investigation_api",
                            evidence_kind=EvidenceKind.OPERATOR_RECORDED,
                            payload={
                                "investigation_id": record.investigation_id,
                                "rollout_id": record.rollout_id,
                                "action": "UNASSIGNED",
                                "actor_username": actor.username,
                                "previous_assignee_id": prev_id,
                            },
                            experiment_id=exp_id,
                            rollout_id=record.rollout_id,
                            event_timestamp=now,
                        )
                    except Exception as exc:
                        logger.error("Failed to append INVESTIGATION_ASSIGNED (unassigned) event: %s", exc)
            else:
                target_user = db.execute(
                    select(AdminUser).where(AdminUser.id == payload.assignee_id)
                ).scalar_one_or_none()
                if not target_user:
                    raise HTTPException(
                        status_code=status.HTTP_404_NOT_FOUND,
                        detail=f"Target assignee user ID {payload.assignee_id} not found.",
                    )
                if not target_user.is_active:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="Cannot assign investigation to an inactive user.",
                    )
                if target_user.role not in ("ADMIN", "OPERATOR"):
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="Cannot assign investigation to a DEVELOPER account. Assignee must be an active ADMIN or OPERATOR.",
                    )

                prev_id = record.assignee_id
                record.assignee_id = target_user.id

                try:
                    chronicle_repo.append_event(
                        event_type=EventType.INVESTIGATION_ASSIGNED,
                        environment=env,
                        feature_name=feat,
                        source_component="investigation_api",
                        evidence_kind=EvidenceKind.OPERATOR_RECORDED,
                        payload={
                            "investigation_id": record.investigation_id,
                            "rollout_id": record.rollout_id,
                            "assigned_by": actor.username,
                            "new_assignee_id": target_user.id,
                            "previous_assignee_id": prev_id,
                        },
                        experiment_id=exp_id,
                        rollout_id=record.rollout_id,
                        event_timestamp=now,
                    )
                except Exception as exc:
                    logger.error("Failed to append INVESTIGATION_ASSIGNED event: %s", exc)

        # 3. Update descriptive fields
        if payload.title is not None:
            record.title = payload.title.strip()
        if payload.description is not None:
            record.description = payload.description.strip()
        if payload.resolution_reason is not None and record.status != InvestigationStatus.RESOLVED.value:
            record.resolution_reason = payload.resolution_reason
        if payload.dismissal_reason is not None and record.status != InvestigationStatus.DISMISSED.value:
            record.dismissal_reason = payload.dismissal_reason

        record.updated_at = now
        db.commit()
        db.refresh(record)
        return record

    @classmethod
    def add_note(
        cls,
        investigation_id: str | int,
        content: str,
        author: AdminUser,
        db: Session,
        chronicle_repo: ChronicleRepository,
    ) -> InvestigationNoteRecord:
        """Append an immutable timestamped note to an investigation (all active authenticated roles)."""
        record = cls.get_investigation(investigation_id, db)

        cleaned_content = content.strip()
        if not cleaned_content:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Note content cannot be empty or whitespace-only.",
            )

        now = datetime.now(timezone.utc)
        note_id = f"note-{uuid4()}"

        note = InvestigationNoteRecord(
            note_id=note_id,
            investigation_id=record.investigation_id,
            author_id=author.id,
            content=cleaned_content,
            created_at=now,
        )
        db.add(note)
        record.updated_at = now
        db.commit()
        db.refresh(note)

        # Fetch rollout for Chronicle metadata
        rollout = db.execute(
            select(RolloutRecord).where(RolloutRecord.rollout_id == record.rollout_id)
        ).scalar_one_or_none()
        env = rollout.environment if rollout else "production"
        feat = rollout.feature_name if rollout else "unknown"
        exp_id = rollout.experiment_id if rollout else None

        try:
            chronicle_repo.append_event(
                event_type=EventType.INVESTIGATION_NOTE_ADDED,
                environment=env,
                feature_name=feat,
                source_component="investigation_notes",
                evidence_kind=EvidenceKind.OPERATOR_RECORDED,
                payload={
                    "investigation_id": record.investigation_id,
                    "rollout_id": record.rollout_id,
                    "note_id": note_id,
                    "author_username": author.username,
                    "author_role": author.role,
                    "content_length": len(cleaned_content),
                },
                experiment_id=exp_id,
                rollout_id=record.rollout_id,
                event_timestamp=now,
            )
        except Exception as exc:
            logger.error("Failed to append INVESTIGATION_NOTE_ADDED event to Chronicle: %s", exc)

        return note

    @classmethod
    def list_investigations_for_rollout(
        cls,
        rollout_id: str,
        db: Session,
        status_filter: Optional[str] = None,
    ) -> List[InvestigationRecord]:
        """List all investigations for a given rollout."""
        rollout = db.execute(
            select(RolloutRecord.id).where(RolloutRecord.rollout_id == rollout_id)
        ).scalar_one_or_none()
        if not rollout:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Rollout '{rollout_id}' not found.",
            )

        stmt = select(InvestigationRecord).where(InvestigationRecord.rollout_id == rollout_id)
        if status_filter:
            stmt = stmt.where(InvestigationRecord.status == status_filter.upper())

        stmt = stmt.order_by(InvestigationRecord.created_at.desc())
        return list(db.execute(stmt).scalars().all())

    @classmethod
    def get_investigation(
        cls,
        investigation_id: str | int,
        db: Session,
    ) -> InvestigationRecord:
        """Retrieve single investigation by UUID investigation_id or integer ID."""
        ident_str = str(investigation_id)
        stmt = select(InvestigationRecord).where(InvestigationRecord.investigation_id == ident_str)
        record = db.execute(stmt).scalar_one_or_none()
        if not record and (isinstance(investigation_id, int) or ident_str.isdigit()):
            record = db.execute(
                select(InvestigationRecord).where(InvestigationRecord.id == int(ident_str))
            ).scalar_one_or_none()

        if not record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Investigation '{investigation_id}' not found.",
            )
        return record

    @classmethod
    def list_notes_for_investigation(
        cls,
        investigation_id: str | int,
        db: Session,
    ) -> List[InvestigationNoteRecord]:
        """List all timestamped notes for an investigation in chronological order."""
        # Verify investigation exists
        record = cls.get_investigation(investigation_id, db)

        stmt = (
            select(InvestigationNoteRecord)
            .where(InvestigationNoteRecord.investigation_id == record.investigation_id)
            .order_by(InvestigationNoteRecord.created_at.asc())
        )
        return list(db.execute(stmt).scalars().all())

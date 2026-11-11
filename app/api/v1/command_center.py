"""API routes for RAMPART Command Center operational dashboard."""

from __future__ import annotations

import logging
from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session, sessionmaker

from app.auth.dependencies import require_developer
from app.auth.models import AdminUser
from app.command_center.schemas import (
    AttentionQueueItem,
    CommandCenterActivityItem,
    CommandCenterSummaryResponse,
    RecommendedActionItem,
)
from app.command_center.service import CommandCenterService
from app.database import get_db
from rampart.chronicle.repository import ChronicleRepository

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/command-center", tags=["Command Center"])


def _get_chronicle_repo(db: Session) -> ChronicleRepository:
    bind = db.get_bind()
    factory = sessionmaker(bind=bind, autoflush=False, expire_on_commit=False)
    return ChronicleRepository(session_factory=factory)


@router.get(
    "/summary",
    response_model=CommandCenterSummaryResponse,
    summary="Retrieve Command Center operational summary metrics",
)
def get_command_center_summary(
    db: Session = Depends(get_db),
    _user: AdminUser = Depends(require_developer),
) -> CommandCenterSummaryResponse:
    """Retrieve operational counts, 24h Gate metrics, and integration health (all authenticated roles)."""
    chronicle_repo = _get_chronicle_repo(db)
    return CommandCenterService.get_summary(db=db, chronicle_repo=chronicle_repo)


@router.get(
    "/attention-queue",
    response_model=List[AttentionQueueItem],
    summary="Retrieve rollouts requiring operational investigation",
)
def get_attention_queue(
    db: Session = Depends(get_db),
    _user: AdminUser = Depends(require_developer),
) -> List[AttentionQueueItem]:
    """Retrieve rollouts grouped by feature with unresolved investigations and breaches."""
    return CommandCenterService.get_attention_queue(db=db)


@router.get(
    "/activity",
    response_model=List[CommandCenterActivityItem],
    summary="Retrieve chronological activity feed from Chronicle events",
)
def get_activity_feed(
    hours: int = Query(default=24, ge=1, le=168, description="Time window in hours"),
    db: Session = Depends(get_db),
    _user: AdminUser = Depends(require_developer),
) -> List[CommandCenterActivityItem]:
    """Retrieve recent operational events from the last 24 hours."""
    chronicle_repo = _get_chronicle_repo(db)
    return CommandCenterService.get_activity(db=db, chronicle_repo=chronicle_repo, hours=hours)


@router.get(
    "/recommendations",
    response_model=List[RecommendedActionItem],
    summary="Retrieve verified, role-tailored operational recommendations",
)
def get_recommended_actions(
    db: Session = Depends(get_db),
    user: AdminUser = Depends(require_developer),
) -> List[RecommendedActionItem]:
    """Retrieve operational recommendations derived from actual system state and user role."""
    return CommandCenterService.get_recommended_actions(db=db, user_role=user.role)


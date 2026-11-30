"""API routes for persistent investigations and investigation notes."""

from __future__ import annotations

import logging
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.auth.dependencies import require_developer, require_operator, require_viewer, verify_csrf
from app.auth.models import AdminUser
from app.database import get_db
from app.investigations.db_models import InvestigationNoteRecord, InvestigationRecord
from app.investigations.schemas import (
    AssigneeResponse,
    CreateInvestigationNoteRequest,
    InvestigationNoteResponse,
    InvestigationResponse,
    UpdateInvestigationRequest,
)
from app.investigations.service import InvestigationService
from app.services.errors import ChronicleWriteError
from rampart.chronicle.repository import ChronicleRepository

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/investigations", tags=["Investigations"])


def _get_chronicle_repo(db: Session) -> ChronicleRepository:
    bind = db.get_bind()
    factory = sessionmaker(bind=bind, autoflush=False, expire_on_commit=False)
    return ChronicleRepository(session_factory=factory)


def _serialize_note(note: InvestigationNoteRecord) -> InvestigationNoteResponse:
    return InvestigationNoteResponse(
        id=note.id,
        note_id=note.note_id,
        investigation_id=note.investigation_id,
        author_id=note.author_id,
        author_username=note.author.username if note.author else "unknown",
        author_role=note.author.role if note.author else "DEVELOPER",
        content=note.content,
        created_at=note.created_at,
    )


def _serialize_investigation(record: InvestigationRecord, db: Session) -> InvestigationResponse:
    assignee_username = record.assignee.username if record.assignee else None
    assignee_role = record.assignee.role if record.assignee else None
    created_by_username = record.created_by.username if record.created_by else None

    # Retrieve notes
    notes_records = (
        db.execute(
            select(InvestigationNoteRecord)
            .where(InvestigationNoteRecord.investigation_id == record.investigation_id)
            .order_by(InvestigationNoteRecord.created_at.asc())
        )
        .scalars()
        .all()
    )
    notes_list = [_serialize_note(n) for n in notes_records]

    return InvestigationResponse(
        id=record.id,
        investigation_id=record.investigation_id,
        rollout_id=record.rollout_id,
        finding_key=record.finding_key,
        title=record.title,
        description=record.description,
        severity=record.severity,
        status=record.status,
        assignee_id=record.assignee_id,
        assignee_username=assignee_username,
        assignee_role=assignee_role,
        created_by_id=record.created_by_id,
        created_by_username=created_by_username,
        resolution_reason=record.resolution_reason,
        dismissal_reason=record.dismissal_reason,
        occurrence_count=record.occurrence_count,
        evaluation_history=record.evaluation_history or [],
        notes_count=len(notes_list),
        notes=notes_list,
        first_seen_at=record.first_seen_at,
        last_seen_at=record.last_seen_at,
        created_at=record.created_at,
        updated_at=record.updated_at,
        resolved_at=record.resolved_at,
        dismissed_at=record.dismissed_at,
    )


@router.get(
    "/assignees",
    response_model=List[AssigneeResponse],
    summary="List active operators and admins eligible for investigation assignment",
)
def list_eligible_assignees(
    db: Session = Depends(get_db),
    _user: AdminUser = Depends(require_operator),
) -> List[AssigneeResponse]:
    """Retrieve all active Admin and Operator accounts eligible for assignment."""
    stmt = (
        select(AdminUser)
        .where(
            AdminUser.is_active.is_(True),
            AdminUser.role.in_(["ADMIN", "OPERATOR"]),
        )
        .order_by(AdminUser.username.asc())
    )
    users = db.execute(stmt).scalars().all()
    return [
        AssigneeResponse(
            id=u.id,
            username=u.username,
            full_name=u.full_name,
            role=u.role,
        )
        for u in users
    ]


@router.get(
    "/{investigation_id}",
    response_model=InvestigationResponse,
    summary="Retrieve investigation details by ID",
)
def get_investigation(
    investigation_id: str,
    db: Session = Depends(get_db),
    _user: AdminUser = Depends(require_viewer),
) -> InvestigationResponse:
    """Retrieve investigation by ID (all authenticated roles)."""
    record = InvestigationService.get_investigation(investigation_id=investigation_id, db=db)
    return _serialize_investigation(record, db)


@router.patch(
    "/{investigation_id}",
    response_model=InvestigationResponse,
    summary="Update investigation status, assignment, or details",
    dependencies=[Depends(verify_csrf)],
)
def update_investigation(
    investigation_id: str,
    payload: UpdateInvestigationRequest,
    db: Session = Depends(get_db),
    actor: AdminUser = Depends(require_operator),
) -> InvestigationResponse:
    """Update investigation status or assignment (Admin/Operator only)."""
    chronicle_repo = _get_chronicle_repo(db)
    try:
        updated = InvestigationService.update_investigation(
            investigation_id=investigation_id,
            payload=payload,
            actor=actor,
            db=db,
            chronicle_repo=chronicle_repo,
        )
    except ChronicleWriteError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Investigation evidence could not be written to the Chronicle journal; "
                "the update was not saved."
            ),
        )
    return _serialize_investigation(updated, db)


@router.get(
    "/{investigation_id}/notes",
    response_model=List[InvestigationNoteResponse],
    summary="List timestamped notes for an investigation",
)
def list_investigation_notes(
    investigation_id: str,
    db: Session = Depends(get_db),
    _user: AdminUser = Depends(require_viewer),
) -> List[InvestigationNoteResponse]:
    """List notes in chronological order (all authenticated roles)."""
    notes = InvestigationService.list_notes_for_investigation(
        investigation_id=investigation_id, db=db
    )
    return [_serialize_note(n) for n in notes]


@router.post(
    "/{investigation_id}/notes",
    response_model=InvestigationNoteResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Append a timestamped note to an investigation",
    dependencies=[Depends(verify_csrf)],
)
def add_investigation_note(
    investigation_id: str,
    payload: CreateInvestigationNoteRequest,
    db: Session = Depends(get_db),
    author: AdminUser = Depends(require_developer),
) -> InvestigationNoteResponse:
    """Add an immutable timestamped note (all active roles including Developer)."""
    chronicle_repo = _get_chronicle_repo(db)
    try:
        note = InvestigationService.add_note(
            investigation_id=investigation_id,
            content=payload.content,
            author=author,
            db=db,
            chronicle_repo=chronicle_repo,
        )
    except ChronicleWriteError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Note evidence could not be written to the Chronicle journal; "
                "the note was not saved."
            ),
        )
    return _serialize_note(note)

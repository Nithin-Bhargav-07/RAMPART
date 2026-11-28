"""Read-only Chronicle audit endpoints.

Exposes the append-only event journal, stream metadata, aggregate counts, and
on-demand chain verification. Chronicle is never mutated through this router.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, sessionmaker

from app.auth.dependencies import require_developer
from app.auth.models import AdminUser
from app.chronicle.schemas import (
    ChronicleEventResponse,
    ChronicleIntegrityResponse,
    ChronicleStreamSummary,
    ChronicleSummaryResponse,
    StreamIntegrityResponse,
)
from app.database import get_db
from rampart.chronicle.exceptions import ChronicleStorageError
from rampart.chronicle.models import EventType, EvidenceKind
from rampart.chronicle.repository import ChronicleRepository
from rampart.chronicle.verifier import IntegrityVerifier

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Chronicle Audit"])


def _get_chronicle_repo(db: Session) -> ChronicleRepository:
    bind = db.get_bind()
    factory = sessionmaker(bind=bind, autoflush=False, expire_on_commit=False)
    return ChronicleRepository(session_factory=factory)


def _to_event_response(event) -> ChronicleEventResponse:
    return ChronicleEventResponse(
        event_id=event.event_id,
        stream_key=event.stream_key,
        stream_sequence=event.stream_sequence,
        event_type=event.event_type.value,
        schema_version=event.schema_version,
        event_timestamp=event.event_timestamp,
        recorded_timestamp=event.recorded_timestamp,
        environment=event.environment,
        feature_name=event.feature_name,
        experiment_id=event.experiment_id,
        rollout_id=event.rollout_id,
        incident_id=event.incident_id,
        correlation_id=event.correlation_id,
        source_component=event.source_component,
        evidence_kind=event.evidence_kind.value,
        payload=event.payload,
        payload_hash=event.payload_hash,
        previous_event_hash=event.previous_event_hash,
        event_hash=event.event_hash,
    )


@router.get(
    "/events",
    response_model=List[ChronicleEventResponse],
    summary="List Chronicle events with bounded filters and pagination",
)
def list_chronicle_events(
    environment: Optional[str] = Query(default=None, max_length=64),
    feature_name: Optional[str] = Query(default=None, max_length=128),
    rollout_id: Optional[str] = Query(default=None, max_length=128),
    incident_id: Optional[str] = Query(default=None, max_length=128),
    correlation_id: Optional[str] = Query(default=None, max_length=128),
    event_type: List[EventType] = Query(default_factory=list),
    evidence_kind: List[EvidenceKind] = Query(default_factory=list),
    start_time: Optional[datetime] = Query(default=None),
    end_time: Optional[datetime] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    ascending: bool = Query(default=False),
    db: Session = Depends(get_db),
    _user: AdminUser = Depends(require_developer),
) -> List[ChronicleEventResponse]:
    """Return Chronicle events newest-first by default."""
    repo = _get_chronicle_repo(db)
    try:
        events = repo.list_events(
            environment=environment,
            feature_name=feature_name,
            rollout_id=rollout_id,
            incident_id=incident_id,
            correlation_id=correlation_id,
            event_types=event_type or None,
            evidence_kinds=evidence_kind or None,
            start_time=start_time,
            end_time=end_time,
            limit=limit,
            offset=offset,
            ascending=ascending,
        )
    except ChronicleStorageError:
        logger.error("Chronicle event query failed.", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Chronicle storage is temporarily unavailable.",
        )
    return [_to_event_response(event) for event in events]


@router.get(
    "/events/{event_id}",
    response_model=ChronicleEventResponse,
    summary="Retrieve one Chronicle event by ID",
)
def get_chronicle_event(
    event_id: str,
    db: Session = Depends(get_db),
    _user: AdminUser = Depends(require_developer),
) -> ChronicleEventResponse:
    repo = _get_chronicle_repo(db)
    try:
        event = repo.get_event(event_id)
    except ChronicleStorageError:
        logger.error("Chronicle event lookup failed.", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Chronicle storage is temporarily unavailable.",
        )
    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chronicle event not found.",
        )
    return _to_event_response(event)


@router.get(
    "/streams",
    response_model=List[ChronicleStreamSummary],
    summary="List Chronicle streams with aggregate metadata",
)
def list_chronicle_streams(
    db: Session = Depends(get_db),
    _user: AdminUser = Depends(require_developer),
) -> List[ChronicleStreamSummary]:
    repo = _get_chronicle_repo(db)
    try:
        streams = repo.list_streams()
    except ChronicleStorageError:
        logger.error("Chronicle stream query failed.", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Chronicle storage is temporarily unavailable.",
        )
    return [ChronicleStreamSummary(**stream) for stream in streams]


@router.get(
    "/summary",
    response_model=ChronicleSummaryResponse,
    summary="Retrieve aggregate Chronicle counts",
)
def get_chronicle_summary(
    db: Session = Depends(get_db),
    _user: AdminUser = Depends(require_developer),
) -> ChronicleSummaryResponse:
    repo = _get_chronicle_repo(db)
    try:
        summary = repo.get_summary()
    except ChronicleStorageError:
        logger.error("Chronicle summary query failed.", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Chronicle storage is temporarily unavailable.",
        )
    return ChronicleSummaryResponse(**summary)


@router.get(
    "/integrity",
    response_model=ChronicleIntegrityResponse,
    summary="Verify Chronicle hash-chain integrity for one or all streams",
)
def verify_chronicle_integrity(
    stream_key: Optional[str] = Query(default=None, max_length=256),
    max_streams: int = Query(default=50, ge=1, le=500),
    db: Session = Depends(get_db),
    _user: AdminUser = Depends(require_developer),
) -> ChronicleIntegrityResponse:
    """Verify a specific stream, or verify all streams up to ``max_streams``.

    Verification fetches the complete chain for each checked stream. Streams
    beyond ``max_streams`` are reported in ``streams_skipped`` so callers can
    see exactly what was and was not checked.
    """
    repo = _get_chronicle_repo(db)
    verifier = IntegrityVerifier(repository=repo)
    checked_at = datetime.now(timezone.utc)

    try:
        if stream_key:
            events = repo.get_stream_events(stream_key)
            if not events:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Chronicle stream not found.",
                )
            result = verifier.verify_events(events, stream_key=stream_key)
            stream_result = StreamIntegrityResponse(
                stream_key=result.stream_key,
                is_valid=result.is_valid,
                event_count=result.event_count,
                checked_at=result.checked_at,
                errors=result.errors,
            )
            return ChronicleIntegrityResponse(
                is_valid=result.is_valid,
                checked_at=checked_at,
                event_count=result.event_count,
                streams_checked=[stream_result],
                streams_skipped=[],
                errors=list(result.errors),
            )

        streams = repo.list_streams()
        checked = streams[:max_streams]
        skipped = [stream["stream_key"] for stream in streams[max_streams:]]

        stream_results: list[StreamIntegrityResponse] = []
        aggregate_errors: list[str] = []
        total_events = 0

        for stream in checked:
            key = stream["stream_key"]
            events = repo.get_stream_events(key)
            result = verifier.verify_events(events, stream_key=key)
            total_events += result.event_count
            stream_results.append(
                StreamIntegrityResponse(
                    stream_key=result.stream_key,
                    is_valid=result.is_valid,
                    event_count=result.event_count,
                    checked_at=result.checked_at,
                    errors=result.errors,
                )
            )
            aggregate_errors.extend(
                f"{result.stream_key}: {error}" for error in result.errors
            )

        return ChronicleIntegrityResponse(
            is_valid=all(result.is_valid for result in stream_results),
            checked_at=checked_at,
            event_count=total_events,
            streams_checked=stream_results,
            streams_skipped=skipped,
            errors=aggregate_errors,
        )
    except ChronicleStorageError:
        logger.error("Chronicle integrity verification failed.", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Chronicle storage is temporarily unavailable.",
        )

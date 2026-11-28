"""Append-only SQLAlchemy repository for RAMPART Chronicle.

Guarantees:
- Strictly append-only: no update or delete operations are exposed.
- Atomic hash chaining per stream with transactional sequence assignment.
- Robust query APIs with parameterized filtering, bounded pagination, and indexing.
- SQLite and PostgreSQL compatibility with safe error sanitization.
"""

from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, Iterator, Sequence
from uuid import uuid4

from sqlalchemy import Select, func, select
from sqlalchemy.exc import IntegrityError as SqlAlchemyIntegrityError
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from rampart.chronicle.exceptions import (
    ChronicleConflictError,
    ChronicleStorageError,
    ChronicleValidationError,
)
from rampart.chronicle.hashing import calculate_event_hash, calculate_payload_hash
from rampart.chronicle.models import ChronicleEvent, EventType, EvidenceKind
from rampart.chronicle.schema import ChronicleEventRecord
from rampart.chronicle.security import validate_and_sanitize_payload

# Bounded pagination safety limits
MAX_QUERY_LIMIT = 500
DEFAULT_QUERY_LIMIT = 50


class ChronicleRepository:
    """Repository managing append-only persistence and querying of Chronicle events."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        """Initialize repository with a SQLAlchemy sessionmaker.

        Parameters
        ----------
        session_factory:
            SQLAlchemy sessionmaker configured for PostgreSQL or SQLite.
        """
        self._session_factory = session_factory

    def append_event(
        self,
        event_type: EventType,
        environment: str,
        feature_name: str,
        source_component: str,
        evidence_kind: EvidenceKind,
        payload: dict[str, Any],
        stream_key: str | None = None,
        event_id: str | None = None,
        experiment_id: str | None = None,
        rollout_id: str | None = None,
        incident_id: str | None = None,
        correlation_id: str | None = None,
        event_timestamp: datetime | None = None,
        schema_version: str = "1.0.0",
        session: Session | None = None,
    ) -> ChronicleEvent:
        """Atomically append a new validated event to a stream with hash-chaining.

        Parameters
        ----------
        event_type:
            The Chronicle event type.
        environment:
            Target deployment environment (e.g. 'production').
        feature_name:
            Associated feature flag name.
        source_component:
            Originating component (e.g. 'guard', 'gate', 'operator').
        evidence_kind:
            Provenance classification (PRODUCTION, SIMULATED, etc.).
        payload:
            Event payload dictionary (validated against PII and credentials).
        stream_key:
            Optional stream identifier; defaults to '{environment}:{feature_name}'.
        event_id:
            Optional explicit UUID for idempotency.
        experiment_id:
            Optional experiment identifier.
        rollout_id:
            Optional rollout identifier.
        incident_id:
            Optional incident identifier.
        correlation_id:
            Optional correlation identifier for grouped operations.
        event_timestamp:
            Optional event occurrence timestamp (must be UTC). Defaults to now.
        schema_version:
            Envelope schema version.
        session:
            Optional caller-owned SQLAlchemy session. When provided, the event is
            flushed into that session's current transaction and is *not*
            committed or rolled back here. The caller owns the transaction
            boundary so business-state changes and their audit event can be
            committed atomically. When omitted, the repository opens and commits
            its own session (legacy behaviour).

        Returns
        -------
        ChronicleEvent
            The persisted, immutable event envelope with payload and event hashes.

        Raises
        ------
        ChronicleSecurityError
            If sensitive data (PII, credentials, URLs) is found in payload.
        ChronicleConflictError
            If event_id or stream sequence conflicts.
        ChronicleStorageError
            If database connection or transaction fails.
        """
        # 1. Central security boundary validation
        sanitized_payload = validate_and_sanitize_payload(payload)

        # 2. Prepare envelope fields
        actual_event_id = event_id or str(uuid4())
        actual_stream_key = stream_key or f"{environment}:{feature_name}"
        actual_corr_id = correlation_id or str(uuid4())

        now_utc = datetime.now(timezone.utc)
        ev_time = event_timestamp or now_utc
        if ev_time.tzinfo is None:
            ev_time = ev_time.replace(tzinfo=timezone.utc)
        else:
            ev_time = ev_time.astimezone(timezone.utc)

        payload_hash = calculate_payload_hash(sanitized_payload)

        # 3. Transactional atomic append
        with self._session_scope(session) as (active_session, owns_session):
            try:
                # Lock/query the latest event in this stream to determine sequence and previous hash
                stmt = (
                    select(ChronicleEventRecord)
                    .where(ChronicleEventRecord.stream_key == actual_stream_key)
                    .order_by(ChronicleEventRecord.stream_sequence.desc())
                    .limit(1)
                )

                # Use with_for_update on dialects that support row-level locking
                if active_session.bind and active_session.bind.dialect.name != "sqlite":
                    stmt = stmt.with_for_update()

                latest_record = active_session.execute(stmt).scalar_one_or_none()

                if latest_record is not None:
                    stream_sequence = latest_record.stream_sequence + 1
                    previous_event_hash = latest_record.event_hash
                else:
                    stream_sequence = 1
                    previous_event_hash = None

                # Compute tamper-evident event hash
                event_hash = calculate_event_hash(
                    event_id=actual_event_id,
                    stream_key=actual_stream_key,
                    stream_sequence=stream_sequence,
                    event_type=event_type,
                    schema_version=schema_version,
                    event_timestamp=ev_time,
                    recorded_timestamp=now_utc,
                    environment=environment,
                    feature_name=feature_name,
                    experiment_id=experiment_id,
                    rollout_id=rollout_id,
                    incident_id=incident_id,
                    correlation_id=actual_corr_id,
                    source_component=source_component,
                    evidence_kind=evidence_kind,
                    payload_hash=payload_hash,
                    previous_event_hash=previous_event_hash,
                )

                record = ChronicleEventRecord(
                    event_id=actual_event_id,
                    stream_key=actual_stream_key,
                    stream_sequence=stream_sequence,
                    event_type=event_type.value,
                    schema_version=schema_version,
                    event_timestamp=ev_time,
                    recorded_timestamp=now_utc,
                    environment=environment,
                    feature_name=feature_name,
                    experiment_id=experiment_id,
                    rollout_id=rollout_id,
                    incident_id=incident_id,
                    correlation_id=actual_corr_id,
                    source_component=source_component,
                    evidence_kind=evidence_kind.value,
                    payload=sanitized_payload,
                    payload_hash=payload_hash,
                    previous_event_hash=previous_event_hash,
                    event_hash=event_hash,
                )

                active_session.add(record)
                if owns_session:
                    active_session.commit()
                else:
                    # Flush so constraint violations surface before the caller
                    # commits. The caller owns commit/rollback for this session.
                    active_session.flush()

                return self._to_event(record)

            except SqlAlchemyIntegrityError as exc:
                if owns_session:
                    active_session.rollback()
                err_msg = str(exc).lower()
                if "unique" in err_msg or "duplicate" in err_msg:
                    raise ChronicleConflictError(
                        f"Event conflict: duplicate event_id '{actual_event_id}' "
                        f"or sequence collision in stream '{actual_stream_key}'."
                    ) from None
                raise ChronicleStorageError(
                    "Integrity constraint violation during event append.",
                    original_cause=exc,
                ) from None

            except SQLAlchemyError as exc:
                if owns_session:
                    active_session.rollback()
                raise ChronicleStorageError(
                    "Database error during event append.",
                    original_cause=exc,
                ) from None

    @contextmanager
    def _session_scope(
        self, session: Session | None
    ) -> Iterator[tuple[Session, bool]]:
        """Yield the caller session (not owned) or a repository-owned session."""
        if session is not None:
            yield session, False
            return

        with self._session_factory() as own_session:
            yield own_session, True

    def get_event(self, event_id: str) -> ChronicleEvent | None:
        """Retrieve a single event by its unique event_id.

        Parameters
        ----------
        event_id:
            The event ID to query.

        Returns
        -------
        ChronicleEvent | None
        """
        with self._session_factory() as session:
            try:
                stmt = select(ChronicleEventRecord).where(
                    ChronicleEventRecord.event_id == event_id
                )
                record = session.execute(stmt).scalar_one_or_none()
                return self._to_event(record) if record is not None else None
            except SQLAlchemyError as exc:
                raise ChronicleStorageError(
                    "Database error querying event by ID.",
                    original_cause=exc,
                ) from None

    def list_events(
        self,
        environment: str | None = None,
        feature_name: str | None = None,
        experiment_id: str | None = None,
        rollout_id: str | None = None,
        incident_id: str | None = None,
        correlation_id: str | None = None,
        event_types: Sequence[EventType] | None = None,
        evidence_kinds: Sequence[EvidenceKind] | None = None,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        limit: int = DEFAULT_QUERY_LIMIT,
        offset: int = 0,
        ascending: bool = True,
    ) -> list[ChronicleEvent]:
        """Query events with flexible filtering, stable pagination, and bounds.

        Parameters
        ----------
        environment:
            Filter by environment.
        feature_name:
            Filter by feature flag name.
        experiment_id:
            Filter by experiment ID.
        rollout_id:
            Filter by rollout ID.
        incident_id:
            Filter by incident ID.
        correlation_id:
            Filter by correlation ID.
        event_types:
            Filter by one or more event types.
        evidence_kinds:
            Filter by one or more evidence kinds.
        start_time:
            Inclusive event_timestamp lower bound.
        end_time:
            Inclusive event_timestamp upper bound.
        limit:
            Page size (bounded between 1 and MAX_QUERY_LIMIT).
        offset:
            Page offset (>= 0).
        ascending:
            Sort chronological order (True) or reverse chronological (False).

        Returns
        -------
        list[ChronicleEvent]
        """
        if limit < 1 or limit > MAX_QUERY_LIMIT:
            raise ChronicleValidationError(
                f"limit must be between 1 and {MAX_QUERY_LIMIT} (got {limit})."
            )
        if offset < 0:
            raise ChronicleValidationError(
                f"offset must be non-negative (got {offset})."
            )

        with self._session_factory() as session:
            try:
                stmt: Select[Any] = select(ChronicleEventRecord)

                if environment is not None:
                    stmt = stmt.where(ChronicleEventRecord.environment == environment)
                if feature_name is not None:
                    stmt = stmt.where(ChronicleEventRecord.feature_name == feature_name)
                if experiment_id is not None:
                    stmt = stmt.where(ChronicleEventRecord.experiment_id == experiment_id)
                if rollout_id is not None:
                    stmt = stmt.where(ChronicleEventRecord.rollout_id == rollout_id)
                if incident_id is not None:
                    stmt = stmt.where(ChronicleEventRecord.incident_id == incident_id)
                if correlation_id is not None:
                    stmt = stmt.where(ChronicleEventRecord.correlation_id == correlation_id)

                if event_types:
                    type_strings = [et.value for et in event_types]
                    stmt = stmt.where(ChronicleEventRecord.event_type.in_(type_strings))

                if evidence_kinds:
                    kind_strings = [ek.value for ek in evidence_kinds]
                    stmt = stmt.where(ChronicleEventRecord.evidence_kind.in_(kind_strings))

                if start_time is not None:
                    st_utc = start_time.astimezone(timezone.utc) if start_time.tzinfo else start_time.replace(tzinfo=timezone.utc)
                    stmt = stmt.where(ChronicleEventRecord.event_timestamp >= st_utc)

                if end_time is not None:
                    et_utc = end_time.astimezone(timezone.utc) if end_time.tzinfo else end_time.replace(tzinfo=timezone.utc)
                    stmt = stmt.where(ChronicleEventRecord.event_timestamp <= et_utc)

                # Stable chronological ordering
                if ascending:
                    stmt = stmt.order_by(
                        ChronicleEventRecord.event_timestamp.asc(),
                        ChronicleEventRecord.stream_sequence.asc(),
                        ChronicleEventRecord.id.asc(),
                    )
                else:
                    stmt = stmt.order_by(
                        ChronicleEventRecord.event_timestamp.desc(),
                        ChronicleEventRecord.stream_sequence.desc(),
                        ChronicleEventRecord.id.desc(),
                    )

                stmt = stmt.limit(limit).offset(offset)
                records = session.execute(stmt).scalars().all()
                return [self._to_event(r) for r in records]

            except SQLAlchemyError as exc:
                raise ChronicleStorageError(
                    "Database error querying event list.",
                    original_cause=exc,
                ) from None

    def list_streams(self) -> list[dict[str, Any]]:
        """List distinct streams with bounded aggregate metadata.

        Returns one entry per ``stream_key`` containing the event count, first
        and last event timestamps, head sequence, and head event hash. This is
        intentionally metadata-only; callers should use ``get_stream_events``
        when they need the full chain for verification.
        """
        with self._session_factory() as session:
            try:
                stmt = (
                    select(
                        ChronicleEventRecord.stream_key,
                        func.count(ChronicleEventRecord.id).label("event_count"),
                        func.min(ChronicleEventRecord.event_timestamp).label("first_event_timestamp"),
                        func.max(ChronicleEventRecord.event_timestamp).label("last_event_timestamp"),
                        func.max(ChronicleEventRecord.stream_sequence).label("head_sequence"),
                    )
                    .group_by(ChronicleEventRecord.stream_key)
                    .order_by(ChronicleEventRecord.stream_key.asc())
                )
                rows = session.execute(stmt).all()

                streams: list[dict[str, Any]] = []
                for row in rows:
                    head_hash = session.execute(
                        select(ChronicleEventRecord.event_hash)
                        .where(ChronicleEventRecord.stream_key == row.stream_key)
                        .order_by(ChronicleEventRecord.stream_sequence.desc())
                        .limit(1)
                    ).scalar_one_or_none()

                    first_ts = row.first_event_timestamp
                    last_ts = row.last_event_timestamp
                    if first_ts is not None and first_ts.tzinfo is None:
                        first_ts = first_ts.replace(tzinfo=timezone.utc)
                    if last_ts is not None and last_ts.tzinfo is None:
                        last_ts = last_ts.replace(tzinfo=timezone.utc)

                    streams.append(
                        {
                            "stream_key": row.stream_key,
                            "event_count": int(row.event_count),
                            "first_event_timestamp": first_ts,
                            "last_event_timestamp": last_ts,
                            "head_sequence": int(row.head_sequence),
                            "head_event_hash": head_hash,
                        }
                    )
                return streams
            except SQLAlchemyError as exc:
                raise ChronicleStorageError(
                    "Database error querying streams.",
                    original_cause=exc,
                ) from None

    def get_summary(self) -> dict[str, Any]:
        """Return aggregate Chronicle counts without loading event payloads."""
        with self._session_factory() as session:
            try:
                total = session.execute(
                    select(func.count(ChronicleEventRecord.id))
                ).scalar_one()

                kind_rows = session.execute(
                    select(
                        ChronicleEventRecord.evidence_kind,
                        func.count(ChronicleEventRecord.id),
                    ).group_by(ChronicleEventRecord.evidence_kind)
                ).all()

                type_rows = session.execute(
                    select(
                        ChronicleEventRecord.event_type,
                        func.count(ChronicleEventRecord.id),
                    ).group_by(ChronicleEventRecord.event_type)
                ).all()

                bounds = session.execute(
                    select(
                        func.min(ChronicleEventRecord.event_timestamp),
                        func.max(ChronicleEventRecord.event_timestamp),
                        func.count(func.distinct(ChronicleEventRecord.stream_key)),
                    )
                ).one()

                first_ts, last_ts = bounds[0], bounds[1]
                if first_ts is not None and first_ts.tzinfo is None:
                    first_ts = first_ts.replace(tzinfo=timezone.utc)
                if last_ts is not None and last_ts.tzinfo is None:
                    last_ts = last_ts.replace(tzinfo=timezone.utc)

                return {
                    "total_events": int(total),
                    "stream_count": int(bounds[2]),
                    "evidence_kind_counts": {
                        str(kind): int(count) for kind, count in kind_rows
                    },
                    "event_type_counts": {
                        str(ev_type): int(count) for ev_type, count in type_rows
                    },
                    "first_event_timestamp": first_ts,
                    "last_event_timestamp": last_ts,
                }
            except SQLAlchemyError as exc:
                raise ChronicleStorageError(
                    "Database error querying Chronicle summary.",
                    original_cause=exc,
                ) from None

    def get_stream_events(self, stream_key: str) -> list[ChronicleEvent]:
        """Retrieve all events for a stream in strict sequential order (for verification)."""
        with self._session_factory() as session:
            try:
                stmt = (
                    select(ChronicleEventRecord)
                    .where(ChronicleEventRecord.stream_key == stream_key)
                    .order_by(ChronicleEventRecord.stream_sequence.asc())
                )
                records = session.execute(stmt).scalars().all()
                return [self._to_event(r) for r in records]
            except SQLAlchemyError as exc:
                raise ChronicleStorageError(
                    f"Database error querying stream '{stream_key}'.",
                    original_cause=exc,
                ) from None

    @staticmethod
    def _to_event(record: ChronicleEventRecord) -> ChronicleEvent:
        """Convert a database record to an immutable ChronicleEvent model."""
        ev_time = record.event_timestamp
        if ev_time.tzinfo is None:
            ev_time = ev_time.replace(tzinfo=timezone.utc)

        rec_time = record.recorded_timestamp
        if rec_time.tzinfo is None:
            rec_time = rec_time.replace(tzinfo=timezone.utc)

        return ChronicleEvent(
            event_id=record.event_id,
            stream_key=record.stream_key,
            stream_sequence=record.stream_sequence,
            event_type=EventType(record.event_type),
            schema_version=record.schema_version,
            event_timestamp=ev_time,
            recorded_timestamp=rec_time,
            environment=record.environment,
            feature_name=record.feature_name,
            experiment_id=record.experiment_id,
            rollout_id=record.rollout_id,
            incident_id=record.incident_id,
            correlation_id=record.correlation_id,
            source_component=record.source_component,
            evidence_kind=EvidenceKind(record.evidence_kind),
            payload=record.payload,
            payload_hash=record.payload_hash,
            previous_event_hash=record.previous_event_hash,
            event_hash=record.event_hash,
        )


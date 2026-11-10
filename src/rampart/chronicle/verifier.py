"""Cryptographic chain verification and tamper detection for RAMPART Chronicle.

Verifies:
- Payload hash integrity against canonical payload recalculation.
- Event envelope hash integrity against canonical envelope recalculation.
- Sequential chain continuity (genesis check, sequence gaps, previous_event_hash matches).
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Sequence

from pydantic import BaseModel, ConfigDict, Field

from rampart.chronicle.hashing import calculate_event_hash, calculate_payload_hash
from rampart.chronicle.models import ChronicleEvent
from rampart.chronicle.repository import ChronicleRepository


class StreamIntegrityResult(BaseModel):
    """Result of an integrity audit across an event stream."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    stream_key: str
    is_valid: bool
    event_count: int
    checked_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    errors: list[str] = Field(default_factory=list)


class IntegrityVerifier:
    """Auditor for Chronicle event chains and tamper detection."""

    def __init__(self, repository: ChronicleRepository | None = None) -> None:
        """Initialize verifier with an optional repository for direct stream lookups."""
        self._repository = repository

    def verify_stream(
        self,
        stream_key: str,
    ) -> StreamIntegrityResult:
        """Fetch all events for a stream and verify complete chain integrity."""
        if self._repository is None:
            raise RuntimeError("Repository is required to verify a stream by stream_key.")

        events = self._repository.get_stream_events(stream_key)
        return self.verify_events(events, stream_key=stream_key)

    @classmethod
    def verify_events(
        cls,
        events: Sequence[ChronicleEvent],
        stream_key: str | None = None,
    ) -> StreamIntegrityResult:
        """Verify chain integrity across an ordered sequence of events.

        Parameters
        ----------
        events:
            Sequence of ChronicleEvent instances, ordered by stream_sequence ASC.
        stream_key:
            Optional stream name for reporting.

        Returns
        -------
        StreamIntegrityResult
            Structured audit outcome detailing any detected tamper or gaps.
        """
        resolved_stream = stream_key or (events[0].stream_key if events else "empty_stream")
        errors: list[str] = []

        if not events:
            return StreamIntegrityResult(
                stream_key=resolved_stream,
                is_valid=True,
                event_count=0,
                errors=[],
            )

        for idx, event in enumerate(events):
            # 1. Payload hash verification
            recomputed_payload_hash = calculate_payload_hash(event.payload)
            if recomputed_payload_hash != event.payload_hash:
                errors.append(
                    f"Corrupted payload at event '{event.event_id}' (sequence {event.stream_sequence}): "
                    f"recomputed payload hash '{recomputed_payload_hash}' != recorded '{event.payload_hash}'."
                )

            # 2. Previous event link & sequence continuity verification
            if idx == 0:
                if event.stream_sequence != 1:
                    errors.append(
                        f"Stream start sequence error at event '{event.event_id}': "
                        f"sequence is {event.stream_sequence}, expected 1 (gap or missing genesis event)."
                    )
                if event.previous_event_hash is not None:
                    errors.append(
                        f"Genesis event '{event.event_id}' has unexpected non-null "
                        f"previous_event_hash '{event.previous_event_hash}'."
                    )
            else:
                prev_event = events[idx - 1]
                expected_seq = prev_event.stream_sequence + 1
                if event.stream_sequence != expected_seq:
                    errors.append(
                        f"Sequence gap detected: event '{event.event_id}' has sequence {event.stream_sequence}, "
                        f"expected {expected_seq} after prior event '{prev_event.event_id}' (seq {prev_event.stream_sequence})."
                    )
                if event.previous_event_hash != prev_event.event_hash:
                    errors.append(
                        f"Broken chain link at event '{event.event_id}' (sequence {event.stream_sequence}): "
                        f"previous_event_hash '{event.previous_event_hash}' does not match prior "
                        f"event_hash '{prev_event.event_hash}'."
                    )

            # 3. Envelope event hash verification
            recomputed_event_hash = calculate_event_hash(
                event_id=event.event_id,
                stream_key=event.stream_key,
                stream_sequence=event.stream_sequence,
                event_type=event.event_type,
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
                evidence_kind=event.evidence_kind,
                payload_hash=event.payload_hash,
                previous_event_hash=event.previous_event_hash,
            )

            if recomputed_event_hash != event.event_hash:
                errors.append(
                    f"Tampered envelope at event '{event.event_id}' (sequence {event.stream_sequence}): "
                    f"recomputed event_hash '{recomputed_event_hash}' != recorded '{event.event_hash}'."
                )

        return StreamIntegrityResult(
            stream_key=resolved_stream,
            is_valid=len(errors) == 0,
            event_count=len(events),
            errors=errors,
        )


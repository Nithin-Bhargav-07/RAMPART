"""Chronicle audit logging for Prometheus integration operations."""

from __future__ import annotations

import hashlib
import logging
from datetime import datetime, timezone
from typing import Any, Optional

from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.services.errors import ChronicleWriteError
from rampart.chronicle.models import ChronicleEvent, EventType, EvidenceKind
from rampart.chronicle.repository import ChronicleRepository

logger = logging.getLogger("rampart.integrations.prometheus.chronicle")


def _fingerprint_url_for_chronicle(url: str) -> str:
    """Return a stable, non-reversible identifier for a configured endpoint.

    Chronicle is readable by all authenticated roles, so internal hostnames and
    IP addresses must not be persisted in audit payloads.
    """
    return hashlib.sha256(str(url).encode("utf-8")).hexdigest()[:16]


def get_chronicle_repository() -> ChronicleRepository:
    """Return a ChronicleRepository backed by the application database sessionmaker."""
    return ChronicleRepository(session_factory=SessionLocal)


def record_prometheus_connection_event(
    *,
    action: str,  # "CONNECT", "TEST", "DISCONNECT", "UPDATE_MAPPINGS"
    api_url: str,
    success: bool,
    error_message: Optional[str] = None,
    details: Optional[dict[str, Any]] = None,
    session: Optional[Session] = None,
) -> Optional[ChronicleEvent]:
    """Record Prometheus configuration or health events in Chronicle.

    When ``session`` is provided the event is flushed into the caller's
    transaction without committing; the caller must commit or roll back.
    """
    repo = get_chronicle_repository()
    now = datetime.now(timezone.utc)
    endpoint_fingerprint = _fingerprint_url_for_chronicle(api_url)

    event_type = (
        EventType.OPERATOR_APPROVED_ACTION
        if success
        else EventType.PROTECTION_ACTION_FAILED
    )
    evidence_kind = EvidenceKind.OPERATOR_RECORDED

    clean_details: dict[str, Any] = {}
    if details:
        prohibited_suffixes = ("token", "key", "secret", "password")
        for k, v in details.items():
            k_lower = k.lower()
            if any(k_lower.endswith(sfx) or k_lower == sfx for sfx in prohibited_suffixes):
                continue
            if isinstance(v, str) and ("http://" in v.lower() or "https://" in v.lower()):
                continue
            clean_details[k] = v

    payload = {
        "integration": "prometheus",
        "action": action,
        "endpoint_fingerprint": endpoint_fingerprint,
        "success": success,
        "timestamp": now.isoformat(),
        "error_message": error_message,
        "details": clean_details,
    }

    try:
        return repo.append_event(
            event_type=event_type,
            environment="system",
            feature_name="system_prometheus_integration",
            source_component="prometheus_adapter",
            evidence_kind=evidence_kind,
            payload=payload,
            event_timestamp=now,
            session=session,
        )
    except Exception as exc:
        logger.error("Failed to record Prometheus event in Chronicle.", exc_info=True)
        raise ChronicleWriteError(
            "Prometheus integration audit evidence could not be written to the Chronicle journal."
        ) from exc


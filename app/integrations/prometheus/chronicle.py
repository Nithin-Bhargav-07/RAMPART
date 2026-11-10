"""Chronicle audit logging for Prometheus integration operations."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Optional
from urllib.parse import urlparse

from app.database import SessionLocal
from rampart.chronicle.models import ChronicleEvent, EventType, EvidenceKind
from rampart.chronicle.repository import ChronicleRepository

logger = logging.getLogger("rampart.integrations.prometheus.chronicle")


def _sanitize_url_for_chronicle(url: str) -> str:
    """Extract safe host/netloc from URL to prevent violating Chronicle URL restrictions."""
    try:
        parsed = urlparse(url)
        return parsed.netloc or parsed.path or "prometheus_host"
    except Exception:
        return "prometheus_host"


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
) -> Optional[ChronicleEvent]:
    """Record Prometheus configuration or health events in Chronicle."""
    repo = get_chronicle_repository()
    now = datetime.now(timezone.utc)
    safe_host = _sanitize_url_for_chronicle(api_url)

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
        "api_host": safe_host,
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
        )
    except Exception as exc:
        logger.error("Failed to record Prometheus event in Chronicle: %s", exc)
        return None


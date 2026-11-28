"""Chronicle integration helper for Flagsmith adapter operations.

Preserves immutable audit trail of:
- Connection setup, updates, and connection testing.
- Project and environment selection changes.
- Configuration snapshot retrievals (fingerprint, completeness, counts).
- Connection failures and errors (without secrets or sensitive URLs).
- Disconnect events (while retaining historical evidence).

Adheres to Chronicle's strict security boundary:
- Never includes credentials, tokens, or prohibited keys in payloads.
- Replaces raw http(s) URLs with sanitized host identifiers.
- Uses existing Chronicle EventType and EvidenceKind enumerations.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Optional
from urllib.parse import urlparse

from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.services.errors import ChronicleWriteError
from rampart.chronicle.models import ChronicleEvent, EventType, EvidenceKind
from rampart.chronicle.repository import ChronicleRepository

logger = logging.getLogger("rampart.integrations.flagsmith.chronicle")

ADAPTER_VERSION = "0.2.0"
SOURCE_COMPONENT = "flagsmith_adapter"


def _sanitize_url_for_chronicle(url: str) -> str:
    """Extract safe host/netloc from URL to prevent violating Chronicle URL restrictions."""
    try:
        parsed = urlparse(url)
        return parsed.netloc or parsed.path or "flagsmith_host"
    except Exception:
        return "flagsmith_host"


def get_chronicle_repository() -> ChronicleRepository:
    """Return a ChronicleRepository backed by the application database sessionmaker."""
    return ChronicleRepository(session_factory=SessionLocal)


def record_connection_event(
    *,
    action: str,  # "CONNECT", "TEST", "REPLACE_CREDENTIALS"
    api_url: str,
    success: bool,
    environment_name: str = "system",
    project_id: Optional[int] = None,
    project_name: Optional[str] = None,
    error_message: Optional[str] = None,
    details: Optional[dict[str, Any]] = None,
    correlation_id: Optional[str] = None,
    session: Optional[Session] = None,
) -> Optional[ChronicleEvent]:
    """Record a connection setup or testing event in Chronicle.

    When ``session`` is provided the event is flushed into the caller's
    transaction without committing; the caller must commit or roll back.
    """
    repo = get_chronicle_repository()
    now = datetime.now(timezone.utc)
    safe_host = _sanitize_url_for_chronicle(api_url)

    event_type = (
        EventType.OPERATOR_APPROVED_ACTION
        if success
        else EventType.PROTECTION_ACTION_FAILED
    )
    evidence_kind = (
        EvidenceKind.OPERATOR_RECORDED
        if action in ("CONNECT", "REPLACE_CREDENTIALS")
        else EvidenceKind.SYSTEM_GENERATED
    )

    payload: dict[str, Any] = {
        "operation": action,
        "source_host": safe_host,
        "success": success,
        "adapter_version": ADAPTER_VERSION,
        "timestamp": now.isoformat(),
    }
    if project_id is not None:
        payload["project_id"] = project_id
    if project_name is not None:
        payload["project_name"] = project_name
    if error_message:
        payload["error_summary"] = error_message[:256]
    if details:
        # Sanitize details to ensure no URLs or prohibited keys
        for k, v in details.items():
            k_lower = k.lower()
            if any(bad in k_lower for bad in ("url", "secret", "token", "key", "password", "auth", "identity")):
                continue
            if isinstance(v, str) and ("http://" in v or "https://" in v):
                continue
            if not isinstance(v, (dict, list)) and k not in payload:
                payload[k] = str(v) if not isinstance(v, (int, float, bool)) else v

    try:
        return repo.append_event(
            event_type=event_type,
            environment=environment_name or "system",
            feature_name="flagsmith_integration",
            source_component=SOURCE_COMPONENT,
            evidence_kind=evidence_kind,
            payload=payload,
            stream_key=f"flagsmith:{environment_name or 'system'}",
            correlation_id=correlation_id,
            event_timestamp=now,
            session=session,
        )
    except Exception as exc:
        logger.error("Failed to record connection event in Chronicle.", exc_info=True)
        raise ChronicleWriteError(
            "Flagsmith connection audit evidence could not be written to the Chronicle journal."
        ) from exc


def record_selection_event(
    *,
    project_id: int,
    project_name: str,
    environment_id: int,
    environment_name: str,
    api_url: str,
    correlation_id: Optional[str] = None,
    session: Optional[Session] = None,
) -> Optional[ChronicleEvent]:
    """Record project and environment targeting selection change in Chronicle.

    When ``session`` is provided the event is flushed into the caller's
    transaction without committing; the caller must commit or roll back.
    """
    repo = get_chronicle_repository()
    now = datetime.now(timezone.utc)
    safe_host = _sanitize_url_for_chronicle(api_url)

    payload: dict[str, Any] = {
        "operation": "SELECTION_CHANGED",
        "source_host": safe_host,
        "project_id": project_id,
        "project_name": project_name,
        "environment_id": environment_id,
        "environment_name": environment_name,
        "adapter_version": ADAPTER_VERSION,
        "timestamp": now.isoformat(),
    }

    try:
        return repo.append_event(
            event_type=EventType.OPERATOR_APPROVED_ACTION,
            environment=environment_name,
            feature_name="flagsmith_integration",
            source_component=SOURCE_COMPONENT,
            evidence_kind=EvidenceKind.OPERATOR_RECORDED,
            payload=payload,
            stream_key=f"flagsmith:{environment_name}",
            correlation_id=correlation_id,
            event_timestamp=now,
            session=session,
        )
    except Exception as exc:
        logger.error("Failed to record selection event in Chronicle.", exc_info=True)
        raise ChronicleWriteError(
            "Flagsmith selection-change audit evidence could not be written to the Chronicle journal."
        ) from exc


def record_snapshot_retrieval_event(
    *,
    snapshot_id: str,
    project_id: int,
    project_name: str,
    environment_id: int,
    environment_name: str,
    fingerprint: str,
    completeness: str,
    is_trusted: bool,
    features_count: int,
    feature_states_count: int,
    segments_count: int,
    feature_segments_count: int,
    issues_count: int,
    source_origin: str,
    retrieved_at: datetime,
    provenance: str = "SYNTHETIC_FIXTURE",
    integration_id: Optional[int] = None,
    correlation_id: Optional[str] = None,
    session: Optional[Session] = None,
) -> Optional[ChronicleEvent]:
    """Record configuration snapshot retrieval and fingerprint in Chronicle.

    When ``session`` is provided the event is flushed into the caller's
    transaction without committing; the caller must commit or roll back.
    """
    repo = get_chronicle_repository()
    safe_host = _sanitize_url_for_chronicle(source_origin)

    payload: dict[str, Any] = {
        "snapshot_id": snapshot_id,
        "source_host": safe_host,
        "project_id": project_id,
        "project_name": project_name,
        "environment_id": environment_id,
        "environment_name": environment_name,
        "fingerprint": fingerprint,
        "completeness": completeness,
        "is_trusted": is_trusted,
        "provenance": provenance,
        "integration_id": integration_id,
        "features_count": features_count,
        "feature_states_count": feature_states_count,
        "segments_count": segments_count,
        "feature_segments_count": feature_segments_count,
        "issues_count": issues_count,
        "adapter_version": ADAPTER_VERSION,
        "retrieved_at": retrieved_at.isoformat(),
    }

    evidence_kind = (
        EvidenceKind.SYSTEM_GENERATED
        if provenance == "FLAGSMITH_LIVE"
        else EvidenceKind.SIMULATED
    )

    try:
        return repo.append_event(
            event_type=EventType.ROLLOUT_CONFIG_VALIDATED,
            environment=environment_name,
            feature_name="flagsmith_snapshot",
            source_component=SOURCE_COMPONENT,
            evidence_kind=evidence_kind,
            payload=payload,
            stream_key=f"flagsmith:{environment_name}",
            correlation_id=correlation_id,
            event_timestamp=retrieved_at,
            session=session,
        )
    except Exception as exc:
        logger.error("Failed to record snapshot retrieval event in Chronicle.", exc_info=True)
        raise ChronicleWriteError(
            "Flagsmith snapshot audit evidence could not be written to the Chronicle journal."
        ) from exc


def record_disconnect_event(
    *,
    api_url: str,
    project_id: Optional[int] = None,
    environment_name: Optional[str] = None,
    correlation_id: Optional[str] = None,
    session: Optional[Session] = None,
) -> Optional[ChronicleEvent]:
    """Record integration disconnection in Chronicle, noting historical evidence preservation.

    When ``session`` is provided the event is flushed into the caller's
    transaction without committing; the caller must commit or roll back.
    """
    repo = get_chronicle_repository()
    now = datetime.now(timezone.utc)
    safe_host = _sanitize_url_for_chronicle(api_url)
    env = environment_name or "system"

    payload: dict[str, Any] = {
        "operation": "DISCONNECTED",
        "source_host": safe_host,
        "historical_evidence_retained": True,
        "adapter_version": ADAPTER_VERSION,
        "timestamp": now.isoformat(),
    }
    if project_id is not None:
        payload["project_id"] = project_id

    try:
        return repo.append_event(
            event_type=EventType.OPERATOR_APPROVED_ACTION,
            environment=env,
            feature_name="flagsmith_integration",
            source_component=SOURCE_COMPONENT,
            evidence_kind=EvidenceKind.OPERATOR_RECORDED,
            payload=payload,
            stream_key=f"flagsmith:{env}",
            correlation_id=correlation_id,
            event_timestamp=now,
            session=session,
        )
    except Exception as exc:
        logger.error("Failed to record disconnect event in Chronicle.", exc_info=True)
        raise ChronicleWriteError(
            "Flagsmith disconnect audit evidence could not be written to the Chronicle journal."
        ) from exc

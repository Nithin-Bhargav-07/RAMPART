"""Regression tests for evidence-integrity guarantees.

Covers the Batch 1 findings:

* Chronicle write failures in integration audit helpers must surface as typed
  errors instead of being silently swallowed.
* Snapshot-retrieval audit events must not default to live provenance.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List

import pytest

import app.integrations.flagsmith.chronicle as flagsmith_chronicle
import app.integrations.prometheus.chronicle as prometheus_chronicle
from app.services.errors import ChronicleWriteError
from rampart.chronicle.models import EvidenceKind


class _FailingRepository:
    """Repository stub whose append always fails."""

    def append_event(self, **kwargs: Any) -> Any:
        raise RuntimeError("chronicle backend unavailable")


class _CapturingRepository:
    """Repository stub that records append_event calls."""

    def __init__(self) -> None:
        self.calls: List[Dict[str, Any]] = []

    def append_event(self, **kwargs: Any) -> Dict[str, Any]:
        self.calls.append(kwargs)
        return kwargs


def test_flagsmith_connection_event_raises_on_write_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        flagsmith_chronicle, "get_chronicle_repository", lambda: _FailingRepository()
    )

    with pytest.raises(ChronicleWriteError):
        flagsmith_chronicle.record_connection_event(
            action="CONNECT",
            api_url="https://flagsmith.example.com/api/v1",
            success=True,
        )


def test_flagsmith_selection_event_raises_on_write_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        flagsmith_chronicle, "get_chronicle_repository", lambda: _FailingRepository()
    )

    with pytest.raises(ChronicleWriteError):
        flagsmith_chronicle.record_selection_event(
            project_id=1,
            project_name="Web Store",
            environment_id=2,
            environment_name="production",
            api_url="https://flagsmith.example.com/api/v1",
        )


def test_flagsmith_snapshot_event_raises_on_write_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        flagsmith_chronicle, "get_chronicle_repository", lambda: _FailingRepository()
    )

    with pytest.raises(ChronicleWriteError):
        flagsmith_chronicle.record_snapshot_retrieval_event(
            snapshot_id="snap-1",
            project_id=1,
            project_name="Web Store",
            environment_id=2,
            environment_name="production",
            fingerprint="f" * 64,
            completeness="COMPLETE",
            is_trusted=True,
            features_count=1,
            feature_states_count=1,
            segments_count=0,
            feature_segments_count=0,
            issues_count=0,
            source_origin="https://flagsmith.example.com/api/v1",
            retrieved_at=datetime.now(timezone.utc),
        )


def test_flagsmith_disconnect_event_raises_on_write_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        flagsmith_chronicle, "get_chronicle_repository", lambda: _FailingRepository()
    )

    with pytest.raises(ChronicleWriteError):
        flagsmith_chronicle.record_disconnect_event(
            api_url="https://flagsmith.example.com/api/v1",
        )


def test_prometheus_connection_event_raises_on_write_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        prometheus_chronicle, "get_chronicle_repository", lambda: _FailingRepository()
    )

    with pytest.raises(ChronicleWriteError):
        prometheus_chronicle.record_prometheus_connection_event(
            action="CONNECT",
            api_url="https://prometheus.example.com",
            success=True,
        )


def test_snapshot_retrieval_defaults_to_synthetic_provenance(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Omitting provenance must never classify a snapshot as live evidence."""
    repo = _CapturingRepository()
    monkeypatch.setattr(
        flagsmith_chronicle, "get_chronicle_repository", lambda: repo
    )

    flagsmith_chronicle.record_snapshot_retrieval_event(
        snapshot_id="snap-default",
        project_id=1,
        project_name="Web Store",
        environment_id=2,
        environment_name="production",
        fingerprint="f" * 64,
        completeness="COMPLETE",
        is_trusted=True,
        features_count=1,
        feature_states_count=1,
        segments_count=0,
        feature_segments_count=0,
        issues_count=0,
        source_origin="https://flagsmith.example.com/api/v1",
        retrieved_at=datetime.now(timezone.utc),
    )

    assert len(repo.calls) == 1
    call = repo.calls[0]
    assert call["payload"]["provenance"] == "SYNTHETIC_FIXTURE"
    assert call["evidence_kind"] == EvidenceKind.SIMULATED

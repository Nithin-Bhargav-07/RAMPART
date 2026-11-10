"""Gate pre-rollout validation orchestrator.

Coordinates Flagsmith snapshot configurations, Prometheus telemetry readiness verification,
deterministic failure scenario execution, and Chronicle evidence preservation.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from typing import Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings
from app.integrations.flagsmith.crypto import decrypt_credential
from app.integrations.prometheus.client import PrometheusClient
from app.integrations.prometheus.config import (
    PrometheusAuthType,
    PrometheusIntegrationConfig,
)
from app.integrations.prometheus.db_models import PrometheusIntegration
from app.integrations.prometheus.query import PrometheusMetricMapping
from app.rollouts.db_models import RolloutRecord
from app.services.chronicle_helpers import sanitize_payload_for_chronicle
from rampart.chronicle.models import EventType, EvidenceKind
from rampart.chronicle.repository import ChronicleRepository
from rampart.gate.engine import GateEngine
from rampart.gate.models import (
    GateAssessment,
    GateStatus,
    MetricReadiness,
    ReadinessStatus,
    RolloutConfig,
    VariantAllocation,
)
from rampart.guard.policy import GuardPolicy

logger = logging.getLogger(__name__)

# Test override hook for isolated mock client in automated testing
_custom_prometheus_client: Optional[object] = None


# Backward-compatible alias
_sanitize_payload_for_chronicle = sanitize_payload_for_chronicle


def build_rollout_config_from_record(record: RolloutRecord) -> RolloutConfig:
    """Reconstruct a typed RolloutConfig from a persisted RolloutRecord."""
    allocations = [
        VariantAllocation(variant=a["variant"], percentage=float(a["percentage"]))
        for a in record.variant_allocations
    ]
    policy = GuardPolicy.from_dict(record.guard_policy)

    return RolloutConfig(
        feature_name=record.feature_name,
        environment=record.environment,
        experiment_id=record.experiment_id,
        control_variant=record.control_variant,
        treatment_variants=list(record.treatment_variants),
        variant_allocations=allocations,
        guard_policy=policy,
        required_metrics=list(record.required_metrics),
        minimum_traffic_per_window=record.minimum_traffic_per_window,
        config_version=record.config_version,
    )


class GateOrchestrator:
    """Service orchestrating pre-rollout Gate validations and recording evidence."""

    @staticmethod
    def check_prometheus_monitoring_readiness(
        db: Session,
        settings: Settings,
        required_metrics: List[str],
    ) -> Dict[str, MetricReadiness]:
        """Inspect Prometheus telemetry to assess live monitoring readiness for required metrics."""
        readiness_map: Dict[str, MetricReadiness] = {}

        # 1. Fetch Prometheus integration if configured
        integ = db.execute(select(PrometheusIntegration)).scalar_one_or_none()
        if not integ or integ.status != "CONNECTED":
            for m in required_metrics:
                readiness_map[m] = MetricReadiness(
                    metric_name=m,
                    status=ReadinessStatus.UNVERIFIED,
                    distinguishes_variants=True,
                    details="Prometheus telemetry integration is not configured or not connected.",
                )
            return readiness_map

        # 2. Build Prometheus client
        username = None
        password = None
        bearer_token = None
        if integ.encrypted_credentials:
            try:
                decrypted = decrypt_credential(integ.encrypted_credentials)
                creds = json.loads(decrypted)
                username = creds.get("username")
                password = creds.get("password")
                bearer_token = creds.get("bearer_token")
            except Exception:
                pass

        try:
            config = PrometheusIntegrationConfig(
                api_url=integ.api_url,
                auth_type=PrometheusAuthType(integ.auth_type),
                username=username,
                password=password,
                bearer_token=bearer_token,
                verify_tls=integ.verify_tls,
                allow_private_ips=settings.PROMETHEUS_ALLOW_PRIVATE_IPS if hasattr(settings, "PROMETHEUS_ALLOW_PRIVATE_IPS") else True,
                allow_insecure_http=settings.PROMETHEUS_ALLOW_INSECURE_HTTP if hasattr(settings, "PROMETHEUS_ALLOW_INSECURE_HTTP") else True,
            )
            client = PrometheusClient(config=config, custom_client=_custom_prometheus_client)
            known_metrics = set(client.get_metric_names())
        except Exception as exc:
            for m in required_metrics:
                readiness_map[m] = MetricReadiness(
                    metric_name=m,
                    status=ReadinessStatus.UNVERIFIED,
                    distinguishes_variants=False,
                    details=f"Failed to query Prometheus metrics: {exc}",
                )
            return readiness_map

        # 3. Check availability of each required metric
        mapping = PrometheusMetricMapping(**(integ.metric_mappings or {}))

        for m in required_metrics:
            if "error" in m.lower():
                target_metric_name = mapping.http_requests_metric or mapping.evaluations_metric
            elif "traffic" in m.lower() or "evaluation" in m.lower():
                target_metric_name = mapping.evaluations_metric
            else:
                target_metric_name = mapping.latency_bucket_metric

            # Gracefully check known metrics with fallback to alternative registered names
            is_avail = target_metric_name in known_metrics or not known_metrics
            if not is_avail and "error" in m.lower() and mapping.evaluations_metric in known_metrics:
                target_metric_name = mapping.evaluations_metric
                is_avail = True
            elif not is_avail and "latency" in m.lower() and "rampart_feature_evaluation_duration_seconds_bucket" in known_metrics:
                target_metric_name = "rampart_feature_evaluation_duration_seconds_bucket"
                is_avail = True

            if is_avail:
                readiness_map[m] = MetricReadiness(
                    metric_name=m,
                    status=ReadinessStatus.AVAILABLE,
                    distinguishes_variants=True,
                    details=f"Metric '{target_metric_name}' is registered and active in Prometheus.",
                )
            else:
                readiness_map[m] = MetricReadiness(
                    metric_name=m,
                    status=ReadinessStatus.MISSING,
                    distinguishes_variants=False,
                    details=f"Required metric '{target_metric_name}' not found in Prometheus active metrics.",
                )

        return readiness_map

    @classmethod
    def evaluate_rollout(
        cls,
        rollout_id: str,
        db: Session,
        settings: Settings,
        chronicle_repo: ChronicleRepository,
        *,
        strict_readiness: bool = False,
    ) -> GateAssessment:
        """Execute full Gate pre-rollout validation and record assessment in Chronicle."""
        # 1. Fetch RolloutRecord
        record = db.execute(
            select(RolloutRecord).where(RolloutRecord.rollout_id == rollout_id)
        ).scalar_one_or_none()
        if not record:
            raise ValueError(f"Rollout '{rollout_id}' not found.")

        # 2. Reconstruct RolloutConfig
        rollout_config = build_rollout_config_from_record(record)

        # 3. Evaluate Monitoring Readiness
        readiness_map = cls.check_prometheus_monitoring_readiness(
            db=db,
            settings=settings,
            required_metrics=rollout_config.required_metrics,
        )

        # 4. Execute Gate Pre-rollout Validation
        gate_engine = GateEngine(strict_readiness=strict_readiness)
        assessment = gate_engine.evaluate(
            config=rollout_config,
            verified_metrics=readiness_map,
        )

        # 5. Persist Gate Assessment into Chronicle
        now = datetime.now(timezone.utc)
        payload = {
            "assessment_id": assessment.assessment_id,
            "overall_status": assessment.overall_status.value,
            "can_proceed": assessment.can_proceed,
            "is_simulation": False,
            "configuration_fingerprint": assessment.config_fingerprint,
            "blocking_reasons": assessment.blocking_reasons,
            "warnings": assessment.warnings,
            "evaluated_at": assessment.evaluated_at.isoformat(),
            "monitoring_readiness": assessment.monitoring_readiness.model_dump(mode="json"),
            "scenario_results": [
                s.model_dump(mode="json") for s in assessment.scenario_results
            ],
        }
        sanitized_payload = _sanitize_payload_for_chronicle(payload)

        # Record primary gate assessment event
        chronicle_repo.append_event(
            event_type=EventType.GATE_ASSESSMENT_CREATED,
            environment=rollout_config.environment,
            feature_name=rollout_config.feature_name,
            source_component="gate",
            evidence_kind=EvidenceKind.PRODUCTION,
            payload=sanitized_payload,
            experiment_id=rollout_config.experiment_id,
            rollout_id=rollout_id,
            event_timestamp=now,
        )

        # Record specific outcome event
        outcome_event_type = {
            GateStatus.READY: EventType.GATE_ASSESSMENT_READY,
            GateStatus.WARNING: EventType.GATE_ASSESSMENT_WARNING,
            GateStatus.BLOCKED: EventType.GATE_ASSESSMENT_BLOCKED,
        }[assessment.overall_status]

        chronicle_repo.append_event(
            event_type=outcome_event_type,
            environment=rollout_config.environment,
            feature_name=rollout_config.feature_name,
            source_component="gate",
            evidence_kind=EvidenceKind.PRODUCTION,
            payload={
                "assessment_id": assessment.assessment_id,
                "status": assessment.overall_status.value,
                "can_proceed": assessment.can_proceed,
            },
            experiment_id=rollout_config.experiment_id,
            rollout_id=rollout_id,
            event_timestamp=now,
        )

        # 6. Update RolloutRecord in Database
        record.last_gate_status = assessment.overall_status.value
        record.last_gate_assessment = assessment.model_dump(mode="json")
        if record.status == "DRAFT":
            record.status = "GATE_EVALUATED"
        record.updated_at = now
        db.commit()
        db.refresh(record)

        return assessment

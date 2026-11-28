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
from app.integrations.prometheus.query import (
    PrometheusMetricMapping,
    build_label_selector,
)
from app.rollouts.db_models import RolloutRecord
from app.services.chronicle_helpers import sanitize_payload_for_chronicle
from app.services.errors import ChronicleWriteError, RolloutNotFoundError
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
    def _resolve_target_metric(metric_name: str, mapping: PrometheusMetricMapping) -> str:
        """Map a RAMPART metric name to its configured Prometheus metric name."""
        lowered = metric_name.lower()
        if "error" in lowered:
            return mapping.http_requests_metric or mapping.evaluations_metric
        if "traffic" in lowered or "evaluation" in lowered:
            return mapping.evaluations_metric
        return mapping.latency_bucket_metric

    @staticmethod
    def _custom_query_configured(metric_name: str, mapping: PrometheusMetricMapping) -> bool:
        lowered = metric_name.lower()
        if "error" in lowered:
            return bool(mapping.custom_error_query)
        if "traffic" in lowered or "evaluation" in lowered:
            return bool(mapping.custom_traffic_query)
        return bool(mapping.custom_latency_p95_query)

    @staticmethod
    def _series_exists(
        client: PrometheusClient,
        mapping: PrometheusMetricMapping,
        metric_name: str,
        feature_name: str,
        variant_name: str,
    ) -> bool:
        """Return True when Prometheus has a live series for this metric/variant.

        This checks the actual control and treatment label values for the
        rollout's feature, rather than merely checking that a variant label
        exists somewhere in the registry.
        """
        selector = build_label_selector(
            {
                mapping.feature_label: feature_name,
                mapping.variant_label: variant_name,
                **mapping.extra_labels,
            }
        )
        result = client.query(f"count({metric_name}{selector})")
        if result.is_empty:
            return False
        return any(
            series.value is not None and series.value > 0 for series in result.series
        )

    @classmethod
    def check_prometheus_monitoring_readiness(
        cls,
        db: Session,
        settings: Settings,
        rollout_config: RolloutConfig,
    ) -> Dict[str, MetricReadiness]:
        """Inspect Prometheus telemetry to assess live monitoring readiness.

        Availability is checked against the Prometheus metric registry, and
        variant attribution is verified by querying live control and treatment
        series for the rollout's feature. Existence of a ``variant`` label
        alone is not treated as sufficient evidence.
        """
        readiness_map: Dict[str, MetricReadiness] = {}
        required_metrics = rollout_config.required_metrics

        if not required_metrics:
            return readiness_map

        # 1. Fetch Prometheus integration if configured
        integ = db.execute(select(PrometheusIntegration)).scalar_one_or_none()
        if not integ or integ.status != "CONNECTED":
            for m in required_metrics:
                readiness_map[m] = MetricReadiness(
                    metric_name=m,
                    status=ReadinessStatus.UNVERIFIED,
                    distinguishes_variants=False,
                    details=(
                        "Prometheus telemetry integration is not configured or not connected; "
                        "control/treatment attribution was not verified."
                    ),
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
                logger.warning("Stored Prometheus credentials could not be decrypted.")

        try:
            config = PrometheusIntegrationConfig(
                api_url=integ.api_url,
                auth_type=PrometheusAuthType(integ.auth_type),
                username=username,
                password=password,
                bearer_token=bearer_token,
                verify_tls=integ.verify_tls,
                allow_private_ips=settings.PROMETHEUS_ALLOW_PRIVATE_IPS,
                allow_insecure_http=settings.PROMETHEUS_ALLOW_INSECURE_HTTP,
            )
            client = PrometheusClient(config=config, custom_client=_custom_prometheus_client)
            known_metrics = set(client.get_metric_names())
        except Exception:
            logger.error("Prometheus metric discovery failed during Gate readiness check.", exc_info=True)
            for m in required_metrics:
                readiness_map[m] = MetricReadiness(
                    metric_name=m,
                    status=ReadinessStatus.UNVERIFIED,
                    distinguishes_variants=False,
                    details=(
                        "Prometheus metric discovery failed; live readiness and "
                        "control/treatment attribution could not be verified."
                    ),
                )
            return readiness_map

        if not known_metrics:
            for m in required_metrics:
                readiness_map[m] = MetricReadiness(
                    metric_name=m,
                    status=ReadinessStatus.UNVERIFIED,
                    distinguishes_variants=False,
                    details=(
                        "Prometheus returned no active metric names; metric availability "
                        "and variant attribution could not be verified."
                    ),
                )
            return readiness_map

        # 3. Check availability and real control/treatment attribution per metric
        mapping = PrometheusMetricMapping(**(integ.metric_mappings or {}))
        allocated = {
            allocation.variant
            for allocation in rollout_config.variant_allocations
            if allocation.percentage > 0
        }
        candidate_variants = [rollout_config.control_variant, *rollout_config.treatment_variants]
        variants_to_verify = [v for v in candidate_variants if v in allocated] or candidate_variants

        for m in required_metrics:
            target_metric_name = cls._resolve_target_metric(m, mapping)

            # Fallback to alternative registered metric names for legacy deployments.
            if target_metric_name not in known_metrics and "error" in m.lower():
                if mapping.evaluations_metric in known_metrics:
                    target_metric_name = mapping.evaluations_metric
            elif target_metric_name not in known_metrics and "latency" in m.lower():
                fallback_bucket = "rampart_feature_evaluation_duration_seconds_bucket"
                if fallback_bucket in known_metrics:
                    target_metric_name = fallback_bucket

            if target_metric_name not in known_metrics:
                readiness_map[m] = MetricReadiness(
                    metric_name=m,
                    status=ReadinessStatus.MISSING,
                    distinguishes_variants=False,
                    details=(
                        f"Required metric '{target_metric_name}' is not registered in Prometheus."
                    ),
                )
                continue

            if cls._custom_query_configured(m, mapping):
                readiness_map[m] = MetricReadiness(
                    metric_name=m,
                    status=ReadinessStatus.UNVERIFIED,
                    distinguishes_variants=False,
                    details=(
                        f"Metric '{target_metric_name}' uses a custom PromQL query; "
                        "automatic control/treatment attribution verification is not available."
                    ),
                )
                continue

            try:
                missing_variants = [
                    variant
                    for variant in variants_to_verify
                    if not cls._series_exists(
                        client=client,
                        mapping=mapping,
                        metric_name=target_metric_name,
                        feature_name=rollout_config.feature_name,
                        variant_name=variant,
                    )
                ]
            except Exception:
                logger.error(
                    "Prometheus attribution query failed for metric '%s'.",
                    target_metric_name,
                    exc_info=True,
                )
                readiness_map[m] = MetricReadiness(
                    metric_name=m,
                    status=ReadinessStatus.UNVERIFIED,
                    distinguishes_variants=False,
                    details=(
                        f"Metric '{target_metric_name}' is registered, but live "
                        "control/treatment attribution could not be verified."
                    ),
                )
                continue

            if missing_variants:
                readiness_map[m] = MetricReadiness(
                    metric_name=m,
                    status=ReadinessStatus.AVAILABLE,
                    distinguishes_variants=False,
                    details=(
                        f"Metric '{target_metric_name}' is registered, but no live series "
                        f"was found for variant(s): {', '.join(missing_variants)}."
                    ),
                )
            else:
                readiness_map[m] = MetricReadiness(
                    metric_name=m,
                    status=ReadinessStatus.AVAILABLE,
                    distinguishes_variants=True,
                    details=(
                        f"Metric '{target_metric_name}' has live control and treatment "
                        f"series for variants: {', '.join(variants_to_verify)}."
                    ),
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
            raise RolloutNotFoundError(f"Rollout '{rollout_id}' not found.")

        # 2. Reconstruct RolloutConfig
        rollout_config = build_rollout_config_from_record(record)

        # 3. Evaluate Monitoring Readiness
        readiness_map = cls.check_prometheus_monitoring_readiness(
            db=db,
            settings=settings,
            rollout_config=rollout_config,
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
            # Gate scenario execution is deterministic simulation, never
            # production evidence. Both keys are emitted for compatibility
            # with existing Chronicle consumers.
            "is_simulation": True,
            "is_simulated_evidence": True,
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

        try:
            # Record primary gate assessment event first so the full evidence
            # payload is durable before the derived outcome event.
            chronicle_repo.append_event(
                event_type=EventType.GATE_ASSESSMENT_CREATED,
                environment=rollout_config.environment,
                feature_name=rollout_config.feature_name,
                source_component="gate",
                evidence_kind=EvidenceKind.SIMULATED,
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
                evidence_kind=EvidenceKind.SIMULATED,
                payload={
                    "assessment_id": assessment.assessment_id,
                    "status": assessment.overall_status.value,
                    "can_proceed": assessment.can_proceed,
                    "is_simulation": True,
                    "is_simulated_evidence": True,
                },
                experiment_id=rollout_config.experiment_id,
                rollout_id=rollout_id,
                event_timestamp=now,
            )
        except Exception as exc:
            logger.error(
                "Gate assessment could not be written to Chronicle for rollout '%s'.",
                rollout_id,
                exc_info=True,
            )
            raise ChronicleWriteError(
                "Gate evidence could not be written to the Chronicle journal."
            ) from exc

        # 6. Update RolloutRecord in Database
        record.last_gate_status = assessment.overall_status.value
        record.last_gate_assessment = assessment.model_dump(mode="json")
        if record.status == "DRAFT":
            record.status = "GATE_EVALUATED"
        record.updated_at = now
        db.commit()
        db.refresh(record)

        return assessment

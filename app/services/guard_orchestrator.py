"""Guard operational risk evaluation orchestrator.

Coordinates Prometheus telemetry extraction, stateful Guard risk assessment,
consecutive breach/recovery tracking, state persistence, and Chronicle audit logging.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from typing import Optional, Tuple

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
from app.integrations.prometheus.normalizer import PrometheusNormalizer
from app.integrations.prometheus.query import PrometheusMetricMapping
from app.rollouts.db_models import GuardStateRecord, RolloutRecord
from app.services.errors import (
    ChronicleWriteError,
    InvalidObservationWindowError,
    PrometheusNotConfiguredError,
    RolloutNotFoundError,
)
from app.services.gate_orchestrator import (
    _sanitize_payload_for_chronicle,
    build_rollout_config_from_record,
)
from rampart.chronicle.models import EventType, EvidenceKind
from rampart.chronicle.repository import ChronicleRepository
from rampart.guard.engine import GuardEngine
from rampart.guard.models import GuardAssessment, NormalizedObservation
from rampart.guard.state import GuardState

logger = logging.getLogger(__name__)

# Test override hook for isolated mock client in automated testing
_custom_prometheus_client: Optional[object] = None


class DuplicateWindowError(Exception):
    """Raised when an observation window has already been processed for this rollout."""


class GuardOrchestrator:
    """Service orchestrating operational Guard evaluations and state preservation."""

    @staticmethod
    def _build_prometheus_client(
        db: Session,
        settings: Settings,
    ) -> Tuple[PrometheusClient, PrometheusMetricMapping]:
        """Construct an authenticated PrometheusClient and mapping from stored integration."""
        integ = db.execute(select(PrometheusIntegration)).scalar_one_or_none()
        if not integ or integ.status != "CONNECTED":
            raise PrometheusNotConfiguredError(
                "Prometheus integration is not configured or not connected."
            )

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
        mapping = PrometheusMetricMapping(**(integ.metric_mappings or {}))
        return PrometheusClient(config=config, custom_client=_custom_prometheus_client), mapping

    @classmethod
    def evaluate_rollout(
        cls,
        rollout_id: str,
        window_start: datetime,
        window_end: datetime,
        db: Session,
        settings: Settings,
        chronicle_repo: ChronicleRepository,
        *,
        custom_observation: Optional[NormalizedObservation] = None,
        custom_client: Optional[PrometheusClient] = None,
    ) -> Tuple[GuardAssessment, GuardState]:
        """Perform a stateful Guard evaluation over a telemetry window.

        Parameters
        ----------
        rollout_id:
            Unique identifier of the rollout.
        window_start:
            Start of observation window (UTC).
        window_end:
            End of observation window (UTC).
        db:
            SQLAlchemy database session.
        settings:
            Application configuration settings.
        chronicle_repo:
            Chronicle repository for immutable event recording.
        custom_observation:
            Optional pre-constructed NormalizedObservation (for testing or direct injection).
        custom_client:
            Optional PrometheusClient override.

        Returns
        -------
        Tuple[GuardAssessment, GuardState]
        """
        w_start = window_start if window_start.tzinfo else window_start.replace(tzinfo=timezone.utc)
        w_end = window_end if window_end.tzinfo else window_end.replace(tzinfo=timezone.utc)

        if w_start >= w_end:
            raise InvalidObservationWindowError(
                "Observation window start must be strictly before window end."
            )

        # 1. Fetch RolloutRecord
        rollout_rec = db.execute(
            select(RolloutRecord).where(RolloutRecord.rollout_id == rollout_id)
        ).scalar_one_or_none()
        if not rollout_rec:
            raise RolloutNotFoundError(f"Rollout '{rollout_id}' not found.")

        rollout_config = build_rollout_config_from_record(rollout_rec)

        # 2. Duplicate window detection
        window_key = f"{w_start.isoformat()}_{w_end.isoformat()}"

        state_rec = db.execute(
            select(GuardStateRecord).where(GuardStateRecord.rollout_id == rollout_id)
        ).scalar_one_or_none()

        if state_rec is not None and state_rec.last_window_key == window_key:
            raise DuplicateWindowError(
                f"Observation window '{window_key}' has already been processed for rollout '{rollout_id}'."
            )

        # 3. Load or initialize GuardState
        if state_rec is not None and state_rec.state_payload:
            previous_state = GuardState.from_dict(state_rec.state_payload)
        else:
            previous_state = GuardState.initialize(
                feature_name=rollout_config.feature_name,
                experiment_id=rollout_config.experiment_id,
            )

        # 4. Collect Normalized Observation
        if custom_observation is not None:
            observation = custom_observation
        else:
            if custom_client is not None:
                client = custom_client
                mapping = PrometheusMetricMapping()
            else:
                client, mapping = cls._build_prometheus_client(db=db, settings=settings)

            normalizer = PrometheusNormalizer(client=client, metric_mapping=mapping)
            observation = normalizer.collect_observation(
                rollout=rollout_config,
                window_start=w_start,
                window_end=w_end,
                evaluated_at=datetime.now(timezone.utc),
            )

        # 5. Evaluate Risk via GuardEngine
        engine = GuardEngine(policy=rollout_config.guard_policy)
        assessment, updated_state = engine.evaluate(
            observation=observation,
            state=previous_state,
        )

        now = datetime.now(timezone.utc)

        # 6. Record evidence in Chronicle before committing any state change.
        # If evidence cannot be written, the evaluation must fail rather than
        # silently advance rollout state without an audit record.
        try:
            # 6a. Primary Guard Assessment event (written first)
            ass_payload = _sanitize_payload_for_chronicle(assessment.model_dump(mode="json"))
            chronicle_repo.append_event(
                event_type=EventType.GUARD_ASSESSMENT_CREATED,
                environment=rollout_config.environment,
                feature_name=rollout_config.feature_name,
                source_component="guard",
                evidence_kind=EvidenceKind.PRODUCTION,
                payload=ass_payload,
                experiment_id=rollout_config.experiment_id,
                rollout_id=rollout_id,
                event_timestamp=now,
            )

            # 6b. Metric Observation event
            obs_payload = _sanitize_payload_for_chronicle(observation.model_dump(mode="json"))
            chronicle_repo.append_event(
                event_type=EventType.METRIC_OBSERVATION_RECORDED,
                environment=rollout_config.environment,
                feature_name=rollout_config.feature_name,
                source_component="guard",
                evidence_kind=EvidenceKind.PRODUCTION,
                payload=obs_payload,
                experiment_id=rollout_config.experiment_id,
                rollout_id=rollout_id,
                event_timestamp=now,
            )

            # 6c. Status Changed event (if status transitioned)
            if previous_state.current_status != updated_state.current_status:
                chronicle_repo.append_event(
                    event_type=EventType.GUARD_RISK_STATUS_CHANGED,
                    environment=rollout_config.environment,
                    feature_name=rollout_config.feature_name,
                    source_component="guard",
                    evidence_kind=EvidenceKind.PRODUCTION,
                    payload={
                        "previous_status": previous_state.current_status.value,
                        "new_status": updated_state.current_status.value,
                        "consecutive_breaches": updated_state.consecutive_breaches,
                    },
                    experiment_id=rollout_config.experiment_id,
                    rollout_id=rollout_id,
                    event_timestamp=now,
                )

            # 6d. Recommendation Generated event
            chronicle_repo.append_event(
                event_type=EventType.GUARD_RECOMMENDATION_GENERATED,
                environment=rollout_config.environment,
                feature_name=rollout_config.feature_name,
                source_component="guard",
                evidence_kind=EvidenceKind.PRODUCTION,
                payload={
                    "recommendation": updated_state.last_recommendation.value,
                    "overall_status": updated_state.current_status.value,
                    "consecutive_breaches": updated_state.consecutive_breaches,
                },
                experiment_id=rollout_config.experiment_id,
                rollout_id=rollout_id,
                event_timestamp=now,
            )
        except Exception as exc:
            db.rollback()
            logger.error(
                "Guard evaluation could not be written to Chronicle for rollout '%s'.",
                rollout_id,
                exc_info=True,
            )
            raise ChronicleWriteError(
                "Guard evidence could not be written to the Chronicle journal."
            ) from exc

        # 7. Persist Updated GuardStateRecord
        if state_rec is None:
            state_rec = GuardStateRecord(
                rollout_id=rollout_id,
                feature_name=rollout_config.feature_name,
                experiment_id=rollout_config.experiment_id,
                current_status=updated_state.current_status.value,
                consecutive_breaches=updated_state.consecutive_breaches,
                consecutive_recoveries=updated_state.consecutive_recoveries,
                last_window_key=window_key,
                last_evaluated_at=updated_state.last_evaluated_at or now,
                last_recommendation=updated_state.last_recommendation.value,
                last_recommendation_time=updated_state.last_recommendation_time or now,
                state_payload=updated_state.to_dict(),
                updated_at=now,
            )
            db.add(state_rec)
        else:
            state_rec.current_status = updated_state.current_status.value
            state_rec.consecutive_breaches = updated_state.consecutive_breaches
            state_rec.consecutive_recoveries = updated_state.consecutive_recoveries
            state_rec.last_window_key = window_key
            state_rec.last_evaluated_at = updated_state.last_evaluated_at or now
            state_rec.last_recommendation = updated_state.last_recommendation.value
            state_rec.last_recommendation_time = updated_state.last_recommendation_time or now
            state_rec.state_payload = updated_state.to_dict()
            state_rec.updated_at = now

        # 8. Update RolloutRecord
        rollout_rec.last_guard_status = assessment.overall_status.value
        rollout_rec.last_guard_recommendation = assessment.recommendation.value
        rollout_rec.last_guard_assessment = assessment.model_dump(mode="json")
        rollout_rec.updated_at = now

        db.commit()
        db.refresh(state_rec)
        db.refresh(rollout_rec)

        # 9. Persistent Investigation Record for meaningful findings (deduplicated by finding key).
        # The primary Guard assessment is already durably recorded above, so a
        # finding-processing failure cannot erase the core audit evidence.
        try:
            from app.investigations.service import InvestigationService
            InvestigationService.process_guard_assessment_findings(
                db=db,
                chronicle_repo=chronicle_repo,
                rollout=rollout_rec,
                assessment=assessment,
                observation=observation,
            )
        except Exception as exc:
            logger.error("Failed to process investigation findings for rollout '%s': %s", rollout_id, exc, exc_info=True)

        return assessment, updated_state

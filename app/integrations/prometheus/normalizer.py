"""Observation normalisation layer transforming Prometheus telemetry into NormalizedObservation."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Optional, Tuple

from app.integrations.prometheus.client import PrometheusClient
from app.integrations.prometheus.query import PrometheusMetricMapping
from rampart.gate.models import RolloutConfig
from rampart.guard.models import NormalizedObservation

logger = logging.getLogger(__name__)


def _extract_single_value(
    query_result: Any,
) -> Tuple[Optional[float], Optional[datetime]]:
    """Extract scalar value and timestamp from a PrometheusQueryResult."""
    if not query_result or query_result.is_empty or not query_result.series:
        return None, None

    # Pick the first matching series value
    first_series = query_result.series[0]
    return first_series.value, first_series.timestamp


class PrometheusNormalizer:
    """Extracts, normalizes, and packages Prometheus telemetry into a domain NormalizedObservation."""

    def __init__(
        self,
        client: PrometheusClient,
        metric_mapping: Optional[PrometheusMetricMapping] = None,
    ) -> None:
        self.client = client
        self.mapping = metric_mapping or PrometheusMetricMapping()

    def collect_observation(
        self,
        rollout: RolloutConfig,
        window_start: datetime,
        window_end: datetime,
        *,
        treatment_variant: Optional[str] = None,
        evaluated_at: Optional[datetime] = None,
        latency_units: str = "seconds",
    ) -> NormalizedObservation:
        """Query Prometheus for the specified window and construct a validated NormalizedObservation.

        Enforces strict evidence rules:
        - Empty query result vector is NOT treated as zero latency or implicit health.
        - Zero traffic produces sample_count=0 (triggering INSUFFICIENT_EVIDENCE in Guard).
        - Error counts/rates are only derived when traffic samples are positive.
        - Preserves exact timestamps and data freshness.

        Parameters
        ----------
        rollout:
            The RolloutConfig identifying the feature, variants, and environment.
        window_start:
            Inclusive start of the observation window (UTC).
        window_end:
            Inclusive end of the observation window (UTC).
        treatment_variant:
            Optional specific treatment variant name; defaults to the first treatment variant.
        evaluated_at:
            Optional evaluation timestamp; defaults to now (UTC).
        latency_units:
            Unit of the Prometheus latency metric ("seconds" or "milliseconds").
            RAMPART Guard expects milliseconds.

        Returns
        -------
        NormalizedObservation
        """
        now_utc = evaluated_at or datetime.now(timezone.utc)
        if now_utc.tzinfo is None:
            now_utc = now_utc.replace(tzinfo=timezone.utc)

        w_start = window_start if window_start.tzinfo else window_start.replace(tzinfo=timezone.utc)
        w_end = window_end if window_end.tzinfo else window_end.replace(tzinfo=timezone.utc)

        duration_seconds = max(1, int((w_end - w_start).total_seconds()))
        window_str = f"{duration_seconds}s"

        control_variant = rollout.control_variant
        target_treatment = treatment_variant or (
            rollout.treatment_variants[0] if rollout.treatment_variants else "treatment"
        )

        timestamps_collected: list[datetime] = []

        # 1. Traffic Queries (control & treatment)
        ctrl_traffic_q = self.mapping.build_traffic_query(
            rollout.feature_name, control_variant, window=window_str
        )
        trt_traffic_q = self.mapping.build_traffic_query(
            rollout.feature_name, target_treatment, window=window_str
        )

        ctrl_traffic_res = self.client.query(ctrl_traffic_q, time_point=w_end)
        trt_traffic_res = self.client.query(trt_traffic_q, time_point=w_end)

        ctrl_traffic_val, ctrl_traffic_ts = _extract_single_value(ctrl_traffic_res)
        trt_traffic_val, trt_traffic_ts = _extract_single_value(trt_traffic_res)

        if ctrl_traffic_ts:
            timestamps_collected.append(ctrl_traffic_ts)
        if trt_traffic_ts:
            timestamps_collected.append(trt_traffic_ts)

        control_sample_count = int(round(ctrl_traffic_val)) if ctrl_traffic_val is not None and ctrl_traffic_val > 0 else 0
        treatment_sample_count = int(round(trt_traffic_val)) if trt_traffic_val is not None and trt_traffic_val > 0 else 0

        # 2. Error Queries
        control_error_count: Optional[int] = None
        control_error_rate: Optional[float] = None
        treatment_error_count: Optional[int] = None
        treatment_error_rate: Optional[float] = None

        if control_sample_count > 0:
            ctrl_err_q = self.mapping.build_error_query(
                rollout.feature_name, control_variant, window=window_str
            )
            ctrl_err_res = self.client.query(ctrl_err_q, time_point=w_end)
            ctrl_err_val, ctrl_err_ts = _extract_single_value(ctrl_err_res)
            if ctrl_err_ts:
                timestamps_collected.append(ctrl_err_ts)

            # If traffic exists but error query vector is empty, errors = 0
            raw_ctrl_errors = int(round(ctrl_err_val)) if ctrl_err_val is not None and ctrl_err_val > 0 else 0
            control_error_count = min(raw_ctrl_errors, control_sample_count)
            control_error_rate = float(control_error_count) / float(control_sample_count)

        if treatment_sample_count > 0:
            trt_err_q = self.mapping.build_error_query(
                rollout.feature_name, target_treatment, window=window_str
            )
            trt_err_res = self.client.query(trt_err_q, time_point=w_end)
            trt_err_val, trt_err_ts = _extract_single_value(trt_err_res)
            if trt_err_ts:
                timestamps_collected.append(trt_err_ts)

            raw_trt_errors = int(round(trt_err_val)) if trt_err_val is not None and trt_err_val > 0 else 0
            treatment_error_count = min(raw_trt_errors, treatment_sample_count)
            treatment_error_rate = float(treatment_error_count) / float(treatment_sample_count)

        # 3. Latency Queries (p95)
        control_p95_latency_ms: Optional[float] = None
        treatment_p95_latency_ms: Optional[float] = None

        if control_sample_count > 0:
            ctrl_lat_q = self.mapping.build_latency_p95_query(
                rollout.feature_name, control_variant, window=window_str
            )
            ctrl_lat_res = self.client.query(ctrl_lat_q, time_point=w_end)
            ctrl_lat_val, ctrl_lat_ts = _extract_single_value(ctrl_lat_res)
            if ctrl_lat_ts:
                timestamps_collected.append(ctrl_lat_ts)
            if ctrl_lat_val is not None and not ctrl_lat_val != ctrl_lat_val and ctrl_lat_val >= 0:
                control_p95_latency_ms = (
                    ctrl_lat_val * 1000.0 if latency_units == "seconds" else ctrl_lat_val
                )

        if treatment_sample_count > 0:
            trt_lat_q = self.mapping.build_latency_p95_query(
                rollout.feature_name, target_treatment, window=window_str
            )
            trt_lat_res = self.client.query(trt_lat_q, time_point=w_end)
            trt_lat_val, trt_lat_ts = _extract_single_value(trt_lat_res)
            if trt_lat_ts:
                timestamps_collected.append(trt_lat_ts)
            if trt_lat_val is not None and not trt_lat_val != trt_lat_val and trt_lat_val >= 0:
                treatment_p95_latency_ms = (
                    trt_lat_val * 1000.0 if latency_units == "seconds" else trt_lat_val
                )

        # 4. Data freshness calculation
        data_freshness_seconds: Optional[float] = None
        if timestamps_collected:
            newest_ts = max(timestamps_collected)
            data_freshness_seconds = max(0.0, (now_utc - newest_ts).total_seconds())

        return NormalizedObservation(
            feature_name=rollout.feature_name,
            experiment_id=rollout.experiment_id,
            control_variant=control_variant,
            treatment_variant=target_treatment,
            window_start=w_start,
            window_end=w_end,
            evaluated_at=now_utc,
            control_sample_count=control_sample_count,
            treatment_sample_count=treatment_sample_count,
            control_error_count=control_error_count,
            treatment_error_count=treatment_error_count,
            control_error_rate=control_error_rate,
            treatment_error_rate=treatment_error_rate,
            control_p95_latency_ms=control_p95_latency_ms,
            treatment_p95_latency_ms=treatment_p95_latency_ms,
            data_freshness_seconds=data_freshness_seconds,
            source="prometheus",
        )


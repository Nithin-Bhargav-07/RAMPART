"""API routes for operational rollout lifecycle, Gate pre-rollout validation, and Guard risk assessment."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import Select, select
from sqlalchemy.orm import Session, sessionmaker

from app.auth.dependencies import (
    get_current_session,
    require_developer,
    require_operator,
    verify_csrf,
)
from app.auth.models import AdminSession, AdminUser
from app.config import Settings, get_settings
from app.database import get_db
from app.integrations.flagsmith.db_models import FlagsmithIntegration, FlagsmithSnapshotRecord
from app.integrations.flagsmith.gate import GatePreparationError, GatePreparationService, UntrustedSnapshotError
from app.integrations.flagsmith.models import FlagsmithConfigurationSnapshot
from app.investigations.schemas import CreateInvestigationRequest, InvestigationResponse
from app.investigations.service import InvestigationService
from app.rollouts.db_models import GuardStateRecord, RolloutRecord
from app.rollouts.lifecycle import (
    RolloutLifecycleService,
    RolloutLifecycleTransitionRequest,
    RolloutLifecycleTransitionResponse,
)
from app.rollouts.schemas import (
    ChronicleTimelineEventResponse,
    CreateRolloutRequest,
    GateEvaluateRequest,
    GuardEvaluateRequest,
    RolloutResponse,
)
from app.services.gate_orchestrator import GateOrchestrator
from app.services.guard_orchestrator import DuplicateWindowError, GuardOrchestrator
from rampart.chronicle.models import EventType, EvidenceKind
from rampart.chronicle.repository import ChronicleRepository
from rampart.guard.policy import GuardPolicy

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Rollouts & Safety Workflows"])


def _get_chronicle_repo(db: Session) -> ChronicleRepository:
    bind = db.get_bind()
    factory = sessionmaker(bind=bind, autoflush=False, expire_on_commit=False)
    return ChronicleRepository(session_factory=factory)


def _serialize_rollout(r: RolloutRecord, db: Session) -> RolloutResponse:
    project_name = None
    if r.snapshot_id:
        snap = db.execute(
            select(FlagsmithSnapshotRecord.project_name).where(
                FlagsmithSnapshotRecord.snapshot_id == r.snapshot_id
            )
        ).scalar_one_or_none()
        project_name = snap

    assessment = r.last_guard_assessment or {}
    evidence_quality = assessment.get("evidence_quality")
    last_evaluated_at = assessment.get("window_end")

    guard_state = db.execute(
        select(GuardStateRecord).where(GuardStateRecord.rollout_id == r.rollout_id)
    ).scalar_one_or_none()
    consecutive_breaches = guard_state.consecutive_breaches if guard_state else 0
    if not last_evaluated_at and guard_state:
        last_evaluated_at = guard_state.last_evaluated_at

    resp = RolloutResponse.model_validate(r)
    resp.project_name = project_name
    resp.evidence_quality = evidence_quality
    resp.last_evaluated_at = last_evaluated_at
    resp.consecutive_breaches = consecutive_breaches
    return resp


@router.get(
    "/",
    response_model=List[RolloutResponse],
    summary="List all operational rollouts",
)
def list_rollouts(
    feature_name: Optional[str] = Query(None),
    environment: Optional[str] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    db: Session = Depends(get_db),
    session: AdminSession = Depends(get_current_session),
) -> List[RolloutResponse]:
    stmt: Select[Any] = select(RolloutRecord)
    if feature_name:
        stmt = stmt.where(RolloutRecord.feature_name == feature_name)
    if environment:
        stmt = stmt.where(RolloutRecord.environment == environment)
    if status_filter:
        stmt = stmt.where(RolloutRecord.status == status_filter)

    stmt = stmt.order_by(RolloutRecord.created_at.desc())
    records = db.execute(stmt).scalars().all()
    return [_serialize_rollout(r, db) for r in records]


@router.post(
    "/",
    response_model=RolloutResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create an operational rollout from a trusted Flagsmith snapshot",
    dependencies=[Depends(verify_csrf)],
)
def create_rollout(
    req: CreateRolloutRequest,
    db: Session = Depends(get_db),
    _operator: AdminUser = Depends(require_operator),
) -> RolloutResponse:
    # 1. Fetch snapshot from database
    snap_record = db.execute(
        select(FlagsmithSnapshotRecord).where(
            FlagsmithSnapshotRecord.snapshot_id == req.snapshot_id
        )
    ).scalar_one_or_none()

    if not snap_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Configuration snapshot '{req.snapshot_id}' not found.",
        )

    if not snap_record.is_trusted:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Snapshot '{req.snapshot_id}' is not trusted for rollout creation.",
        )

    # 2. Reconstitute snapshot model
    try:
        snapshot = FlagsmithConfigurationSnapshot.model_validate(
            snap_record.normalized_snapshot
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to parse stored snapshot: {exc}",
        )

    # 3. Prepare rollout configuration via GatePreparationService
    guard_policy = GuardPolicy.from_dict(req.guard_policy) if req.guard_policy else None

    try:
        prepared = GatePreparationService.prepare_rollout_config(
            snapshot=snapshot,
            feature_name=req.feature_name,
            snapshot_id=req.snapshot_id,
            guard_policy=guard_policy,
            required_metrics=req.required_metrics,
            minimum_traffic_per_window=req.minimum_traffic_per_window or 100,
            canary_percentage=req.canary_percentage,
        )
    except UntrustedSnapshotError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except GatePreparationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    rc = prepared.rollout_config
    now = datetime.now(timezone.utc)
    rollout_id = f"rollout-{uuid4()}"

    # 4. Persist RolloutRecord
    record = RolloutRecord(
        rollout_id=rollout_id,
        feature_name=rc.feature_name,
        environment=rc.environment,
        experiment_id=rc.experiment_id,
        snapshot_id=req.snapshot_id,
        status="DRAFT",
        is_experiment=prepared.is_experiment,
        rollout_type=prepared.rollout_type,
        control_variant=rc.control_variant,
        treatment_variants=rc.treatment_variants,
        variant_allocations=[va.model_dump(mode="json") for va in rc.variant_allocations],
        guard_policy=rc.guard_policy.to_dict(),
        required_metrics=rc.required_metrics,
        minimum_traffic_per_window=rc.minimum_traffic_per_window,
        config_version=rc.config_version,
        config_fingerprint=rc.config_fingerprint,
        created_at=now,
        updated_at=now,
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    # 5. Record ROLLOUT_CREATED in Chronicle
    chronicle_repo = _get_chronicle_repo(db)
    try:
        chronicle_repo.append_event(
            event_type=EventType.ROLLOUT_CREATED,
            environment=rc.environment,
            feature_name=rc.feature_name,
            source_component="rollouts_api",
            evidence_kind=EvidenceKind.PRODUCTION,
            payload={
                "rollout_id": rollout_id,
                "snapshot_id": req.snapshot_id,
                "is_experiment": prepared.is_experiment,
                "rollout_type": prepared.rollout_type,
                "control_variant": rc.control_variant,
                "treatment_variants": rc.treatment_variants,
                "config_fingerprint": rc.config_fingerprint,
            },
            experiment_id=rc.experiment_id,
            rollout_id=rollout_id,
            event_timestamp=now,
        )
    except Exception as exc:
        logger.error("Failed to append ROLLOUT_CREATED event to Chronicle: %s", exc)

    return _serialize_rollout(record, db)


@router.get(
    "/{rollout_id}",
    response_model=RolloutResponse,
    summary="Retrieve rollout by ID",
)
def get_rollout(
    rollout_id: str,
    db: Session = Depends(get_db),
    session: AdminSession = Depends(get_current_session),
) -> RolloutResponse:
    record = db.execute(
        select(RolloutRecord).where(RolloutRecord.rollout_id == rollout_id)
    ).scalar_one_or_none()

    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Rollout '{rollout_id}' not found.",
        )
    return _serialize_rollout(record, db)


@router.post(
    "/{rollout_id}/gate/evaluate",
    response_model=Dict[str, Any],
    summary="Run Gate pre-rollout validation on a rollout",
    dependencies=[Depends(verify_csrf)],
)
def evaluate_gate(
    rollout_id: str,
    req: GateEvaluateRequest = GateEvaluateRequest(),
    db: Session = Depends(get_db),
    _operator: AdminUser = Depends(require_operator),
    settings: Settings = Depends(get_settings),
) -> Dict[str, Any]:
    chronicle_repo = _get_chronicle_repo(db)
    try:
        assessment = GateOrchestrator.evaluate_rollout(
            rollout_id=rollout_id,
            db=db,
            settings=settings,
            chronicle_repo=chronicle_repo,
            strict_readiness=req.strict_readiness,
        )
        return assessment.model_dump(mode="json")
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except Exception as exc:
        logger.error("Gate validation error for rollout '%s': %s", rollout_id, exc, exc_info=True)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc))


@router.get(
    "/{rollout_id}/gate/latest",
    response_model=Dict[str, Any],
    summary="Retrieve latest Gate assessment for a rollout",
)
def get_latest_gate_assessment(
    rollout_id: str,
    db: Session = Depends(get_db),
    session: AdminSession = Depends(get_current_session),
) -> Dict[str, Any]:
    record = db.execute(
        select(RolloutRecord).where(RolloutRecord.rollout_id == rollout_id)
    ).scalar_one_or_none()

    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Rollout '{rollout_id}' not found.",
        )

    if not record.last_gate_assessment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No Gate assessment has been evaluated for rollout '{rollout_id}' yet.",
        )

    return record.last_gate_assessment


@router.post(
    "/{rollout_id}/guard/evaluate",
    response_model=Dict[str, Any],
    summary="Execute operational Guard risk assessment over a telemetry window",
    dependencies=[Depends(verify_csrf)],
)
def evaluate_guard(
    rollout_id: str,
    req: GuardEvaluateRequest = GuardEvaluateRequest(),
    db: Session = Depends(get_db),
    _operator: AdminUser = Depends(require_operator),
    settings: Settings = Depends(get_settings),
) -> Dict[str, Any]:
    chronicle_repo = _get_chronicle_repo(db)

    now = datetime.now(timezone.utc)
    w_end = req.window_end or now
    w_start = req.window_start or (w_end - timedelta(minutes=req.window_minutes))

    try:
        assessment, state = GuardOrchestrator.evaluate_rollout(
            rollout_id=rollout_id,
            window_start=w_start,
            window_end=w_end,
            db=db,
            settings=settings,
            chronicle_repo=chronicle_repo,
        )
        return {
            "assessment": assessment.model_dump(mode="json"),
            "state": state.to_dict(),
        }
    except DuplicateWindowError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except Exception as exc:
        logger.error("Guard evaluation error for rollout '%s': %s", rollout_id, exc, exc_info=True)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc))


@router.get(
    "/{rollout_id}/guard/latest",
    response_model=Dict[str, Any],
    summary="Retrieve latest Guard risk assessment for a rollout",
)
def get_latest_guard_assessment(
    rollout_id: str,
    db: Session = Depends(get_db),
    session: AdminSession = Depends(get_current_session),
) -> Dict[str, Any]:
    record = db.execute(
        select(RolloutRecord).where(RolloutRecord.rollout_id == rollout_id)
    ).scalar_one_or_none()

    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Rollout '{rollout_id}' not found.",
        )

    if not record.last_guard_assessment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No Guard assessment has been evaluated for rollout '{rollout_id}' yet.",
        )

    return record.last_guard_assessment


@router.get(
    "/{rollout_id}/timeline",
    response_model=List[ChronicleTimelineEventResponse],
    summary="Retrieve Chronicle audit timeline events for this rollout",
)
@router.get(
    "/{rollout_id}/chronicle",
    response_model=List[ChronicleTimelineEventResponse],
    include_in_schema=False,
)
def get_rollout_timeline(
    rollout_id: str,
    limit: int = Query(50, ge=1, le=500),
    db: Session = Depends(get_db),
    session: AdminSession = Depends(get_current_session),
) -> List[ChronicleTimelineEventResponse]:
    record = db.execute(
        select(RolloutRecord).where(RolloutRecord.rollout_id == rollout_id)
    ).scalar_one_or_none()

    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Rollout '{rollout_id}' not found.",
        )

    chronicle_repo = _get_chronicle_repo(db)
    events = chronicle_repo.list_events(rollout_id=rollout_id, limit=limit, ascending=True)

    return [
        ChronicleTimelineEventResponse(
            event_id=ev.event_id,
            event_type=ev.event_type.value,
            event_timestamp=ev.event_timestamp,
            source_component=ev.source_component,
            evidence_kind=ev.evidence_kind.value,
            payload=ev.payload,
            event_hash=ev.event_hash,
        )
        for ev in events
    ]


# ── Rollout Lifecycle & Investigation Endpoints ──────────────────────────────

@router.post(
    "/{rollout_id}/lifecycle",
    response_model=RolloutLifecycleTransitionResponse,
    summary="Execute an explicit rollout lifecycle transition",
    dependencies=[Depends(verify_csrf)],
)
def transition_rollout_lifecycle(
    rollout_id: str,
    req: RolloutLifecycleTransitionRequest,
    db: Session = Depends(get_db),
    actor: AdminUser = Depends(require_operator),
) -> RolloutLifecycleTransitionResponse:
    chronicle_repo = _get_chronicle_repo(db)
    rec = RolloutLifecycleService.transition_rollout(
        rollout_id=rollout_id,
        to_state=req.effective_target_state,
        actor=actor,
        db=db,
        chronicle_repo=chronicle_repo,
        reason=req.reason,
    )
    return RolloutLifecycleTransitionResponse.model_validate(rec)


@router.get(
    "/{rollout_id}/lifecycle",
    response_model=List[RolloutLifecycleTransitionResponse],
    summary="Retrieve chronological lifecycle transition history for a rollout",
)
def get_rollout_lifecycle_history(
    rollout_id: str,
    db: Session = Depends(get_db),
    _user: AdminUser = Depends(require_developer),
) -> List[RolloutLifecycleTransitionResponse]:
    history = RolloutLifecycleService.list_lifecycle_history(rollout_id=rollout_id, db=db)
    return [RolloutLifecycleTransitionResponse.model_validate(h) for h in history]


@router.get(
    "/{rollout_id}/investigations",
    response_model=List[InvestigationResponse],
    summary="List all persistent investigations for a rollout",
)
def list_rollout_investigations(
    rollout_id: str,
    status_filter: Optional[str] = Query(None, alias="status"),
    db: Session = Depends(get_db),
    _user: AdminUser = Depends(require_developer),
) -> List[InvestigationResponse]:
    from app.api.v1.investigations import _serialize_investigation

    investigations = InvestigationService.list_investigations_for_rollout(
        rollout_id=rollout_id, db=db, status_filter=status_filter
    )
    return [_serialize_investigation(inv, db) for inv in investigations]


@router.post(
    "/{rollout_id}/investigations",
    response_model=InvestigationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Manually create an investigation for a rollout",
    dependencies=[Depends(verify_csrf)],
)
def create_rollout_investigation(
    rollout_id: str,
    req: CreateInvestigationRequest,
    db: Session = Depends(get_db),
    actor: AdminUser = Depends(require_operator),
) -> InvestigationResponse:
    from app.api.v1.investigations import _serialize_investigation

    chronicle_repo = _get_chronicle_repo(db)
    rec = InvestigationService.create_manual_investigation(
        rollout_id=rollout_id,
        payload=req,
        actor=actor,
        db=db,
        chronicle_repo=chronicle_repo,
    )
    return _serialize_investigation(rec, db)


@router.get(
    "/{rollout_id}/flagsmith",
    response_model=Dict[str, Any],
    summary="Retrieve Flagsmith snapshot configuration context for a rollout",
)
def get_rollout_flagsmith_context(
    rollout_id: str,
    db: Session = Depends(get_db),
    _user: AdminUser = Depends(require_developer),
) -> Dict[str, Any]:
    """Return stored Flagsmith configuration context, feature states, and allocations for a rollout."""
    record = db.execute(
        select(RolloutRecord).where(RolloutRecord.rollout_id == rollout_id)
    ).scalar_one_or_none()

    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Rollout '{rollout_id}' not found.",
        )

    # Base response
    result: Dict[str, Any] = {
        "rollout_id": rollout_id,
        "feature_name": record.feature_name,
        "environment": record.environment,
        "project_name": None,
        "project_id": None,
        "environment_id": None,
        "snapshot_id": record.snapshot_id,
        "has_snapshot": False,
        "is_trusted": False,
        "completeness": None,
        "fingerprint": record.config_fingerprint,
        "retrieved_at": None,
        "issues": [],
        "flagsmith_url": None,
        "feature": None,
        "feature_state": None,
        "segments": [],
        "multivariate_options": [],
        "configured_allocations": record.variant_allocations or [],
        "observed_distribution": None,
        "boundary_notice": (
            "RAMPART operates strictly read-only against the Flagsmith Management API. "
            "Evaluations, safety gates, and internal lifecycle states do not mutate remote feature states."
        ),
    }

    # Fetch Guard assessment to extract observed distribution if available
    if record.last_guard_assessment:
        ass = record.last_guard_assessment
        if "sample_counts" in ass and isinstance(ass["sample_counts"], dict):
            result["observed_distribution"] = ass["sample_counts"]
        elif ass.get("sample_count_control") is not None or ass.get("sample_count_treatment") is not None:
            result["observed_distribution"] = {
                record.control_variant: ass.get("sample_count_control", 0),
                (record.treatment_variants[0] if record.treatment_variants else "treatment"): ass.get(
                    "sample_count_treatment", 0
                ),
            }

    if not record.snapshot_id:
        return result

    snap_rec = db.execute(
        select(FlagsmithSnapshotRecord).where(
            FlagsmithSnapshotRecord.snapshot_id == record.snapshot_id
        )
    ).scalar_one_or_none()

    if not snap_rec:
        return result

    result["has_snapshot"] = True
    result["project_id"] = snap_rec.project_id
    result["project_name"] = snap_rec.project_name
    result["environment_id"] = snap_rec.environment_id
    result["environment_name"] = snap_rec.environment_name
    result["fingerprint"] = snap_rec.fingerprint
    result["completeness"] = snap_rec.completeness
    result["is_trusted"] = snap_rec.is_trusted
    result["issues"] = snap_rec.issues or []
    result["retrieved_at"] = (
        snap_rec.retrieved_at.isoformat() if snap_rec.retrieved_at else None
    )

    # Resolve integration for base Flagsmith URL
    fs_integ = db.execute(select(FlagsmithIntegration)).scalar_one_or_none()
    base_web_url = "https://app.flagsmith.com"
    if fs_integ and fs_integ.api_url:
        api_u = fs_integ.api_url.rstrip("/")
        if "edge.flagsmith.com" in api_u or "api.flagsmith.com" in api_u:
            base_web_url = "https://app.flagsmith.com"
        else:
            base_web_url = api_u.replace("/api/v1", "").replace("/api", "")

    # Parse normalized snapshot
    snap_data = snap_rec.normalized_snapshot or {}
    features = snap_data.get("features", [])
    feature_states = snap_data.get("feature_states", [])
    segments = snap_data.get("segments", [])
    feature_segments = snap_data.get("feature_segments", [])

    matched_feature = next((f for f in features if f.get("name") == record.feature_name), None)
    if matched_feature:
        result["feature"] = {
            "id": matched_feature.get("id"),
            "name": matched_feature.get("name"),
            "type": matched_feature.get("type", "FLAG"),
            "default_enabled": matched_feature.get("default_enabled", False),
            "initial_value": matched_feature.get("initial_value"),
            "description": matched_feature.get("description"),
            "multivariate_options": matched_feature.get("multivariate_options", []),
        }
        result["multivariate_options"] = matched_feature.get("multivariate_options", [])

        feat_id = matched_feature.get("id")
        matched_state = next(
            (fs for fs in feature_states if fs.get("feature_id") == feat_id or fs.get("feature") == feat_id),
            None,
        )
        if matched_state:
            result["feature_state"] = {
                "id": matched_state.get("id"),
                "enabled": matched_state.get("enabled", False),
                "value": matched_state.get("value"),
                "version": matched_state.get("version"),
                "version_uuid": matched_state.get("version_uuid"),
                "live_from": matched_state.get("live_from"),
                "multivariate_allocations": matched_state.get("multivariate_allocations", []),
            }

        # Matched segments
        matched_fs = [fs for fs in feature_segments if fs.get("feature") == feat_id]
        seg_ids = {fs.get("segment") for fs in matched_fs if fs.get("segment")}
        matched_segs = [s for s in segments if s.get("id") in seg_ids]
        result["segments"] = matched_segs

        if feat_id and snap_rec.project_id and snap_rec.environment_id:
            result["flagsmith_url"] = (
                f"{base_web_url}/project/{snap_rec.project_id}/environment/{snap_rec.environment_id}/features?feature={feat_id}"
            )

    return result


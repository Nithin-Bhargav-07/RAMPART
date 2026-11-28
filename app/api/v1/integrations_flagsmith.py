"""API routes for Flagsmith Management API integration (/api/v1/integrations/flagsmith).

Implements:
- GET /: retrieve safe integration status
- POST /connect: save connection details and credentials after verification
- POST /test: test the configured connection
- GET /projects: list accessible projects
- GET /projects/{project_id}/environments: list environments for a project
- PUT /selection: save selected project and environment
- POST /snapshot: retrieve and persist a fresh configuration snapshot
- GET /snapshot/latest: retrieve summary of the latest stored snapshot
- DELETE /: disconnect integration while retaining historical evidence
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
import threading
from typing import List, Optional
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_session, require_admin, require_developer, verify_csrf
from app.auth.models import AdminSession, AdminUser
from app.config import Settings, get_settings
from app.database import get_db
from app.demo.guards import require_non_demo_mode
from app.integrations.flagsmith.adapter import FlagsmithAdapter
from app.integrations.flagsmith.chronicle import (
    record_connection_event,
    record_disconnect_event,
    record_selection_event,
    record_snapshot_retrieval_event,
)
from app.integrations.flagsmith.config import FlagsmithIntegrationConfig
from app.integrations.flagsmith.crypto import (
    decrypt_credential,
    encrypt_credential,
    mask_credential,
)
from app.integrations.flagsmith.db_models import (
    FlagsmithIntegration,
    FlagsmithSnapshotRecord,
)
from app.integrations.flagsmith.exceptions import (
    FlagsmithAuthenticationError,
    FlagsmithConnectionError,
    FlagsmithIntegrationError,
    FlagsmithNotFoundError,
    FlagsmithPermissionError,
    FlagsmithRateLimitError,
    FlagsmithServerError,
    FlagsmithSSRFError,
    FlagsmithTimeoutError,
)
from app.integrations.flagsmith.models import SnapshotProvenance
from app.integrations.flagsmith.schemas import (
    EnvironmentSummaryResponse,
    FlagsmithConnectionTestResponse,
    FlagsmithConnectRequest,
    FlagsmithDisconnectRequest,
    FlagsmithDisconnectResponse,
    FlagsmithIntegrationStatusResponse,
    FlagsmithSelectionRequest,
    FlagsmithSnapshotSummaryResponse,
    ProjectSummaryResponse,
)

logger = logging.getLogger("rampart.api.flagsmith")

router = APIRouter(tags=["Flagsmith Integration"])

# Test override hook for isolated mock client in automated testing
_custom_adapter_client: Optional[any] = None

# Concurrency lock to prevent concurrent snapshot retrievals from corrupting state
_snapshot_lock = threading.Lock()


def _build_adapter(config: FlagsmithIntegrationConfig) -> FlagsmithAdapter:
    """Build a FlagsmithAdapter, applying test mock client when configured."""
    from app.integrations.flagsmith.client import FlagsmithManagementClient

    client = (
        FlagsmithManagementClient(config, http_client=_custom_adapter_client)
        if _custom_adapter_client
        else None
    )
    return FlagsmithAdapter(config, client=client)


def _get_integration_or_none(db: Session) -> Optional[FlagsmithIntegration]:
    """Retrieve the singleton FlagsmithIntegration row, if configured."""
    stmt = select(FlagsmithIntegration).where(FlagsmithIntegration.singleton_lock == 1)
    return db.execute(stmt).scalar_one_or_none()


def _get_adapter_from_integration(
    integration: FlagsmithIntegration,
    settings: Settings,
) -> FlagsmithAdapter:
    """Build a configured FlagsmithAdapter using decrypted credentials from database."""
    if not integration.encrypted_master_api_key or integration.status == "DISCONNECTED":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Flagsmith integration is not currently connected.",
        )
    try:
        master_key = decrypt_credential(integration.encrypted_master_api_key)
    except Exception as exc:
        logger.error("Failed to decrypt Flagsmith Master API key: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to decrypt integration credentials.",
        ) from exc

    config = FlagsmithIntegrationConfig(
        api_url=integration.api_url,
        master_api_key=master_key,
        allow_private_ips=settings.FLAGSMITH_ALLOW_PRIVATE_IPS,
        allow_insecure_http=settings.FLAGSMITH_ALLOW_INSECURE_HTTP,
    )
    return _build_adapter(config)


def _handle_adapter_errors(exc: Exception) -> HTTPException:
    """Map Flagsmith domain exceptions to safe, typed HTTP exceptions."""
    if isinstance(exc, FlagsmithSSRFError):
        return HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"SSRF validation blocked request: {exc.message}",
        )
    elif isinstance(exc, FlagsmithAuthenticationError):
        return HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Flagsmith Management API authentication failed: invalid or unauthorized Master API key.",
        )
    elif isinstance(exc, FlagsmithPermissionError):
        return HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Flagsmith Management API permission denied.",
        )
    elif isinstance(exc, FlagsmithNotFoundError):
        return HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Flagsmith resource not found: {exc.message}",
        )
    elif isinstance(exc, FlagsmithRateLimitError):
        return HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Flagsmith API rate limit exceeded.",
        )
    elif isinstance(exc, FlagsmithTimeoutError):
        return HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="Flagsmith API request timed out.",
        )
    elif isinstance(exc, (FlagsmithConnectionError, FlagsmithServerError)):
        return HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Flagsmith API gateway error: {getattr(exc, 'message', str(exc))}",
        )
    elif isinstance(exc, FlagsmithIntegrationError):
        return HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=getattr(exc, "message", str(exc)),
        )
    return HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail="An error occurred during Flagsmith integration processing.",
    )


@router.get(
    "/",
    response_model=FlagsmithIntegrationStatusResponse,
    summary="Retrieve safe Flagsmith integration status",
)
def get_integration_status(
    db: Session = Depends(get_db),
    _user: AdminUser = Depends(require_developer),
) -> FlagsmithIntegrationStatusResponse:
    """Return safe integration status view. Raw credentials are never exposed."""
    integration = _get_integration_or_none(db)
    if integration is None or integration.status == "DISCONNECTED" or not integration.encrypted_master_api_key:
        return FlagsmithIntegrationStatusResponse(
            is_configured=False,
            status="UNCONFIGURED",
        )

    # Check latest snapshot for trust status, fingerprint, and freshness
    latest_snap_stmt = (
        select(FlagsmithSnapshotRecord)
        .order_by(FlagsmithSnapshotRecord.created_at.desc())
        .limit(1)
    )
    latest_snap = db.execute(latest_snap_stmt).scalar_one_or_none()

    now = datetime.now(timezone.utc)
    freshness = None
    is_stale = False
    if latest_snap and latest_snap.retrieved_at:
        retrieved = latest_snap.retrieved_at
        if retrieved.tzinfo is None:
            retrieved = retrieved.replace(tzinfo=timezone.utc)
        freshness = max(0.0, (now - retrieved).total_seconds())
        is_stale = freshness > 86400.0  # > 24 hours

    return FlagsmithIntegrationStatusResponse(
        is_configured=bool(integration.encrypted_master_api_key),
        status=integration.status,
        api_url=integration.api_url,
        master_api_key_last_four=integration.master_api_key_last_four,
        selected_project_id=integration.selected_project_id,
        selected_project_name=integration.selected_project_name,
        selected_environment_id=integration.selected_environment_id,
        selected_environment_name=integration.selected_environment_name,
        last_connection_test_at=integration.last_connection_test_at,
        last_connection_test_success=integration.last_connection_test_success,
        last_connection_test_error=integration.last_connection_test_error,
        last_successful_connection_at=integration.last_successful_connection_at,
        last_snapshot_retrieval_at=integration.last_snapshot_retrieval_at,
        has_trusted_snapshot=bool(latest_snap and latest_snap.is_trusted),
        has_live_snapshot=bool(
            latest_snap
            and getattr(latest_snap, "provenance", None) == SnapshotProvenance.FLAGSMITH_LIVE.value
            and latest_snap.is_trusted
        ),
        latest_snapshot_provenance=getattr(latest_snap, "provenance", None) if latest_snap else None,
        latest_snapshot_fingerprint=latest_snap.fingerprint if latest_snap else None,
        latest_snapshot_completeness=latest_snap.completeness if latest_snap else None,
        snapshot_freshness_seconds=freshness,
        is_snapshot_stale=is_stale,
    )


@router.post(
    "/connect",
    response_model=FlagsmithIntegrationStatusResponse,
    summary="Connect and persist Flagsmith credentials",
    dependencies=[Depends(verify_csrf), Depends(require_non_demo_mode)],
)
def connect_flagsmith(
    req: FlagsmithConnectRequest,
    db: Session = Depends(get_db),
    _admin: AdminUser = Depends(require_admin),
    settings: Settings = Depends(get_settings),
) -> FlagsmithIntegrationStatusResponse:
    """Validate credentials via connection test, encrypt, and persist."""
    # 1. Instantiate adapter and test connection
    try:
        config = FlagsmithIntegrationConfig(
            api_url=req.api_url,
            master_api_key=req.master_api_key,
            allow_private_ips=settings.FLAGSMITH_ALLOW_PRIVATE_IPS,
            allow_insecure_http=settings.FLAGSMITH_ALLOW_INSECURE_HTTP,
        )
        adapter = _build_adapter(config)
        test_result = adapter.test_connection()
    except Exception as exc:
        record_connection_event(
            action="CONNECT",
            api_url=req.api_url,
            success=False,
            error_message=str(exc),
        )
        raise _handle_adapter_errors(exc)

    now = datetime.now(timezone.utc)
    if not test_result.success:
        record_connection_event(
            action="CONNECT",
            api_url=req.api_url,
            success=False,
            error_message=test_result.message,
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "message": "Connection test failed; integration credentials not saved.",
                "stage": test_result.stage,
                "error_type": test_result.error_type,
                "error_message": test_result.message,
            },
        )

    # 2. Encrypt credential securely
    encrypted_key = encrypt_credential(req.master_api_key)
    last_four = req.master_api_key[-4:] if len(req.master_api_key) >= 4 else "key"

    # 3. Save or update database record
    integration = _get_integration_or_none(db)
    if integration is None:
        integration = FlagsmithIntegration(
            singleton_lock=1,
            api_url=config.api_url,
            encrypted_master_api_key=encrypted_key,
            master_api_key_last_four=last_four,
            status="CONNECTED",
            last_connection_test_at=now,
            last_connection_test_success=True,
            last_connection_test_error=None,
            last_successful_connection_at=now,
            created_at=now,
            updated_at=now,
        )
        db.add(integration)
    else:
        # If API URL or master API key changed, invalidate previous project/environment selection
        if integration.api_url != config.api_url or integration.encrypted_master_api_key != encrypted_key:
            integration.selected_project_id = None
            integration.selected_project_name = None
            integration.selected_environment_id = None
            integration.selected_environment_name = None
            integration.selected_environment_api_key = None

        integration.api_url = config.api_url
        integration.encrypted_master_api_key = encrypted_key
        integration.master_api_key_last_four = last_four
        integration.status = "CONNECTED"
        integration.last_connection_test_at = now
        integration.last_connection_test_success = True
        integration.last_connection_test_error = None
        integration.last_successful_connection_at = now
        integration.updated_at = now

    # 4. Commit the business state and its audit event atomically. If the
    # Chronicle write fails, roll back the integration change so the API never
    # reports a persisted connection without matching audit evidence.
    try:
        record_connection_event(
            action="CONNECT",
            api_url=integration.api_url,
            success=True,
            details=test_result.details,
            session=db,
        )
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(integration)

    return get_integration_status(db=db)


@router.post(
    "/test",
    response_model=FlagsmithConnectionTestResponse,
    summary="Test currently configured Flagsmith connection",
    dependencies=[Depends(verify_csrf), Depends(require_non_demo_mode)],
)
def test_flagsmith_connection(
    db: Session = Depends(get_db),
    _admin: AdminUser = Depends(require_admin),
    settings: Settings = Depends(get_settings),
) -> FlagsmithConnectionTestResponse:
    """Test currently active connection and update connection health timestamps."""
    integration = _get_integration_or_none(db)
    if integration is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Flagsmith integration is not configured. Connect first.",
        )

    adapter = _get_adapter_from_integration(integration, settings)
    now = datetime.now(timezone.utc)

    env_api_key = None
    if integration.selected_environment_api_key:
        try:
            env_api_key = decrypt_credential(integration.selected_environment_api_key)
        except Exception:
            env_api_key = integration.selected_environment_api_key

    try:
        test_result = adapter.test_connection(
            project_id=integration.selected_project_id,
            environment_api_key=env_api_key,
        )
    except Exception as exc:
        integration.last_connection_test_at = now
        integration.last_connection_test_success = False
        integration.last_connection_test_error = str(exc)
        if isinstance(exc, (FlagsmithAuthenticationError, FlagsmithPermissionError)):
            integration.status = "AUTH_FAILED"
        elif isinstance(exc, (FlagsmithTimeoutError, FlagsmithConnectionError, FlagsmithSSRFError)):
            integration.status = "CONNECTION_FAILED"
        else:
            integration.status = "FAILED"

        # Health-state update and failure audit event are one transaction.
        try:
            record_connection_event(
                action="TEST",
                api_url=integration.api_url,
                success=False,
                project_id=integration.selected_project_id,
                project_name=integration.selected_project_name,
                error_message=str(exc),
                session=db,
            )
            db.commit()
        except Exception:
            db.rollback()
            raise
        raise _handle_adapter_errors(exc)

    integration.last_connection_test_at = now
    integration.last_connection_test_success = test_result.success
    integration.last_connection_test_error = test_result.message if not test_result.success else None
    if test_result.success:
        integration.status = "CONNECTED"
        integration.last_successful_connection_at = now
    else:
        if test_result.error_type in ("AUTHENTICATION_FAILED", "PERMISSION_DENIED"):
            integration.status = "AUTH_FAILED"
        elif test_result.error_type in ("TIMEOUT", "CONNECTION_FAILED", "SSRF_POLICY_BLOCKED"):
            integration.status = "CONNECTION_FAILED"
        else:
            integration.status = "FAILED"

    # Health-state update and audit event are one transaction.
    try:
        record_connection_event(
            action="TEST",
            api_url=integration.api_url,
            success=test_result.success,
            project_id=integration.selected_project_id,
            project_name=integration.selected_project_name,
            error_message=test_result.message if not test_result.success else None,
            details=test_result.details,
            session=db,
        )
        db.commit()
    except Exception:
        db.rollback()
        raise

    return FlagsmithConnectionTestResponse(
        success=test_result.success,
        stage=test_result.stage,
        error_type=test_result.error_type,
        error_message=test_result.message if not test_result.success else None,
        tested_at=now,
        details=test_result.details,
    )


@router.get(
    "/projects",
    response_model=List[ProjectSummaryResponse],
    summary="List accessible Flagsmith projects",
)
def list_projects(
    db: Session = Depends(get_db),
    _admin: AdminUser = Depends(require_admin),
    settings: Settings = Depends(get_settings),
) -> List[ProjectSummaryResponse]:
    """Retrieve all projects accessible to the configured Master API key."""
    integration = _get_integration_or_none(db)
    if integration is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Flagsmith integration is not configured. Connect first.",
        )

    adapter = _get_adapter_from_integration(integration, settings)
    try:
        raw_projects = adapter.client.get_projects()
        normalized_projects = [adapter.normalizer.normalize_project(p) for p in raw_projects]
        return [
            ProjectSummaryResponse(
                id=p.id,
                name=p.name,
                organisation=p.organisation,
                hide_disabled_flags=p.hide_disabled_flags,
            )
            for p in normalized_projects
        ]
    except Exception as exc:
        raise _handle_adapter_errors(exc)


@router.get(
    "/projects/{project_id}/environments",
    response_model=List[EnvironmentSummaryResponse],
    summary="List environments belonging to a project",
)
def list_project_environments(
    project_id: int,
    db: Session = Depends(get_db),
    _admin: AdminUser = Depends(require_admin),
    settings: Settings = Depends(get_settings),
) -> List[EnvironmentSummaryResponse]:
    """Retrieve all environments for a specified project. SDK keys are masked."""
    integration = _get_integration_or_none(db)
    if integration is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Flagsmith integration is not configured. Connect first.",
        )

    adapter = _get_adapter_from_integration(integration, settings)
    try:
        raw_envs = adapter.client.get_project_environments(project_id)
        results: List[EnvironmentSummaryResponse] = []
        for e in raw_envs:
            norm_e = adapter.normalizer.normalize_environment(e)
            raw_key = e.get("api_key")
            masked = mask_credential(raw_key) if raw_key else None
            results.append(
                EnvironmentSummaryResponse(
                    id=norm_e.id,
                    name=norm_e.name,
                    project_id=norm_e.project,
                    use_v2_feature_versioning=norm_e.use_v2_feature_versioning,
                    allow_client_traits=norm_e.allow_client_traits,
                    api_key_masked=masked,
                )
            )
        return results
    except Exception as exc:
        raise _handle_adapter_errors(exc)


@router.put(
    "/selection",
    response_model=FlagsmithIntegrationStatusResponse,
    summary="Save selected project and environment",
    dependencies=[Depends(verify_csrf), Depends(require_non_demo_mode)],
)
def save_project_environment_selection(
    req: FlagsmithSelectionRequest,
    db: Session = Depends(get_db),
    _admin: AdminUser = Depends(require_admin),
    settings: Settings = Depends(get_settings),
) -> FlagsmithIntegrationStatusResponse:
    """Validate that environment belongs to project, then persist selection."""
    integration = _get_integration_or_none(db)
    if integration is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Flagsmith integration is not configured. Connect first.",
        )

    adapter = _get_adapter_from_integration(integration, settings)

    # 1. Verify project exists
    try:
        projects = adapter.client.get_projects()
        target_project = next((p for p in projects if p.get("id") == req.project_id), None)
        if not target_project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Project with ID {req.project_id} was not found in Flagsmith organization.",
            )

        # 2. Verify environment belongs to project
        envs = adapter.client.get_project_environments(req.project_id)
        target_env = next((e for e in envs if e.get("id") == req.environment_id), None)
        if not target_env:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Environment with ID {req.environment_id} does not belong to Project {req.project_id}.",
            )
    except HTTPException:
        raise
    except Exception as exc:
        raise _handle_adapter_errors(exc)

    env_api_key = target_env.get("api_key")
    if not env_api_key:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Environment {req.environment_id} does not have a valid API key.",
        )

    # 3. Update database record
    integration.selected_project_id = target_project["id"]
    integration.selected_project_name = target_project["name"]
    integration.selected_environment_id = target_env["id"]
    integration.selected_environment_name = target_env["name"]
    integration.selected_environment_api_key = encrypt_credential(env_api_key)
    integration.updated_at = datetime.now(timezone.utc)

    # 4. Commit the selection change and its audit event atomically.
    try:
        record_selection_event(
            project_id=integration.selected_project_id,
            project_name=integration.selected_project_name,
            environment_id=integration.selected_environment_id,
            environment_name=integration.selected_environment_name,
            api_url=integration.api_url,
            session=db,
        )
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(integration)

    return get_integration_status(db=db)


def _build_snapshot_summary_response(record: FlagsmithSnapshotRecord) -> FlagsmithSnapshotSummaryResponse:
    """Helper to convert a FlagsmithSnapshotRecord into a FlagsmithSnapshotSummaryResponse including feature names."""
    feature_names: List[str] = []
    if record.normalized_snapshot and isinstance(record.normalized_snapshot, dict):
        raw_features = record.normalized_snapshot.get("features") or []
        for f in raw_features:
            if isinstance(f, dict) and "name" in f and isinstance(f["name"], str):
                feature_names.append(f["name"])

    return FlagsmithSnapshotSummaryResponse(
        snapshot_id=record.snapshot_id,
        project_id=record.project_id,
        project_name=record.project_name,
        environment_id=record.environment_id,
        environment_name=record.environment_name,
        fingerprint=record.fingerprint,
        completeness=record.completeness,
        is_trusted=record.is_trusted,
        is_complete=record.is_trusted,
        provenance=getattr(record, "provenance", "SYNTHETIC_FIXTURE"),
        is_live_provenance=(
            getattr(record, "provenance", "")
            == SnapshotProvenance.FLAGSMITH_LIVE.value
        ),
        integration_id=getattr(record, "integration_id", None),
        features_count=record.features_count,
        feature_states_count=record.feature_states_count,
        segments_count=record.segments_count,
        feature_segments_count=record.feature_segments_count,
        issues=record.issues,
        feature_names=sorted(feature_names),
        retrieved_at=record.retrieved_at,
        created_at=record.created_at,
    )


@router.post(
    "/snapshot",
    response_model=FlagsmithSnapshotSummaryResponse,
    summary="Retrieve fresh normalized configuration snapshot",
    dependencies=[Depends(verify_csrf), Depends(require_non_demo_mode)],
)
def retrieve_configuration_snapshot(
    db: Session = Depends(get_db),
    _admin: AdminUser = Depends(require_admin),
    settings: Settings = Depends(get_settings),
) -> FlagsmithSnapshotSummaryResponse:
    """Retrieve, normalize, fingerprint, and persist a Flagsmith snapshot."""
    integration = _get_integration_or_none(db)
    if integration is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Flagsmith integration is not configured. Connect first.",
        )

    if not integration.selected_project_id or not integration.selected_environment_api_key:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Project and environment must be selected before retrieving a configuration snapshot.",
        )

    adapter = _get_adapter_from_integration(integration, settings)

    env_api_key = None
    if integration.selected_environment_api_key:
        try:
            env_api_key = decrypt_credential(integration.selected_environment_api_key)
        except Exception:
            env_api_key = integration.selected_environment_api_key

    # Acquire concurrency lock to prevent overlapping snapshot fetches
    acquired = _snapshot_lock.acquire(blocking=False)
    if not acquired:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A snapshot retrieval operation is already in progress. Please wait for it to complete.",
        )

    try:
        snapshot = adapter.get_configuration_snapshot(
            project_id=integration.selected_project_id,
            environment_api_key=env_api_key,
        )
    except Exception as exc:
        raise _handle_adapter_errors(exc)
    finally:
        _snapshot_lock.release()

    # Persist snapshot record
    now = datetime.now(timezone.utc)
    snapshot_id = f"snap-{uuid4()}"
    record = FlagsmithSnapshotRecord(
        snapshot_id=snapshot_id,
        project_id=snapshot.project_id,
        project_name=snapshot.project_name,
        environment_id=snapshot.environment_id,
        environment_name=snapshot.environment_name,
        fingerprint=snapshot.fingerprint,
        completeness=snapshot.completeness.value,
        is_trusted=snapshot.is_trusted,
        provenance=SnapshotProvenance.FLAGSMITH_LIVE.value,
        integration_id=integration.id,
        features_count=len(snapshot.features),
        feature_states_count=len(snapshot.feature_states),
        segments_count=len(snapshot.segments),
        feature_segments_count=len(snapshot.feature_segments),
        issues=list(snapshot.issues),
        normalized_snapshot=snapshot.model_dump(mode="json"),
        retrieved_at=snapshot.retrieved_at,
        created_at=now,
    )
    db.add(record)

    # Update integration timestamp
    integration.last_snapshot_retrieval_at = snapshot.retrieved_at
    integration.updated_at = now

    # Commit the snapshot record, integration timestamp, and audit event in one
    # transaction. The upstream Flagsmith read is side-effect free; if the
    # audit write fails, the local snapshot is rolled back and no evidence is
    # claimed.
    try:
        record_snapshot_retrieval_event(
            snapshot_id=record.snapshot_id,
            project_id=record.project_id,
            project_name=record.project_name,
            environment_id=record.environment_id,
            environment_name=record.environment_name,
            fingerprint=record.fingerprint,
            completeness=record.completeness,
            is_trusted=record.is_trusted,
            provenance=record.provenance,
            integration_id=record.integration_id,
            features_count=record.features_count,
            feature_states_count=record.feature_states_count,
            segments_count=record.segments_count,
            feature_segments_count=record.feature_segments_count,
            issues_count=len(record.issues),
            source_origin=snapshot.source_origin,
            retrieved_at=record.retrieved_at,
            session=db,
        )
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(record)

    return _build_snapshot_summary_response(record)


@router.get(
    "/snapshot/latest",
    response_model=FlagsmithSnapshotSummaryResponse,
    summary="Retrieve latest stored configuration snapshot summary",
)
def get_latest_snapshot(
    db: Session = Depends(get_db),
    _user: AdminUser = Depends(require_developer),
) -> FlagsmithSnapshotSummaryResponse:
    """Return summary metadata of the most recently persisted configuration snapshot."""
    stmt = (
        select(FlagsmithSnapshotRecord)
        .order_by(FlagsmithSnapshotRecord.created_at.desc())
        .limit(1)
    )
    record = db.execute(stmt).scalar_one_or_none()
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No configuration snapshots have been retrieved yet.",
        )

    return _build_snapshot_summary_response(record)


@router.get(
    "/snapshots",
    response_model=List[FlagsmithSnapshotSummaryResponse],
    summary="List stored configuration snapshots",
)
def list_snapshots(
    environment_id: Optional[int] = Query(None, description="Filter by environment ID"),
    trusted_only: bool = Query(False, description="Filter only trusted snapshots"),
    limit: int = Query(20, ge=1, le=100, description="Max snapshots to return"),
    db: Session = Depends(get_db),
    _user: AdminUser = Depends(require_developer),
) -> List[FlagsmithSnapshotSummaryResponse]:
    """Return stored configuration snapshots ordered by creation date descending."""
    stmt = select(FlagsmithSnapshotRecord)
    if environment_id is not None:
        stmt = stmt.where(FlagsmithSnapshotRecord.environment_id == environment_id)
    if trusted_only:
        stmt = stmt.where(FlagsmithSnapshotRecord.is_trusted.is_(True))
    stmt = stmt.order_by(FlagsmithSnapshotRecord.created_at.desc()).limit(limit)
    records = db.execute(stmt).scalars().all()
    return [_build_snapshot_summary_response(r) for r in records]


@router.delete(
    "/",
    response_model=FlagsmithDisconnectResponse,
    summary="Disconnect Flagsmith integration while retaining historical evidence",
    dependencies=[Depends(verify_csrf), Depends(require_non_demo_mode)],
)
def disconnect_flagsmith(
    req: Optional[FlagsmithDisconnectRequest] = None,
    confirm: bool = False,
    db: Session = Depends(get_db),
    _admin: AdminUser = Depends(require_admin),
) -> FlagsmithDisconnectResponse:
    """Disconnect Flagsmith credentials. Historical Chronicle and snapshot evidence are preserved."""
    is_confirmed = confirm or (req is not None and req.confirm)
    if not is_confirmed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Disconnection requires explicit confirmation (confirm=true).",
        )

    integration = _get_integration_or_none(db)
    if integration is None or integration.status == "DISCONNECTED":
        return FlagsmithDisconnectResponse(
            success=True,
            message="Flagsmith integration is already disconnected.",
            historical_evidence_retained=True,
        )

    api_url = integration.api_url
    project_id = integration.selected_project_id
    env_name = integration.selected_environment_name

    # Clear sensitive credentials and transition status to DISCONNECTED
    integration.encrypted_master_api_key = ""
    integration.master_api_key_last_four = ""
    integration.status = "DISCONNECTED"
    integration.updated_at = datetime.now(timezone.utc)

    # Commit the disconnect and its audit event atomically.
    try:
        record_disconnect_event(
            api_url=api_url,
            project_id=project_id,
            environment_name=env_name,
            session=db,
        )
        db.commit()
    except Exception:
        db.rollback()
        raise

    return FlagsmithDisconnectResponse(
        success=True,
        message=(
            "Flagsmith integration disconnected successfully. "
            "All historical configuration snapshots and Chronicle evidence remain preserved."
        ),
        historical_evidence_retained=True,
    )

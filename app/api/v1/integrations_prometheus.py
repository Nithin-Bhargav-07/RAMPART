"""API routes for Prometheus integration (/api/v1/integrations/prometheus)."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from typing import Dict, List, Optional

import httpx
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_session, require_admin, verify_csrf
from app.auth.models import AdminSession, AdminUser
from app.config import Settings, get_settings
from app.database import get_db
from app.demo.guards import require_non_demo_mode
from app.integrations.flagsmith.crypto import decrypt_credential, encrypt_credential
from app.integrations.prometheus.chronicle import record_prometheus_connection_event
from app.integrations.prometheus.client import PrometheusClient
from app.integrations.prometheus.config import (
    PrometheusAuthType,
    PrometheusIntegrationConfig,
)
from app.integrations.prometheus.db_models import PrometheusIntegration
from app.integrations.prometheus.exceptions import (
    PrometheusAuthenticationError,
    PrometheusConnectionError,
    PrometheusInvalidResponseError,
    PrometheusQueryError,
    PrometheusRateLimitError,
    PrometheusSSRFError,
)
from app.integrations.prometheus.schemas import (
    PrometheusConnectRequest,
    PrometheusMetricMappingsRequest,
    PrometheusStatusResponse,
    PrometheusTestResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Integrations - Prometheus"])


def _get_integration_or_none(db: Session) -> Optional[PrometheusIntegration]:
    return db.execute(select(PrometheusIntegration)).scalar_one_or_none()


def _safe_prometheus_message(exc: Exception) -> str:
    """Map a Prometheus exception to an operator-safe message."""
    if isinstance(exc, PrometheusSSRFError):
        return "The Prometheus URL is not permitted by security policy."
    if isinstance(exc, PrometheusAuthenticationError):
        return "Prometheus authentication failed."
    if isinstance(exc, PrometheusRateLimitError):
        return "Prometheus rate limit exceeded; try again later."
    if isinstance(exc, PrometheusConnectionError):
        return "Could not reach the Prometheus server."
    if isinstance(exc, PrometheusQueryError):
        return "Prometheus rejected the query."
    if isinstance(exc, PrometheusInvalidResponseError):
        return "Prometheus returned an invalid response."
    return "Prometheus operation failed."


def _safe_test_message(result) -> Optional[str]:
    """Return a safe diagnostic message for a connection test result."""
    if result.success:
        return None
    if result.stage == "AUTHENTICATION":
        return "Prometheus authentication failed."
    if result.stage == "CONNECTIVITY":
        return "Could not reach the Prometheus server."
    return "Prometheus connection test failed."


def _safe_test_details(result) -> Dict[str, Any]:
    """Expose only non-sensitive aggregate details from a connection test."""
    allowed = {"available_metrics_count", "series_count", "status_code"}
    return {
        key: value
        for key, value in (result.details or {}).items()
        if key in allowed and isinstance(value, (int, float, bool))
    }


def _safe_stored_error(value: Optional[str]) -> Optional[str]:
    """Avoid returning legacy raw error text stored before sanitization."""
    if not value:
        return None
    allowed = {
        "The Prometheus URL is not permitted by security policy.",
        "Prometheus authentication failed.",
        "Prometheus rate limit exceeded; try again later.",
        "Could not reach the Prometheus server.",
        "Prometheus rejected the query.",
        "Prometheus returned an invalid response.",
        "Prometheus operation failed.",
        "Prometheus connection test failed.",
    }
    return value if value in allowed else "Prometheus connection test failed. See server logs."


def _handle_prometheus_error(exc: Exception) -> HTTPException:
    message = _safe_prometheus_message(exc)
    if isinstance(exc, PrometheusSSRFError):
        return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=message)
    if isinstance(exc, PrometheusAuthenticationError):
        return HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=message)
    if isinstance(exc, PrometheusRateLimitError):
        return HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=message)
    if isinstance(exc, PrometheusConnectionError):
        return HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=message)
    if isinstance(exc, PrometheusQueryError):
        return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=message)
    if isinstance(exc, PrometheusInvalidResponseError):
        return HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=message)
    return HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=message)


# Test override hook for isolated mock client in automated testing
_custom_prometheus_client: Optional[httpx.Client] = None


def _build_client_from_integration(
    integ: PrometheusIntegration,
    settings: Settings,
) -> PrometheusClient:
    username = None
    password = None
    bearer_token = None

    if integ.encrypted_credentials:
        try:
            raw_creds = decrypt_credential(integ.encrypted_credentials)
            creds_data = json.loads(raw_creds)
            username = creds_data.get("username")
            password = creds_data.get("password")
            bearer_token = creds_data.get("bearer_token")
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
    return PrometheusClient(config=config, custom_client=_custom_prometheus_client)


@router.get(
    "/",
    response_model=PrometheusStatusResponse,
    summary="Retrieve safe Prometheus integration status",
)
def get_status(
    db: Session = Depends(get_db),
    _session: Optional[AdminSession] = Depends(get_current_session),
) -> PrometheusStatusResponse:
    integ = _get_integration_or_none(db)
    if integ is None or integ.status == "DISCONNECTED":
        return PrometheusStatusResponse(
            is_configured=False,
            status="UNCONFIGURED",
        )

    return PrometheusStatusResponse(
        is_configured=True,
        status=integ.status,
        api_url=integ.api_url,
        auth_type=integ.auth_type,
        verify_tls=integ.verify_tls,
        metric_mappings=integ.metric_mappings or {},
        last_connection_test_at=integ.last_connection_test_at,
        last_connection_test_success=integ.last_connection_test_success,
        last_connection_test_error=_safe_stored_error(integ.last_connection_test_error),
        last_successful_connection_at=integ.last_successful_connection_at,
    )


@router.post(
    "/connect",
    response_model=PrometheusStatusResponse,
    summary="Connect and persist Prometheus credentials",
    dependencies=[Depends(verify_csrf), Depends(require_non_demo_mode)],
)
def connect_prometheus(
    req: PrometheusConnectRequest,
    db: Session = Depends(get_db),
    _admin: AdminUser = Depends(require_admin),
    settings: Settings = Depends(get_settings),
) -> PrometheusStatusResponse:
    # 1. Test connection first
    try:
        config = PrometheusIntegrationConfig(
            api_url=req.api_url,
            auth_type=req.auth_type,
            username=req.username,
            password=req.password,
            bearer_token=req.bearer_token,
            verify_tls=req.verify_tls,
            allow_private_ips=settings.PROMETHEUS_ALLOW_PRIVATE_IPS,
            allow_insecure_http=settings.PROMETHEUS_ALLOW_INSECURE_HTTP,
        )
        client = PrometheusClient(config=config, custom_client=_custom_prometheus_client)
        test_res = client.test_connection()
    except Exception as exc:
        logger.warning("Prometheus connection attempt failed.", exc_info=True)
        record_prometheus_connection_event(
            action="CONNECT",
            api_url=req.api_url,
            success=False,
            error_message=_safe_prometheus_message(exc),
        )
        raise _handle_prometheus_error(exc)

    if not test_res.success:
        safe_message = _safe_test_message(test_res) or "Prometheus connection test failed."
        record_prometheus_connection_event(
            action="CONNECT",
            api_url=req.api_url,
            success=False,
            error_message=safe_message,
            details=_safe_test_details(test_res),
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=safe_message,
        )

    # 2. Encrypt credentials
    encrypted_creds = None
    if req.auth_type == PrometheusAuthType.BASIC and (req.username or req.password):
        creds_json = json.dumps({"username": req.username, "password": req.password})
        encrypted_creds = encrypt_credential(creds_json)
    elif req.auth_type == PrometheusAuthType.BEARER and req.bearer_token:
        creds_json = json.dumps({"bearer_token": req.bearer_token})
        encrypted_creds = encrypt_credential(creds_json)

    # 3. Upsert record
    now = datetime.now(timezone.utc)
    integ = _get_integration_or_none(db)
    if integ is None:
        integ = PrometheusIntegration(
            singleton_lock=1,
            api_url=req.api_url,
            auth_type=req.auth_type.value,
            encrypted_credentials=encrypted_creds,
            verify_tls=req.verify_tls,
            status="CONNECTED",
            metric_mappings={},
            last_connection_test_at=now,
            last_connection_test_success=True,
            last_successful_connection_at=now,
            created_at=now,
            updated_at=now,
        )
        db.add(integ)
    else:
        integ.api_url = req.api_url
        integ.auth_type = req.auth_type.value
        integ.encrypted_credentials = encrypted_creds
        integ.verify_tls = req.verify_tls
        integ.status = "CONNECTED"
        integ.last_connection_test_at = now
        integ.last_connection_test_success = True
        integ.last_connection_test_error = None
        integ.last_successful_connection_at = now
        integ.updated_at = now

    # Commit the connection state and its audit event atomically. If the
    # Chronicle write fails, roll back so no connection is reported without
    # matching audit evidence.
    try:
        record_prometheus_connection_event(
            action="CONNECT",
            api_url=req.api_url,
            success=True,
            details=_safe_test_details(test_res),
            session=db,
        )
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(integ)

    return get_status(db=db)


@router.post(
    "/test",
    response_model=PrometheusTestResponse,
    summary="Test currently active Prometheus connection",
    dependencies=[Depends(verify_csrf), Depends(require_non_demo_mode)],
)
def test_connection(
    db: Session = Depends(get_db),
    _admin: AdminUser = Depends(require_admin),
    settings: Settings = Depends(get_settings),
) -> PrometheusTestResponse:
    integ = _get_integration_or_none(db)
    if integ is None or integ.status == "DISCONNECTED":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Prometheus integration is not configured. Connect first.",
        )

    now = datetime.now(timezone.utc)
    try:
        client = _build_client_from_integration(integ, settings)
        test_res = client.test_connection()
    except Exception as exc:
        logger.warning("Prometheus connection test failed.", exc_info=True)
        integ.last_connection_test_at = now
        integ.last_connection_test_success = False
        integ.last_connection_test_error = _safe_prometheus_message(exc)
        integ.status = "FAILED"

        # Health-state update and failure audit event are one transaction.
        try:
            record_prometheus_connection_event(
                action="TEST",
                api_url=integ.api_url,
                success=False,
                error_message=_safe_prometheus_message(exc),
                session=db,
            )
            db.commit()
        except Exception:
            db.rollback()
            raise
        raise _handle_prometheus_error(exc)

    safe_message = _safe_test_message(test_res)
    safe_details = _safe_test_details(test_res)
    integ.last_connection_test_at = now
    integ.last_connection_test_success = test_res.success
    integ.last_connection_test_error = safe_message if not test_res.success else None
    if test_res.success:
        integ.status = "CONNECTED"
        integ.last_successful_connection_at = now
    else:
        integ.status = "FAILED"

    # Health-state update and audit event are one transaction.
    try:
        record_prometheus_connection_event(
            action="TEST",
            api_url=integ.api_url,
            success=test_res.success,
            error_message=safe_message if not test_res.success else None,
            details=safe_details,
            session=db,
        )
        db.commit()
    except Exception:
        db.rollback()
        raise

    return PrometheusTestResponse(
        success=test_res.success,
        stage=test_res.stage,
        error_type=test_res.error_type,
        error_message=safe_message if not test_res.success else None,
        tested_at=now,
        details=safe_details,
    )


@router.get(
    "/metrics",
    response_model=List[str],
    summary="List available metric names from Prometheus",
)
def list_metrics(
    db: Session = Depends(get_db),
    _admin: AdminUser = Depends(require_admin),
    settings: Settings = Depends(get_settings),
) -> List[str]:
    integ = _get_integration_or_none(db)
    if integ is None or integ.status == "DISCONNECTED":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Prometheus integration is not configured. Connect first.",
        )

    try:
        client = _build_client_from_integration(integ, settings)
        return client.get_metric_names()
    except Exception as exc:
        raise _handle_prometheus_error(exc)


@router.put(
    "/mappings",
    response_model=PrometheusStatusResponse,
    summary="Update Prometheus metric and label mappings",
    dependencies=[Depends(verify_csrf), Depends(require_non_demo_mode)],
)
def update_mappings(
    req: PrometheusMetricMappingsRequest,
    db: Session = Depends(get_db),
    _admin: AdminUser = Depends(require_admin),
) -> PrometheusStatusResponse:
    integ = _get_integration_or_none(db)
    if integ is None or integ.status == "DISCONNECTED":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Prometheus integration is not configured. Connect first.",
        )

    clean_mappings = {k: v for k, v in req.model_dump().items() if v is not None}
    integ.metric_mappings = clean_mappings
    integ.updated_at = datetime.now(timezone.utc)

    # Commit the mapping change and its audit event atomically.
    try:
        record_prometheus_connection_event(
            action="UPDATE_MAPPINGS",
            api_url=integ.api_url,
            success=True,
            details=clean_mappings,
            session=db,
        )
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(integ)

    return get_status(db=db)


@router.delete(
    "/",
    summary="Disconnect Prometheus integration",
    dependencies=[Depends(verify_csrf), Depends(require_non_demo_mode)],
)
def disconnect_prometheus(
    db: Session = Depends(get_db),
    _admin: AdminUser = Depends(require_admin),
) -> Dict[str, str]:
    integ = _get_integration_or_none(db)
    if integ is None or integ.status == "DISCONNECTED":
        return {"message": "Prometheus integration is already disconnected."}

    api_url = integ.api_url
    integ.status = "DISCONNECTED"
    integ.encrypted_credentials = None
    integ.updated_at = datetime.now(timezone.utc)

    # Commit the disconnect and its audit event atomically.
    try:
        record_prometheus_connection_event(
            action="DISCONNECT",
            api_url=api_url,
            success=True,
            session=db,
        )
        db.commit()
    except Exception:
        db.rollback()
        raise

    return {"message": "Prometheus integration disconnected successfully."}

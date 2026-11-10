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

from app.auth.dependencies import get_current_session, verify_csrf
from app.auth.models import AdminSession
from app.config import Settings, get_settings
from app.database import get_db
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
    PrometheusQueryError,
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


def _handle_prometheus_error(exc: Exception) -> HTTPException:
    if isinstance(exc, PrometheusSSRFError):
        return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"SSRF violation: {exc}")
    if isinstance(exc, PrometheusAuthenticationError):
        return HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=f"Authentication failure: {exc}")
    if isinstance(exc, PrometheusConnectionError):
        return HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=f"Prometheus connectivity failure: {exc}")
    if isinstance(exc, PrometheusQueryError):
        return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"PromQL error: {exc}")
    return HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc))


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
        allow_private_ips=getattr(settings, "PROMETHEUS_ALLOW_PRIVATE_IPS", True),
        allow_insecure_http=getattr(settings, "PROMETHEUS_ALLOW_INSECURE_HTTP", True),
    )
    return PrometheusClient(config=config, custom_client=_custom_prometheus_client)


@router.get(
    "/",
    response_model=PrometheusStatusResponse,
    summary="Retrieve safe Prometheus integration status",
)
def get_status(
    db: Session = Depends(get_db),
    session: AdminSession = Depends(get_current_session),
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
        last_connection_test_error=integ.last_connection_test_error,
        last_successful_connection_at=integ.last_successful_connection_at,
    )


@router.post(
    "/connect",
    response_model=PrometheusStatusResponse,
    summary="Connect and persist Prometheus credentials",
    dependencies=[Depends(verify_csrf)],
)
def connect_prometheus(
    req: PrometheusConnectRequest,
    db: Session = Depends(get_db),
    session: AdminSession = Depends(get_current_session),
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
            allow_private_ips=getattr(settings, "PROMETHEUS_ALLOW_PRIVATE_IPS", True),
            allow_insecure_http=getattr(settings, "PROMETHEUS_ALLOW_INSECURE_HTTP", True),
        )
        client = PrometheusClient(config=config, custom_client=_custom_prometheus_client)
        test_res = client.test_connection()
    except Exception as exc:
        record_prometheus_connection_event(
            action="CONNECT",
            api_url=req.api_url,
            success=False,
            error_message=str(exc),
        )
        raise _handle_prometheus_error(exc)

    if not test_res.success:
        record_prometheus_connection_event(
            action="CONNECT",
            api_url=req.api_url,
            success=False,
            error_message=test_res.message,
            details=test_res.details,
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Prometheus connection test failed: {test_res.message}",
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

    db.commit()
    db.refresh(integ)

    record_prometheus_connection_event(
        action="CONNECT",
        api_url=req.api_url,
        success=True,
        details=test_res.details,
    )

    return get_status(db=db, session=session)


@router.post(
    "/test",
    response_model=PrometheusTestResponse,
    summary="Test currently active Prometheus connection",
    dependencies=[Depends(verify_csrf)],
)
def test_connection(
    db: Session = Depends(get_db),
    session: AdminSession = Depends(get_current_session),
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
        integ.last_connection_test_at = now
        integ.last_connection_test_success = False
        integ.last_connection_test_error = str(exc)
        integ.status = "FAILED"
        db.commit()

        record_prometheus_connection_event(
            action="TEST",
            api_url=integ.api_url,
            success=False,
            error_message=str(exc),
        )
        raise _handle_prometheus_error(exc)

    integ.last_connection_test_at = now
    integ.last_connection_test_success = test_res.success
    integ.last_connection_test_error = test_res.message if not test_res.success else None
    if test_res.success:
        integ.status = "CONNECTED"
        integ.last_successful_connection_at = now
    else:
        integ.status = "FAILED"
    db.commit()

    record_prometheus_connection_event(
        action="TEST",
        api_url=integ.api_url,
        success=test_res.success,
        error_message=test_res.message if not test_res.success else None,
        details=test_res.details,
    )

    return PrometheusTestResponse(
        success=test_res.success,
        stage=test_res.stage,
        error_type=test_res.error_type,
        error_message=test_res.message if not test_res.success else None,
        tested_at=now,
        details=test_res.details,
    )


@router.get(
    "/metrics",
    response_model=List[str],
    summary="List available metric names from Prometheus",
)
def list_metrics(
    db: Session = Depends(get_db),
    session: AdminSession = Depends(get_current_session),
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
    dependencies=[Depends(verify_csrf)],
)
def update_mappings(
    req: PrometheusMetricMappingsRequest,
    db: Session = Depends(get_db),
    session: AdminSession = Depends(get_current_session),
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
    db.commit()
    db.refresh(integ)

    record_prometheus_connection_event(
        action="UPDATE_MAPPINGS",
        api_url=integ.api_url,
        success=True,
        details=clean_mappings,
    )

    return get_status(db=db, session=session)


@router.delete(
    "/",
    summary="Disconnect Prometheus integration",
    dependencies=[Depends(verify_csrf)],
)
def disconnect_prometheus(
    db: Session = Depends(get_db),
    session: AdminSession = Depends(get_current_session),
) -> Dict[str, str]:
    integ = _get_integration_or_none(db)
    if integ is None or integ.status == "DISCONNECTED":
        return {"message": "Prometheus integration is already disconnected."}

    api_url = integ.api_url
    integ.status = "DISCONNECTED"
    integ.encrypted_credentials = None
    integ.updated_at = datetime.now(timezone.utc)
    db.commit()

    record_prometheus_connection_event(
        action="DISCONNECT",
        api_url=api_url,
        success=True,
    )

    return {"message": "Prometheus integration disconnected successfully."}

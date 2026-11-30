"""Demo Scenario Manager API endpoints for isolated product demonstrations."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel
from sqlalchemy.exc import SQLAlchemyError

from app.auth.dependencies import require_demo_manager, require_viewer, verify_csrf
from app.auth.models import AdminUser
from app.config import Settings, get_settings
from app.database import demo_engine as default_demo_engine
from app.demo.scenarios import DEMO_SCENARIOS, DEMO_SCENARIOS_BY_ID, DemoScenarioDefinition
from app.demo.seeder import seed_demo_scenario
from app.demo.state import demo_state_manager, is_demo_mode_active
from rampart.chronicle.exceptions import ChronicleStorageError

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/demo", tags=["Demo Scenario Manager"])


class WalkthroughStepResponse(BaseModel):
    step_number: int
    title: str
    route: str
    page_label: str
    talking_point: str
    what_to_highlight: str


class DemoScenarioResponse(BaseModel):
    scenario_id: str
    title: str
    short_label: str
    category: str
    description: str
    expected_outcome: str
    application_areas: List[str]
    primary_rollout_id: Optional[str] = None
    walkthrough_steps: List[WalkthroughStepResponse]


class DemoStatusResponse(BaseModel):
    active: bool
    operating_mode: str
    scenario_id: Optional[str] = None
    loaded_at: Optional[str] = None
    active_scenario: Optional[DemoScenarioResponse] = None


class DemoScenarioCatalogResponse(BaseModel):
    active: bool
    active_scenario_id: Optional[str] = None
    scenarios: List[DemoScenarioResponse]


def _serialize_scenario(defn: DemoScenarioDefinition) -> DemoScenarioResponse:
    return DemoScenarioResponse(
        scenario_id=defn.scenario_id,
        title=defn.title,
        short_label=defn.short_label,
        category=defn.category,
        description=defn.description,
        expected_outcome=defn.expected_outcome,
        application_areas=list(defn.application_areas),
        primary_rollout_id=defn.primary_rollout_id,
        walkthrough_steps=[
            WalkthroughStepResponse(
                step_number=step.step_number,
                title=step.title,
                route=step.route,
                page_label=step.page_label,
                talking_point=step.talking_point,
                what_to_highlight=step.what_to_highlight,
            )
            for step in defn.walkthrough_steps
        ],
    )


def _build_status(settings: Settings, target_engine=None) -> DemoStatusResponse:
    snap = demo_state_manager.get_state(settings, target_engine=target_engine)
    active = settings.OPERATING_MODE == "DEMO" or snap.active
    defn = DEMO_SCENARIOS_BY_ID.get(snap.scenario_id) if (active and snap.scenario_id) else None
    return DemoStatusResponse(
        active=active,
        operating_mode="DEMO" if active else settings.OPERATING_MODE,
        scenario_id=snap.scenario_id if active else None,
        loaded_at=snap.loaded_at if active else None,
        active_scenario=_serialize_scenario(defn) if defn else None,
    )


def _resolve_demo_engine(request: Request):
    return getattr(request.app.state, "demo_engine", None) or default_demo_engine


@router.get(
    "/status",
    response_model=DemoStatusResponse,
    summary="Retrieve current Demo Mode status and active scenario",
)
def get_demo_status(
    request: Request,
    settings: Settings = Depends(get_settings),
    _user: AdminUser = Depends(require_viewer),
) -> DemoStatusResponse:
    target_engine = getattr(request.app.state, "demo_engine", None)
    return _build_status(settings, target_engine=target_engine)


@router.get(
    "/scenarios",
    response_model=DemoScenarioCatalogResponse,
    summary="List all prepared deterministic demo scenarios",
)
def list_demo_scenarios(
    request: Request,
    settings: Settings = Depends(get_settings),
    _user: AdminUser = Depends(require_viewer),
) -> DemoScenarioCatalogResponse:
    target_engine = getattr(request.app.state, "demo_engine", None)
    snap = demo_state_manager.get_state(settings, target_engine=target_engine)
    active = settings.OPERATING_MODE == "DEMO" or snap.active
    return DemoScenarioCatalogResponse(
        active=active,
        active_scenario_id=snap.scenario_id if active else None,
        scenarios=[_serialize_scenario(s) for s in DEMO_SCENARIOS],
    )


@router.post(
    "/scenarios/{scenario_id}/load",
    response_model=DemoStatusResponse,
    summary="Enter Demo Mode or switch to a prepared deterministic scenario",
    dependencies=[Depends(verify_csrf)],
)
def load_demo_scenario(
    scenario_id: str,
    request: Request,
    settings: Settings = Depends(get_settings),
    _operator: AdminUser = Depends(require_demo_manager),
) -> DemoStatusResponse:
    if scenario_id not in DEMO_SCENARIOS_BY_ID:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Unknown demo scenario '{scenario_id}'.",
        )

    target_engine = _resolve_demo_engine(request)
    try:
        seed_demo_scenario(scenario_id, target_engine)
    except (ChronicleStorageError, SQLAlchemyError) as exc:
        logger.error("Demo scenario '%s' seeding failed: %s", scenario_id, type(exc).__name__, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to initialize the isolated demo database for this scenario. Check server logs for details.",
        ) from None
    loaded_at = datetime.now(timezone.utc).isoformat()
    state_engine = getattr(request.app.state, "demo_engine", None)
    demo_state_manager.set_active(
        scenario_id=scenario_id,
        loaded_at=loaded_at,
        settings=settings,
        target_engine=state_engine,
    )
    return _build_status(settings, target_engine=state_engine)


@router.post(
    "/reset",
    response_model=DemoStatusResponse,
    summary="Reset the currently loaded demo scenario to its exact initial state",
    dependencies=[Depends(verify_csrf)],
)
def reset_demo_scenario(
    request: Request,
    settings: Settings = Depends(get_settings),
    _operator: AdminUser = Depends(require_demo_manager),
) -> DemoStatusResponse:
    state_engine = getattr(request.app.state, "demo_engine", None)
    snap = demo_state_manager.get_state(settings, target_engine=state_engine)
    active = settings.OPERATING_MODE == "DEMO" or snap.active
    if not active or not snap.scenario_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Demo Mode is not currently active with a loaded scenario.",
        )

    target_engine = _resolve_demo_engine(request)
    try:
        seed_demo_scenario(snap.scenario_id, target_engine)
    except (ChronicleStorageError, SQLAlchemyError) as exc:
        logger.error("Demo scenario '%s' reset failed: %s", snap.scenario_id, type(exc).__name__, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to reset the isolated demo database for this scenario. Check server logs for details.",
        ) from None
    loaded_at = datetime.now(timezone.utc).isoformat()
    demo_state_manager.set_active(
        scenario_id=snap.scenario_id,
        loaded_at=loaded_at,
        settings=settings,
        target_engine=state_engine,
    )
    return _build_status(settings, target_engine=state_engine)


@router.post(
    "/exit",
    response_model=DemoStatusResponse,
    summary="Exit Demo Mode and return to Operational Mode",
    dependencies=[Depends(verify_csrf)],
)
def exit_demo_mode(
    request: Request,
    settings: Settings = Depends(get_settings),
    _operator: AdminUser = Depends(require_demo_manager),
) -> DemoStatusResponse:
    if settings.OPERATING_MODE == "DEMO":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Backend process was booted with OPERATING_MODE=DEMO; restart in OPERATIONAL mode to exit.",
        )
    state_engine = getattr(request.app.state, "demo_engine", None)
    demo_state_manager.exit_demo(settings, target_engine=state_engine)
    return _build_status(settings, target_engine=state_engine)

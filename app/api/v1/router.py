"""API v1 master router."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.v1.auth import router as auth_router
from app.api.v1.chronicle import router as chronicle_router
from app.api.v1.command_center import router as command_center_router
from app.api.v1.demo import router as demo_router
from app.api.v1.documentation import router as documentation_router
from app.api.v1.health import router as health_router
from app.api.v1.integrations_flagsmith import router as flagsmith_router
from app.api.v1.integrations_prometheus import router as prometheus_router
from app.api.v1.investigations import router as investigations_router
from app.api.v1.rollouts import router as rollouts_router
from app.api.v1.users import router as users_router

api_v1_router = APIRouter()

api_v1_router.include_router(health_router)
api_v1_router.include_router(demo_router)
api_v1_router.include_router(documentation_router)
api_v1_router.include_router(auth_router)
api_v1_router.include_router(users_router)
api_v1_router.include_router(investigations_router)
api_v1_router.include_router(command_center_router)
api_v1_router.include_router(chronicle_router, prefix="/chronicle")
api_v1_router.include_router(flagsmith_router, prefix="/integrations/flagsmith")
api_v1_router.include_router(prometheus_router, prefix="/integrations/prometheus")
api_v1_router.include_router(rollouts_router, prefix="/rollouts")


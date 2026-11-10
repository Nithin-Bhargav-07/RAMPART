"""Configuration models for Prometheus integration."""

from __future__ import annotations

import enum
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class PrometheusAuthType(str, enum.Enum):
    """Authentication type supported for Prometheus."""

    NONE = "NONE"
    BASIC = "BASIC"
    BEARER = "BEARER"


class PrometheusIntegrationConfig(BaseModel):
    """Configuration required to connect and query a Prometheus server."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    api_url: str = Field(..., min_length=1, max_length=512)
    auth_type: PrometheusAuthType = Field(default=PrometheusAuthType.NONE)
    username: Optional[str] = Field(default=None, max_length=128)
    password: Optional[str] = Field(default=None, max_length=256)
    bearer_token: Optional[str] = Field(default=None, max_length=1024)

    verify_tls: bool = Field(default=True)
    timeout_seconds: float = Field(default=10.0, ge=1.0, le=60.0)
    max_retries: int = Field(default=3, ge=0, le=5)

    allow_private_ips: bool = Field(default=False)
    allow_insecure_http: bool = Field(default=False)

    @field_validator("api_url")
    @classmethod
    def normalize_api_url(cls, v: str) -> str:
        """Strip trailing slashes and whitespace."""
        return v.strip().rstrip("/")


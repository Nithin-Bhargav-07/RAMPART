"""Application configuration using Pydantic Settings."""

from __future__ import annotations

from functools import lru_cache
from typing import List, Optional

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """RAMPART application configuration validated from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Core Application Info
    PROJECT_NAME: str = "RAMPART"
    VERSION: str = "0.1.0"
    API_V1_STR: str = "/api/v1"
    ENVIRONMENT: str = Field(default="development", description="development, staging, production, test")
    OPERATING_MODE: str = Field(
        default="OPERATIONAL",
        description="Operational, Demo, or Test mode: OPERATIONAL, DEMO, TEST",
    )
    LOG_LEVEL: str = "INFO"

    # Database
    DATABASE_URL: str = Field(
        default="postgresql://rampart:rampart_secret@localhost:5432/rampart",
        description="SQLAlchemy database connection string",
    )
    DEMO_DATABASE_URL: str = Field(
        default="sqlite:///./rampart_demo.db",
        description="Isolated SQLAlchemy database connection string for Demo Mode",
    )
    DEMO_STATE_FILE: str = Field(
        default="rampart_demo_state.json",
        description="State file tracking active Demo Mode scenario",
    )
    DB_POOL_SIZE: int = 5
    DB_MAX_OVERFLOW: int = 10
    DB_POOL_TIMEOUT: int = 30
    DB_POOL_PRE_PING: bool = True

    # Registration Policy
    ALLOW_PUBLIC_REGISTRATION: Optional[bool] = Field(
        default=None,
        description="Explicitly allow/disallow public self-registration. Defaults to False in production, True otherwise.",
    )

    # Dedicated Shared Demo Account Provisioning
    DEMO_USER_USERNAME: Optional[str] = Field(
        default=None,
        description="Username for the dedicated least-privileged public demo account (e.g., rampart_judge).",
    )
    DEMO_USER_PASSWORD: Optional[str] = Field(
        default=None,
        description="Password for the dedicated public demo account. Never hardcoded or logged.",
    )

    # Security & Sessions
    SECRET_KEY: str = Field(
        default="rampart_insecure_development_secret_change_me_in_production_32chars",
        description="Cryptographic secret key for signing and hashing",
        min_length=32,
    )
    FLAGSMITH_ENCRYPTION_KEY: str | None = Field(
        default=None,
        description="Dedicated Fernet key or secret for encrypting Flagsmith integration credentials",
    )
    FLAGSMITH_ALLOW_INSECURE_HTTP: bool = Field(
        default=False,
        description="Permit plain http:// Flagsmith endpoints for local testing/development",
    )
    FLAGSMITH_ALLOW_PRIVATE_IPS: bool = Field(
        default=False,
        description="Permit private/localhost IPs for Flagsmith endpoints in controlled development",
    )
    PROMETHEUS_ALLOW_INSECURE_HTTP: bool = Field(
        default=False,
        description="Permit plain http:// Prometheus endpoints for local testing/development",
    )
    PROMETHEUS_ALLOW_PRIVATE_IPS: bool = Field(
        default=False,
        description="Permit private/localhost IPs for Prometheus endpoints in controlled development",
    )
    SESSION_COOKIE_NAME: str = "rampart_session"
    SESSION_MAX_AGE_SECONDS: int = 86400  # 24 hours
    COOKIE_SECURE: bool = False  # Set to True in production with HTTPS
    COOKIE_SAMESITE: str = "lax"
    COOKIE_HTTPONLY: bool = True
    CSRF_HEADER_NAME: str = "X-CSRF-Token"

    # Background monitoring worker
    MONITORING_WORKER_ENABLED: bool = Field(
        default=False,
        description="Enable the background Guard evaluation worker for active rollouts",
    )
    MONITORING_WORKER_POLL_INTERVAL_SECONDS: float = Field(
        default=30.0,
        ge=5.0,
        le=3600.0,
        description="Polling interval for the background monitoring worker",
    )
    MONITORING_WORKER_WINDOW_MINUTES: int = Field(
        default=5,
        ge=1,
        le=1440,
        description="Guard observation window used by the background monitoring worker",
    )

    # CORS
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
    ]

    @field_validator("ENVIRONMENT")
    @classmethod
    def validate_environment(cls, v: str) -> str:
        valid_envs = {"development", "staging", "production", "test"}
        cleaned = v.lower().strip()
        if cleaned not in valid_envs:
            raise ValueError(f"ENVIRONMENT must be one of {valid_envs} (got {v!r})")
        return cleaned

    @field_validator("OPERATING_MODE")
    @classmethod
    def validate_operating_mode(cls, v: str) -> str:
        valid_modes = {"OPERATIONAL", "DEMO", "TEST"}
        cleaned = (v or "").upper().strip()
        if cleaned not in valid_modes:
            raise ValueError(f"OPERATING_MODE must be one of {valid_modes} (got {v!r})")
        return cleaned

    @property
    def is_public_registration_enabled(self) -> bool:
        """Public registration defaults to disabled in production unless explicitly enabled."""
        if self.ALLOW_PUBLIC_REGISTRATION is not None:
            return self.ALLOW_PUBLIC_REGISTRATION
        return self.ENVIRONMENT != "production"


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings singleton."""
    return Settings()


"""Application configuration using Pydantic Settings."""

from __future__ import annotations

from functools import lru_cache
from typing import List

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
    LOG_LEVEL: str = "INFO"

    # Database
    DATABASE_URL: str = Field(
        default="postgresql://rampart:rampart_secret@localhost:5432/rampart",
        description="SQLAlchemy database connection string",
    )
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20
    DB_POOL_TIMEOUT: int = 30
    DB_POOL_PRE_PING: bool = True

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
    SESSION_COOKIE_NAME: str = "rampart_session"
    SESSION_MAX_AGE_SECONDS: int = 86400  # 24 hours
    COOKIE_SECURE: bool = False  # Set to True in production with HTTPS
    COOKIE_SAMESITE: str = "lax"
    COOKIE_HTTPONLY: bool = True
    CSRF_HEADER_NAME: str = "X-CSRF-Token"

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


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings singleton."""
    return Settings()


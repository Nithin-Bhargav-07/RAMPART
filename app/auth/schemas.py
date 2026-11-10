"""Pydantic schemas for authentication requests, responses, and session status."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class AdminSetupRequest(BaseModel):
    """Initial one-time administrator account creation request."""

    model_config = ConfigDict(extra="forbid")

    username: str = Field(
        ...,
        min_length=3,
        max_length=64,
        pattern=r"^[a-zA-Z0-9_\-\.]+$",
        description="Administrator username",
    )
    password: str = Field(
        ...,
        min_length=8,
        max_length=128,
        description="Administrator password (min 8 characters)",
    )


class AdminLoginRequest(BaseModel):
    """Administrator login credentials."""

    model_config = ConfigDict(extra="forbid")

    username: str = Field(..., min_length=1, max_length=64)
    password: str = Field(..., min_length=1, max_length=128)


class PasswordChangeRequest(BaseModel):
    """Authenticated administrator password change request."""

    model_config = ConfigDict(extra="forbid")

    current_password: str = Field(..., min_length=1)
    new_password: str = Field(
        ...,
        min_length=8,
        max_length=128,
        description="New password (min 8 characters)",
    )


class AdminUserResponse(BaseModel):
    """Safe public representation of an administrator account (zero secrets)."""

    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: int
    username: str
    created_at: datetime
    last_login_at: Optional[datetime] = None


class SetupStatusResponse(BaseModel):
    """Indicates whether initial administrator setup is required."""

    model_config = ConfigDict(extra="forbid")

    setup_required: bool


class AuthStatusResponse(BaseModel):
    """Current authentication session status."""

    model_config = ConfigDict(extra="forbid")

    authenticated: bool
    user: Optional[AdminUserResponse] = None
    csrf_token: Optional[str] = None


class MessageResponse(BaseModel):
    """Generic status response."""

    model_config = ConfigDict(extra="forbid")

    message: str


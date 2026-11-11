"""Pydantic schemas for authentication requests, responses, and session status."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.auth.models import UserRole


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
    full_name: Optional[str] = Field(
        default=None,
        max_length=128,
        description="Optional display or full name",
    )


class AdminLoginRequest(BaseModel):
    """User login credentials."""

    model_config = ConfigDict(extra="forbid")

    username: str = Field(..., min_length=1, max_length=64)
    password: str = Field(..., min_length=1, max_length=128)


class PasswordChangeRequest(BaseModel):
    """Authenticated user password change request."""

    model_config = ConfigDict(extra="forbid")

    current_password: str = Field(..., min_length=1)
    new_password: str = Field(
        ...,
        min_length=8,
        max_length=128,
        description="New password (min 8 characters)",
    )


class UserResponse(BaseModel):
    """Safe public representation of a user account (zero secrets)."""

    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: int
    username: str
    role: str
    is_active: bool
    full_name: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    last_login_at: Optional[datetime] = None


# Backward-compatible alias
AdminUserResponse = UserResponse


class CreateUserRequest(BaseModel):
    """Request schema for creating a new user account (Admin only)."""

    model_config = ConfigDict(extra="forbid")

    username: str = Field(
        ...,
        min_length=3,
        max_length=64,
        pattern=r"^[a-zA-Z0-9_\-\.]+$",
        description="Username for the new account",
    )
    password: str = Field(
        ...,
        min_length=8,
        max_length=128,
        description="Account password (min 8 characters)",
    )
    role: UserRole = Field(
        default=UserRole.OPERATOR,
        description="Assigned role: ADMIN, OPERATOR, or DEVELOPER",
    )
    full_name: Optional[str] = Field(
        default=None,
        max_length=128,
        description="Optional full name",
    )
    is_active: bool = Field(
        default=True,
        description="Initial active state of the account",
    )


class UpdateUserRequest(BaseModel):
    """Request schema for updating a user account (Admin only)."""

    model_config = ConfigDict(extra="forbid")

    role: Optional[UserRole] = None
    is_active: Optional[bool] = None
    full_name: Optional[str] = Field(default=None, max_length=128)
    password: Optional[str] = Field(
        default=None,
        min_length=8,
        max_length=128,
        description="New password for admin-initiated reset",
    )


class SetupStatusResponse(BaseModel):
    """Indicates whether initial administrator setup is required."""

    model_config = ConfigDict(extra="forbid")

    setup_required: bool


class AuthStatusResponse(BaseModel):
    """Current authentication session status."""

    model_config = ConfigDict(extra="forbid")

    authenticated: bool
    user: Optional[UserResponse] = None
    csrf_token: Optional[str] = None


class MessageResponse(BaseModel):
    """Generic status response."""

    model_config = ConfigDict(extra="forbid")

    message: str

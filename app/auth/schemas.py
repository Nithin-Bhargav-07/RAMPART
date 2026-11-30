"""Pydantic schemas for authentication requests, responses, and session status."""

from __future__ import annotations

import re
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.auth.models import UserRole
from app.utils.datetimes import UtcDateTime

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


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
    email: Optional[str] = Field(
        default=None,
        max_length=256,
        description="Optional administrator email address",
    )

    @field_validator("email")
    @classmethod
    def validate_optional_email(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        clean = v.strip().lower()
        if not clean:
            return None
        if not EMAIL_REGEX.match(clean):
            raise ValueError("Invalid email address format.")
        return clean


class AdminLoginRequest(BaseModel):
    """User login credentials (accepts username or email)."""

    model_config = ConfigDict(extra="forbid")

    username: str = Field(
        ...,
        min_length=1,
        max_length=256,
        description="Username or email address",
    )
    password: str = Field(..., min_length=1, max_length=128)


class UserRegisterRequest(BaseModel):
    """Self-registration request for new users (assigned DEVELOPER role)."""

    model_config = ConfigDict(extra="forbid")

    full_name: str = Field(
        ...,
        min_length=1,
        max_length=128,
        description="User's full name",
    )
    username: str = Field(
        ...,
        min_length=3,
        max_length=64,
        pattern=r"^[a-zA-Z0-9_\-\.]+$",
        description="Account username",
    )
    email: str = Field(
        ...,
        min_length=5,
        max_length=256,
        description="Account email address",
    )
    password: str = Field(
        ...,
        min_length=8,
        max_length=128,
        description="Password (min 8 characters)",
    )
    confirm_password: str = Field(
        ...,
        min_length=8,
        max_length=128,
        description="Confirm password matching password",
    )

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        clean = v.strip().lower()
        if not EMAIL_REGEX.match(clean):
            raise ValueError("Invalid email address format.")
        return clean

    @model_validator(mode="after")
    def validate_password_match(self) -> UserRegisterRequest:
        if self.password != self.confirm_password:
            raise ValueError("Passwords do not match.")
        return self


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
    email: Optional[str] = None
    role: str
    is_active: bool
    full_name: Optional[str] = None
    created_at: UtcDateTime
    updated_at: UtcDateTime
    last_login_at: Optional[UtcDateTime] = None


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
    email: Optional[str] = Field(
        default=None,
        max_length=256,
        description="Optional email address",
    )
    password: str = Field(
        ...,
        min_length=8,
        max_length=128,
        description="Account password (min 8 characters)",
    )
    role: UserRole = Field(
        ...,
        description="Assigned role: ADMIN, OPERATOR, DEVELOPER, or DEMO",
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

    @field_validator("email")
    @classmethod
    def validate_optional_email(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        clean = v.strip().lower()
        if not clean:
            return None
        if not EMAIL_REGEX.match(clean):
            raise ValueError("Invalid email address format.")
        return clean


class UpdateUserRequest(BaseModel):
    """Request schema for updating a user account (Admin only)."""

    model_config = ConfigDict(extra="forbid")

    email: Optional[str] = Field(default=None, max_length=256)
    role: Optional[UserRole] = None
    is_active: Optional[bool] = None
    full_name: Optional[str] = Field(default=None, max_length=128)
    password: Optional[str] = Field(
        default=None,
        min_length=8,
        max_length=128,
        description="New password for admin-initiated reset",
    )

    @field_validator("email")
    @classmethod
    def validate_optional_email(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        clean = v.strip().lower()
        if not clean:
            return None
        if not EMAIL_REGEX.match(clean):
            raise ValueError("Invalid email address format.")
        return clean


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

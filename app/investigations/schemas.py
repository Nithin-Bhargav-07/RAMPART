"""Pydantic schemas for persistent investigations and investigation notes."""

from __future__ import annotations

import enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.utils.datetimes import UtcDateTime


class InvestigationStatus(str, enum.Enum):
    """Investigation workflow states."""

    OPEN = "OPEN"
    ACKNOWLEDGED = "ACKNOWLEDGED"
    INVESTIGATING = "INVESTIGATING"
    RESOLVED = "RESOLVED"
    DISMISSED = "DISMISSED"


class InvestigationSeverity(str, enum.Enum):
    """Investigation severity levels."""

    INFO = "INFO"
    INFORMATIONAL = "INFO"
    WARNING = "WARNING"
    AT_RISK = "AT_RISK"
    CRITICAL = "CRITICAL"


class CreateInvestigationRequest(BaseModel):
    """Payload to manually create an investigation record (Admin/Operator only)."""

    model_config = ConfigDict(extra="forbid")

    title: str = Field(..., min_length=3, max_length=256, description="Summary title of the investigation")
    finding_key: Optional[str] = Field(default=None, max_length=128, description="Optional custom finding identifier")
    description: Optional[str] = Field(default=None, max_length=4000, description="Detailed context or observation notes")
    severity: InvestigationSeverity = Field(default=InvestigationSeverity.AT_RISK, description="Severity level")
    assignee_id: Optional[int] = Field(default=None, description="Optional initial assignee (must be active Admin or Operator)")

    @field_validator("title")
    @classmethod
    def validate_title_non_empty(cls, v: str) -> str:
        s = v.strip()
        if not s:
            raise ValueError("Title cannot be blank or whitespace-only.")
        return s


class UpdateInvestigationRequest(BaseModel):
    """Payload to update investigation status, assignment, or details (Admin/Operator only)."""

    model_config = ConfigDict(extra="forbid")

    status: Optional[InvestigationStatus] = Field(default=None, description="New investigation status")
    assignee_id: Optional[int] = Field(default=None, description="User ID to assign, or -1 to unassign")
    resolution_reason: Optional[str] = Field(default=None, max_length=1000, description="Reason for resolution")
    dismissal_reason: Optional[str] = Field(default=None, max_length=1000, description="Reason for dismissal")
    title: Optional[str] = Field(default=None, min_length=3, max_length=256, description="Updated title")
    description: Optional[str] = Field(default=None, max_length=4000, description="Updated description")


class CreateInvestigationNoteRequest(BaseModel):
    """Payload to append a timestamped note to an investigation (all active authenticated roles)."""

    model_config = ConfigDict(extra="forbid")

    content: str = Field(..., min_length=1, max_length=4000, description="Note content")

    @field_validator("content")
    @classmethod
    def validate_content_non_empty(cls, v: str) -> str:
        s = v.strip()
        if not s:
            raise ValueError("Note content cannot be blank or whitespace-only.")
        return s


class InvestigationNoteResponse(BaseModel):
    """Public representation of an investigation note."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    note_id: str
    investigation_id: str
    author_id: int
    author_username: str
    author_role: str
    content: str
    created_at: UtcDateTime


class InvestigationResponse(BaseModel):
    """Public representation of an investigation record."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    investigation_id: str
    rollout_id: str
    finding_key: str
    title: str
    description: Optional[str] = None
    severity: str
    status: str
    assignee_id: Optional[int] = None
    assignee_username: Optional[str] = None
    assignee_role: Optional[str] = None
    created_by_id: Optional[int] = None
    created_by_username: Optional[str] = None
    resolution_reason: Optional[str] = None
    dismissal_reason: Optional[str] = None
    occurrence_count: int = 1
    evaluation_history: List[Dict[str, Any]] = Field(default_factory=list)
    notes_count: int = 0
    notes: List[InvestigationNoteResponse] = Field(default_factory=list)
    first_seen_at: UtcDateTime
    last_seen_at: UtcDateTime
    created_at: UtcDateTime
    updated_at: UtcDateTime
    resolved_at: Optional[UtcDateTime] = None
    dismissed_at: Optional[UtcDateTime] = None


class AssigneeResponse(BaseModel):
    """User eligible for investigation assignment."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    full_name: Optional[str] = None
    role: str


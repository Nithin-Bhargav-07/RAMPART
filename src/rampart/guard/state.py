"""State model for RAMPART Guard Risk Assessment Engine.

Represents the mutable historical tracking state for a specific feature and experiment.
State is passed explicitly into evaluations and returned updated, maintaining a pure,
deterministic evaluation core without global mutable state.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from rampart.guard.models import GuardStatus, Recommendation


class GuardState(BaseModel):
    """Explicit state tracking consecutive breaches, recoveries and recommendation history."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    feature_name: str
    experiment_id: str

    last_window_key: str | None = None
    last_evaluated_at: datetime | None = None

    consecutive_breaches: int = Field(default=0, ge=0)
    consecutive_recoveries: int = Field(default=0, ge=0)

    current_status: GuardStatus = GuardStatus.INSUFFICIENT_EVIDENCE
    last_recommendation: Recommendation = Recommendation.INVESTIGATE
    last_recommendation_time: datetime | None = None

    def to_dict(self) -> dict[str, Any]:
        """Serialize state to a JSON-compatible dictionary for persistence."""
        return self.model_dump(mode="json")

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> GuardState:
        """Hydrate state from a dictionary."""
        return cls.model_validate(data)

    @classmethod
    def initialize(cls, feature_name: str, experiment_id: str) -> GuardState:
        """Create a clean initial state for an experiment."""
        return cls(feature_name=feature_name, experiment_id=experiment_id)


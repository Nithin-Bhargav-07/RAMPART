"""Environment safety classification and snapshot eligibility policies.

Separates structural completeness from provenance. Enforces that production
and staging environments strictly require verified live Flagsmith provenance,
while allowing complete synthetic fixtures in recognized non-production environments.
"""

from __future__ import annotations

from enum import Enum
from typing import Optional, Tuple

from app.integrations.flagsmith.models import SnapshotProvenance


class EnvironmentTier(str, Enum):
    PRODUCTION = "PRODUCTION"
    STAGING = "STAGING"
    DEVELOPMENT = "DEVELOPMENT"
    UNKNOWN = "UNKNOWN"


PRODUCTION_ENV_NAMES = {"production", "prod", "live"}
STAGING_ENV_NAMES = {"staging", "stage", "preprod", "pre-prod", "uat"}
NON_PRODUCTION_DEV_ENV_NAMES = {
    "development",
    "dev",
    "test",
    "testing",
    "local",
    "sandbox",
    "demo",
    "ephemeral",
    "ci",
}


def classify_environment(env_name: str) -> EnvironmentTier:
    """Classify an environment name into a standardized safety tier."""
    norm = (env_name or "").strip().lower()
    if norm in PRODUCTION_ENV_NAMES:
        return EnvironmentTier.PRODUCTION
    if norm in STAGING_ENV_NAMES:
        return EnvironmentTier.STAGING
    if norm in NON_PRODUCTION_DEV_ENV_NAMES:
        return EnvironmentTier.DEVELOPMENT
    return EnvironmentTier.UNKNOWN


def validate_snapshot_eligibility_for_environment(
    snapshot_provenance: str,
    is_complete: bool,
    environment_name: str,
    snapshot_id: Optional[str] = None,
) -> Tuple[bool, Optional[str]]:
    """Validate whether a configuration snapshot is eligible for a rollout in the target environment.

    Policy:
    - Incomplete snapshots are rejected for all environments.
    - Verified live Flagsmith snapshots (FLAGSMITH_LIVE) are eligible for all environments.
    - Production and staging strictly require verified live Flagsmith provenance.
    - Explicitly recognized development/testing environments allow complete synthetic snapshots.
    - Unknown environments reject synthetic snapshots conservatively.

    Returns:
        (is_eligible, failure_reason)
    """
    sid = f" '{snapshot_id}'" if snapshot_id else ""

    if not is_complete:
        return False, f"Snapshot{sid} is incomplete or contains unresolved configuration issues."

    tier = classify_environment(environment_name)
    is_live = snapshot_provenance == SnapshotProvenance.FLAGSMITH_LIVE.value

    if is_live:
        return True, None

    # Synthetic or unverified provenance
    if tier == EnvironmentTier.PRODUCTION:
        return False, (
            f"Production environments require a configuration snapshot with verified live Flagsmith provenance. "
            f"Snapshot{sid} has provenance '{snapshot_provenance}' (synthetic fixture) and cannot be used in production."
        )
    elif tier == EnvironmentTier.STAGING:
        return False, (
            f"Staging environments require a configuration snapshot with verified live Flagsmith provenance by default. "
            f"Snapshot{sid} has provenance '{snapshot_provenance}' (synthetic fixture) and cannot be used in staging."
        )
    elif tier == EnvironmentTier.DEVELOPMENT:
        return True, None
    else:
        return False, (
            f"Environment '{environment_name}' is not an explicitly recognized development or testing environment. "
            f"Synthetic snapshots are rejected for unverified environments; verified live Flagsmith provenance is required."
        )


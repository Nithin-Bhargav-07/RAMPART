"""Flagsmith Management API integration layer for RAMPART.

Read-only, secure discovery, normalization, and fingerprinting of Flagsmith configuration.
"""

from __future__ import annotations

from app.integrations.flagsmith.adapter import FlagsmithAdapter
from app.integrations.flagsmith.client import FlagsmithManagementClient
from app.integrations.flagsmith.config import FlagsmithIntegrationConfig
from app.integrations.flagsmith.exceptions import (
    FlagsmithAuthenticationError,
    FlagsmithConnectionError,
    FlagsmithIncompleteSnapshotError,
    FlagsmithIntegrationError,
    FlagsmithInvalidResponseError,
    FlagsmithNotFoundError,
    FlagsmithPaginationError,
    FlagsmithPermissionError,
    FlagsmithRateLimitError,
    FlagsmithServerError,
    FlagsmithSSRFError,
    FlagsmithTimeoutError,
)
from app.integrations.flagsmith.fingerprint import compute_configuration_fingerprint
from app.integrations.flagsmith.models import (
    ConnectionTestResult,
    FlagsmithConfigurationSnapshot,
    FlagsmithEnvironment,
    FlagsmithFeature,
    FlagsmithFeatureSegment,
    FlagsmithFeatureState,
    FlagsmithMultivariateAllocation,
    FlagsmithMultivariateOption,
    FlagsmithProject,
    FlagsmithSegment,
    FlagsmithSegmentCondition,
    FlagsmithSegmentRule,
    FlagsmithSnapshotCompleteness,
)
from app.integrations.flagsmith.normalizer import FlagsmithNormalizer

__all__ = [
    "FlagsmithIntegrationConfig",
    "FlagsmithManagementClient",
    "FlagsmithAdapter",
    "FlagsmithNormalizer",
    "compute_configuration_fingerprint",
    # Models
    "FlagsmithProject",
    "FlagsmithEnvironment",
    "FlagsmithFeature",
    "FlagsmithMultivariateOption",
    "FlagsmithMultivariateAllocation",
    "FlagsmithSegmentCondition",
    "FlagsmithSegmentRule",
    "FlagsmithSegment",
    "FlagsmithFeatureSegment",
    "FlagsmithFeatureState",
    "FlagsmithConfigurationSnapshot",
    "FlagsmithSnapshotCompleteness",
    "ConnectionTestResult",
    # Exceptions
    "FlagsmithIntegrationError",
    "FlagsmithAuthenticationError",
    "FlagsmithPermissionError",
    "FlagsmithNotFoundError",
    "FlagsmithRateLimitError",
    "FlagsmithServerError",
    "FlagsmithConnectionError",
    "FlagsmithTimeoutError",
    "FlagsmithSSRFError",
    "FlagsmithInvalidResponseError",
    "FlagsmithPaginationError",
    "FlagsmithIncompleteSnapshotError",
]


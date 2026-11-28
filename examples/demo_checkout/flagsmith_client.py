"""Flagsmith client adapter for RAMPART E2E demo checkout service.

Provides genuine Flagsmith SDK feature flag evaluations without synthetic fallbacks,
identity-name heuristics, query-parameter overrides, or fabricated Flag models.
"""

from __future__ import annotations

import logging
from typing import Any, Mapping

import flagsmith
from flagsmith.models import Flags

from examples.demo_checkout.config import (
    DEFAULT_FLAGSMITH_API_URL,
    get_flagsmith_environment_key,
)

logger = logging.getLogger("demo_checkout.flagsmith")


class DemoFlagsmithClient:
    """Flagsmith client adapter for the demo checkout service.

    Wraps the official Flagsmith Python SDK client to perform genuine identity evaluations.
    Strictly passes through Flagsmith evaluation results:
    - If the feature is disabled in Flagsmith, it returns enabled=False.
    - If the feature is standard (no variants), it returns variant=None.
    - If the feature is multivariate and assigned, it returns the authentic variant key.
    - Never fabricates Flag instances or alters enabled/variant states.
    """

    def __init__(
        self,
        environment_key: str | None = None,
        api_url: str | None = None,
        client: flagsmith.Flagsmith | Any | None = None,
    ) -> None:
        self.environment_key = environment_key or get_flagsmith_environment_key()
        self.api_url = api_url or DEFAULT_FLAGSMITH_API_URL

        if client is not None:
            self._client = client
        elif self.environment_key:
            try:
                self._client = flagsmith.Flagsmith(
                    environment_key=self.environment_key,
                    api_url=self.api_url,
                    request_timeout_seconds=5,
                )
                logger.info(
                    "Initialized live Flagsmith client for environment key: %s...",
                    self.environment_key[:6],
                )
            except Exception as exc:
                logger.warning(
                    "Could not initialize live Flagsmith client: %s",
                    exc,
                )
                self._client = None
        else:
            logger.info("No Flagsmith environment key found. Client unconfigured.")
            self._client = None

    @property
    def is_live(self) -> bool:
        """Whether a live Flagsmith client is configured and available."""
        return self._client is not None

    def get_identity_flags(
        self,
        identifier: str,
        traits: Mapping[str, Any] | None = None,
        *,
        transient: bool = True,
    ) -> Flags:
        """Evaluate identity flags using the genuine Flagsmith SDK.

        Passes through directly to the official SDK without synthetic modification.
        """
        if self._client is None:
            raise RuntimeError(
                "No Flagsmith client configured. Provide FLAGSMITH_ENVIRONMENT_KEY or a client instance."
            )

        # Delegate directly to the official Flagsmith SDK client
        return self._client.get_identity_flags(
            identifier,
            traits=dict(traits) if traits else None,
            transient=transient,
        )

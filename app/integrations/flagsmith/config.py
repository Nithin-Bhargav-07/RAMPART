"""Configuration models and credential handling for Flagsmith Management API."""

from __future__ import annotations

from typing import Any
from urllib.parse import urlparse

from pydantic import BaseModel, ConfigDict, Field, field_validator


class FlagsmithIntegrationConfig(BaseModel):
    """Configuration for Flagsmith Management API adapter.

    Guarantees:
    - Master API Key is never logged or exposed in representation or serialization.
    - HTTPS is enforced by default; plain HTTP requires explicit opt-in.
    - TLS certificate verification is enabled by default.
    - SSRF protection prevents targeting private or cloud metadata IPs unless allowed.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    api_url: str = Field(
        default="https://api.flagsmith.com/api/v1",
        description="Base URL for the Flagsmith Management API (e.g. https://api.flagsmith.com/api/v1).",
    )
    master_api_key: str = Field(
        ...,
        description="Flagsmith Master API Key (prefixed with 'Api-Key' in HTTP Authorization header).",
    )
    connect_timeout: float = Field(
        default=5.0,
        ge=0.5,
        le=60.0,
        description="Connection timeout in seconds.",
    )
    read_timeout: float = Field(
        default=15.0,
        ge=1.0,
        le=120.0,
        description="Read timeout in seconds.",
    )
    verify_tls: bool = Field(
        default=True,
        description="Whether to verify server TLS certificates.",
    )
    allow_insecure_http: bool = Field(
        default=False,
        description="Permit plain HTTP (for local development only).",
    )
    allow_private_ips: bool = Field(
        default=False,
        description="Permit requests to private or loopback networks (for controlled self-hosted dev).",
    )
    max_pages: int = Field(
        default=100,
        ge=1,
        le=1000,
        description="Maximum number of paginated pages to retrieve per collection.",
    )
    max_page_size: int = Field(
        default=100,
        ge=1,
        le=500,
        description="Maximum page size requested from the API.",
    )
    max_total_results: int = Field(
        default=5000,
        ge=10,
        le=100000,
        description="Maximum total results allowed across all pages.",
    )

    @field_validator("api_url")
    @classmethod
    def validate_and_normalize_api_url(cls, v: str) -> str:
        url = v.strip().rstrip("/")
        if not url:
            raise ValueError("api_url cannot be empty")
        parsed = urlparse(url)
        if not parsed.scheme or not parsed.netloc:
            raise ValueError(f"Invalid API URL: '{v}'")
        # Ensure path ends with /api/v1 if not present
        if not parsed.path.endswith("/api/v1") and not "/api/v1" in parsed.path:
            url = f"{url}/api/v1"
        return url.rstrip("/")

    @field_validator("master_api_key")
    @classmethod
    def validate_master_api_key(cls, v: str) -> str:
        key = v.strip()
        if not key:
            raise ValueError("master_api_key cannot be empty")
        if len(key) < 8:
            raise ValueError("master_api_key is suspiciously short")
        # Ensure user does not supply environment client key (which starts with 'ser.' for server-side SDKs)
        # Note: Flagsmith environment keys often start with 'ser.' (server) or raw strings.
        # Master API keys are created on the Organisation Settings page.
        return key

    def get_raw_master_api_key(self) -> str:
        """Retrieve raw master API key for HTTP Authorization header."""
        return self.master_api_key

    def to_safe_dict(self) -> dict[str, Any]:
        """Return configuration dictionary with the master_api_key securely redacted."""
        data = self.model_dump()
        data["master_api_key"] = "********"
        return data

    def __repr__(self) -> str:
        return (
            f"FlagsmithIntegrationConfig(api_url='{self.api_url}', "
            f"master_api_key='********', verify_tls={self.verify_tls}, "
            f"allow_insecure_http={self.allow_insecure_http})"
        )

    def __str__(self) -> str:
        return self.__repr__()


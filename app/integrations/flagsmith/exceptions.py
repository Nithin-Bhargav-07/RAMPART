"""Typed exceptions for Flagsmith Management API integration.

Guarantees:
- All exceptions inherit from RampartError.
- Exception messages and representations NEVER expose API keys, bearer tokens,
  passwords, or sensitive request headers.
- Safe for application logging and API error responses.
"""

from __future__ import annotations

from rampart.exceptions import RampartError


class FlagsmithIntegrationError(RampartError):
    """Base exception for all Flagsmith integration errors."""

    def __init__(self, message: str, *, status_code: int | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class FlagsmithAuthenticationError(FlagsmithIntegrationError):
    """Raised when authentication fails (HTTP 401).

    Indicates an invalid, expired, or missing Master API Key.
    """

    def __init__(self, message: str = "Flagsmith Management API authentication failed: invalid or unauthorized Master API key") -> None:
        super().__init__(message, status_code=401)


class FlagsmithPermissionError(FlagsmithIntegrationError):
    """Raised when the API key lacks necessary permissions (HTTP 403)."""

    def __init__(self, message: str = "Flagsmith Management API permission denied: insufficient privileges") -> None:
        super().__init__(message, status_code=403)


class FlagsmithNotFoundError(FlagsmithIntegrationError):
    """Raised when a requested project, environment, or feature does not exist (HTTP 404)."""

    def __init__(self, message: str = "Flagsmith resource not found") -> None:
        super().__init__(message, status_code=404)


class FlagsmithRateLimitError(FlagsmithIntegrationError):
    """Raised when the Flagsmith Management API rate limit is exceeded (HTTP 429)."""

    def __init__(self, message: str = "Flagsmith Management API rate limit exceeded") -> None:
        super().__init__(message, status_code=429)


class FlagsmithServerError(FlagsmithIntegrationError):
    """Raised when the Flagsmith server returns an internal error (HTTP 5xx)."""

    def __init__(self, message: str = "Flagsmith server encountered an internal error", *, status_code: int = 500) -> None:
        super().__init__(message, status_code=status_code)


class FlagsmithConnectionError(FlagsmithIntegrationError):
    """Raised when network connection, DNS resolution, or TLS handshake fails."""

    def __init__(self, message: str = "Failed to establish connection to Flagsmith API") -> None:
        super().__init__(message)


class FlagsmithTimeoutError(FlagsmithIntegrationError):
    """Raised when a connection or read timeout occurs."""

    def __init__(self, message: str = "Flagsmith API request timed out") -> None:
        super().__init__(message)


class FlagsmithSSRFError(FlagsmithIntegrationError):
    """Raised when a target URL violates Server-Side Request Forgery (SSRF) policy."""

    def __init__(self, message: str = "Target URL rejected by SSRF protection policy") -> None:
        super().__init__(message)


class FlagsmithInvalidResponseError(FlagsmithIntegrationError):
    """Raised when the Flagsmith API returns invalid JSON or an unexpected payload structure."""

    def __init__(self, message: str = "Flagsmith API returned an invalid or malformed response") -> None:
        super().__init__(message)


class FlagsmithPaginationError(FlagsmithIntegrationError):
    """Raised when pagination fails due to loops, invalid next-page URLs, or page limits."""

    def __init__(self, message: str = "Flagsmith API pagination error") -> None:
        super().__init__(message)


class FlagsmithIncompleteSnapshotError(FlagsmithIntegrationError):
    """Raised when discovery of required resources is incomplete or partial."""

    def __init__(self, message: str = "Flagsmith configuration snapshot is incomplete") -> None:
        super().__init__(message)


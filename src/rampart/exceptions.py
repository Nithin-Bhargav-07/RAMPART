"""RAMPART-specific exceptions.

All RAMPART exceptions chain the original SDK cause via ``__cause__`` and the
``.cause`` attribute. The exception string itself deliberately omits the SDK
message to prevent identity identifiers, API endpoints, and credential
fragments from reaching unredacted log sinks.

Security note
-------------
``__cause__`` and ``.cause`` MAY still contain sensitive information from the
Flagsmith SDK (e.g. the identity identifier embedded in a URL or error body).
They must only be accessed in a secure, field-level-redacted log sink. Do not
pass them to plain-text application loggers or error-reporting services without
redaction.
"""

from __future__ import annotations


class RampartError(Exception):
    """Base class for all RAMPART errors."""


class SanitizedSDKError(RampartError):
    """Sanitized placeholder for an underlying SDK exception.

    Used as ``__cause__`` on ``RampartEvaluationError`` to enable standard
    Python traceback chaining without exposing raw SDK exception messages
    (which may embed credentials, tokens, URLs, or identity identifiers).
    """

    def __init__(self, original_type_name: str) -> None:
        self.original_type_name = original_type_name
        super().__init__(
            f"{original_type_name} (details suppressed to prevent credential/PII leakage)"
        )


class RampartFeatureNotFoundError(RampartError):
    """Raised when the requested Flagsmith feature does not exist.

    Wraps ``flagsmith.exceptions.FlagsmithFeatureDoesNotExistError``.
    The original SDK exception is available via ``__cause__``.

    This can occur when:
    - The feature key has not been created in the Flagsmith environment.
    - No ``default_flag_handler`` is configured on the SDK client.
    """

    def __init__(self, feature_name: str) -> None:
        self.feature_name = feature_name
        super().__init__(
            f"Feature {feature_name!r} was not found in Flagsmith. "
            "Create the feature in your Flagsmith environment or configure "
            "a default_flag_handler on the SDK client."
        )


class RampartEvaluationError(RampartError):
    """Raised when the Flagsmith SDK raises an unexpected error during evaluation.

    Wraps any SDK exception that is not a missing-feature error (e.g. network
    failures, authentication errors, deserialization errors).

    Security:
    To prevent sensitive credentials, tokens, URLs, and identity identifiers
    from leaking through standard Python traceback formatters (which inspect
    ``__cause__``), ``__cause__`` is set to a ``SanitizedSDKError`` with the
    original traceback attached. The raw SDK exception is preserved in
    ``.cause`` for secure, field-level-redacted logging systems.
    """

    def __init__(self, feature_name: str, cause: Exception) -> None:
        self.feature_name = feature_name
        self.cause = cause
        cause_type_name = type(cause).__name__
        super().__init__(
            f"SDK error evaluating feature {feature_name!r}: "
            f"{cause_type_name} "
            "(SDK exception details suppressed — inspect .cause only in a "
            "secure, redacted log sink)"
        )
        sanitized = SanitizedSDKError(cause_type_name)
        sanitized.__traceback__ = getattr(cause, "__traceback__", None)
        self.__cause__ = sanitized


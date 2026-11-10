"""Exception hierarchy for RAMPART Chronicle.

All exceptions inherit from RampartError. Raw database credentials, connection strings,
and sensitive payload fragments are never included in exception messages.
"""

from __future__ import annotations

from rampart.exceptions import RampartError


class ChronicleError(RampartError):
    """Base exception for all Chronicle operations."""


class ChronicleSecurityError(ChronicleError):
    """Raised when an event payload contains sensitive data (PII, tokens, secrets, or URLs)."""


class ChronicleIntegrityError(ChronicleError):
    """Raised when an event's hash, payload hash, or chain link fails integrity verification."""


class ChronicleConflictError(ChronicleError):
    """Raised when an event ID or stream sequence conflicts with an existing record."""


class ChronicleValidationError(ChronicleError):
    """Raised when an event envelope or query parameters are invalid."""


class ChronicleStorageError(ChronicleError):
    """Raised when a database storage or transaction operation fails.

    Database connection strings, raw credentials, and internal table structures
    are suppressed to prevent information leakage.
    """

    def __init__(self, message: str, original_cause: Exception | None = None) -> None:
        self.original_cause = original_cause
        cause_type = type(original_cause).__name__ if original_cause else "None"
        sanitized_msg = f"{message} (Underlying database cause: {cause_type})"
        super().__init__(sanitized_msg)


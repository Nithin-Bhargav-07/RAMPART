"""Typed service-layer errors used to produce safe API responses.

These exceptions deliberately carry operator-safe messages. Raw exception
details are logged server-side and never returned to clients.
"""

from __future__ import annotations


class ServiceError(RuntimeError):
    """Base class for expected service-layer failures."""


class RolloutNotFoundError(ServiceError):
    """Raised when a requested rollout does not exist."""


class InvalidObservationWindowError(ServiceError):
    """Raised when a Guard observation window is invalid."""


class PrometheusNotConfiguredError(ServiceError):
    """Raised when Guard cannot run because Prometheus is not connected."""


class ChronicleWriteError(ServiceError):
    """Raised when evidence could not be written to the Chronicle journal.

    Callers must treat this as a hard failure: an operation that changes
    rollout state must not report success when its audit evidence is missing.
    """

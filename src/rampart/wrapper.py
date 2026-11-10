"""RAMPART wrapper around the Flagsmith Python SDK.

Calls the official SDK, classifies the result into an immutable
EvaluationSnapshot, stores it in the current execution context, and returns
it to the caller.

MVP scope
---------
- Remote evaluation only (local evaluation deferred).
- FastAPI / Starlette (ASGI) target — ASGI request tasks get their own
  context, so ContextVar isolation is automatic per request. Explicit reset in
  middleware is still recommended to guard against ASGI edge cases.
- WSGI callers (not the MVP target) MUST invoke clear_evaluations() at the
  start of each request to prevent cross-request state leakage on reused
  threads.
- Middleware integration is deferred; context storage is part of the snapshot
  component, not the middleware component.

Security
--------
- ``identity`` is passed to the SDK and is never stored in the snapshot,
  never logged by RAMPART, and never used as a metric label.
- ``traits`` are passed to the SDK for segment evaluation only and are not
  stored or logged by RAMPART.
"""

from __future__ import annotations

import contextvars
import logging
import threading
from typing import Mapping

from flagsmith import Flagsmith
from flagsmith.exceptions import FlagsmithFeatureDoesNotExistError

from rampart.exceptions import RampartEvaluationError, RampartFeatureNotFoundError
from rampart.snapshot import (
    EVALUATION_SOURCE_REMOTE,
    EvaluationSnapshot,
    classify_flag,
)

logger = logging.getLogger(__name__)


class EvaluationCollector:
    """Thread-safe, request-scoped collector for evaluation snapshots.

    Guarantees:
    - Thread-safe append via internal mutex lock.
    - Safe execution across async coroutines and AnyIO threadpool worker threads.
    - Explicit lifecycle: active -> finalized.
    - Immutable snapshot retrieval via tuple copies.
    - Rejection of late mutations once finalized.
    """

    def __init__(self) -> None:
        self._snapshots: list[EvaluationSnapshot] = []
        self._lock = threading.Lock()
        self._finalized = False

    def record(self, snapshot: EvaluationSnapshot) -> None:
        """Record an evaluation snapshot.

        Raises
        ------
        RuntimeError
            If the collector has already been finalized.
        """
        with self._lock:
            if self._finalized:
                raise RuntimeError(
                    "Cannot record evaluation: evaluation collector has been finalized."
                )
            self._snapshots.append(snapshot)

    def get_snapshots(self) -> tuple[EvaluationSnapshot, ...]:
        """Return an immutable tuple of currently recorded snapshots."""
        with self._lock:
            return tuple(self._snapshots)

    def finalize(self) -> tuple[EvaluationSnapshot, ...]:
        """Finalize the collector and return the final immutable snapshot tuple.

        Subsequent calls to record() will raise RuntimeError.
        """
        with self._lock:
            self._finalized = True
            return tuple(self._snapshots)

    @property
    def is_finalized(self) -> bool:
        """Whether this collector has been finalized."""
        with self._lock:
            return self._finalized


# ── Request-local storage ───────────────────────────────────────────────────
# Holds the active EvaluationCollector for the current request/execution context.
_current_collector: contextvars.ContextVar[EvaluationCollector | None] = (
    contextvars.ContextVar("rampart_collector", default=None)
)

# Backwards compatibility alias
_current_evaluations = _current_collector


def evaluate(
    client: Flagsmith,
    *,
    feature_name: str,
    identity: str,
    allowed_variants: frozenset[str],
    traits: Mapping[str, str | int | float | bool] | None = None,
) -> EvaluationSnapshot:
    """Evaluate a Flagsmith flag and return an immutable EvaluationSnapshot.

    Calls ``client.get_identity_flags(identity, traits, transient=True)`` and
    ``flags.get_flag(feature_name)``. Classifies the result using the
    four-state vocabulary defined in ``snapshot.VariantState`` and stores the
    snapshot in the current execution context.

    ``identity`` is used only for the SDK evaluation call. It is not stored
    in the snapshot, not logged by RAMPART, and not used as a metric label.

    ``traits`` are passed to the SDK for segment evaluation only. They are not
    stored in the snapshot or logged by RAMPART.

    Parameters
    ----------
    client:
        Configured ``Flagsmith`` instance. Must use remote evaluation for MVP.
    feature_name:
        The Flagsmith feature key to evaluate.
    identity:
        SDK identity identifier used for evaluation. Not stored in the result.
    allowed_variants:
        Frozenset of valid variant keys for this experiment. SDK-returned
        variants not in this set are recorded as ``"unrecognised"``.
    traits:
        Optional identity traits for SDK segment evaluation. Not stored.

    Returns
    -------
    EvaluationSnapshot
        Immutable snapshot. Also appended to the current execution context
        for later retrieval by middleware.

    Raises
    ------
    RampartFeatureNotFoundError
        When the feature does not exist in Flagsmith and no
        ``default_flag_handler`` is configured on the client.
        The original ``FlagsmithFeatureDoesNotExistError`` is available
        via ``__cause__``.
    RampartEvaluationError
        When the SDK raises any other exception (network error, auth failure,
        deserialization error, etc.). The original exception is available via
        ``__cause__`` and ``RampartEvaluationError.cause``.
    """
    try:
        flags = client.get_identity_flags(
            identity,
            traits=dict(traits) if traits else {},
            transient=True,
        )
        flag = flags.get_flag(feature_name)
    except FlagsmithFeatureDoesNotExistError as exc:
        logger.warning(
            "RAMPART: feature %r not found in Flagsmith. "
            "Add the feature to your environment or configure a "
            "default_flag_handler on the SDK client.",
            feature_name,
        )
        raise RampartFeatureNotFoundError(feature_name) from exc
    except Exception as exc:
        # Log only the feature name and SDK exception type. The raw exception
        # message is intentionally omitted: Flagsmith SDK errors can embed
        # identity identifiers, API endpoint URLs, or credential fragments.
        # The full SDK exception is available via __cause__ and .cause for
        # structured log sinks that apply field-level redaction.
        logger.error(
            "RAMPART: SDK error evaluating feature %r: %s "
            "(SDK exception details suppressed — inspect .cause only in "
            "a secure, redacted log sink)",
            feature_name,
            type(exc).__name__,
        )
        raise RampartEvaluationError(feature_name, exc)

    snapshot = classify_flag(
        flag,
        feature_name=feature_name,
        allowed_variants=allowed_variants,
        evaluation_source=EVALUATION_SOURCE_REMOTE,
    )

    collector = _current_collector.get()
    if collector is None:
        collector = EvaluationCollector()
        _current_collector.set(collector)
    collector.record(snapshot)

    logger.debug(
        "RAMPART: evaluated feature=%r state=%s variant_label=%r experiment_id=%r",
        snapshot.feature_name,
        snapshot.state.value,
        snapshot.variant_label,
        snapshot.experiment_id,
    )

    return snapshot


def get_current_collector() -> EvaluationCollector | None:
    """Return the active EvaluationCollector in the current execution context, if any."""
    return _current_collector.get()


def get_current_evaluations() -> tuple[EvaluationSnapshot, ...]:
    """Return the snapshots recorded in the current execution context.

    Returns an empty tuple when called outside any evaluation context or
    when no evaluations have been recorded.
    """
    collector = _current_collector.get()
    if collector is None:
        return ()
    return collector.get_snapshots()


def clear_evaluations() -> contextvars.Token[EvaluationCollector | None]:
    """Reset the evaluation context with a new active EvaluationCollector.

    Should be called at the start of each request (or managed by middleware)
    to establish request-level isolation across async tasks and worker threads.

    Returns
    -------
    contextvars.Token
        The ContextVar token returned by ``ContextVar.set()``. Usable with
        ``_current_collector.reset(token)`` to restore the pre-call state.
    """
    collector = EvaluationCollector()
    return _current_collector.set(collector)



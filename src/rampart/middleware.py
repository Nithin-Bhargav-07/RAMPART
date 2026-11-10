"""RAMPART ASGI Middleware for FastAPI / Starlette applications.

Provides request lifecycle management for variant-aware feature flag evaluations.

Key guarantees
--------------
1. Request isolation:
   Every HTTP request receives an empty, isolated evaluation context via
   ``clear_evaluations()`` at the start of the request, backed by a thread-safe
   ``EvaluationCollector``.
2. Context cleanup:
   The original ContextVar state is restored in a ``finally`` block on all
   exit paths (success, application exception, cancellation).
3. Retrieval & Storage:
   Evaluation snapshots recorded during the request are retrieved, finalized
   (preventing late mutations), and attached to ASGI
   ``scope["state"]["rampart_evaluations"]`` (accessible via
   ``request.state.rampart_evaluations``).
4. Safe error handling:
   ``RampartEvaluationError`` is intercepted before response headers are sent
   and converted to a safe HTTP 500 response (JSON or content-negotiated plain
   text, customizable via ``error_response_factory``) without exposing raw SDK
   exception messages or tokens.
5. Streaming error safety:
   If an evaluation failure occurs after response headers have started
   (mid-stream), the exception is re-raised so the ASGI server aborts the
   connection rather than silently swallowing the error.
6. Application exception preservation:
   Normal application exceptions are preserved and propagated without being
   swallowed or converted to unrelated responses.
7. Callback safety:
   ``on_evaluations`` supports both synchronous and asynchronous callbacks,
   safely awaiting coroutines and catching callback exceptions without failing
   the request.
8. Cancellation telemetry:
   Evaluations performed before request cancellation (``asyncio.CancelledError``)
   are captured and delivered to ``on_evaluations`` within a bounded timeout.
9. Background task isolation:
   ``clean_evaluation_context`` is provided to give background tasks an
   isolated evaluation context.
"""

from __future__ import annotations

import asyncio
import inspect
import logging
import time
from typing import TYPE_CHECKING, Any, Awaitable, Callable, MutableMapping, Union

from rampart.exceptions import RampartEvaluationError
from rampart.snapshot import EvaluationSnapshot
from rampart.wrapper import (
    _current_collector,
    clear_evaluations,
    get_current_collector,
    get_current_evaluations,
)

if TYPE_CHECKING:
    from rampart.metrics import RampartMetrics

logger = logging.getLogger(__name__)

# ASGI 3.0 type definitions
Scope = MutableMapping[str, Any]
Receive = Callable[[], Awaitable[MutableMapping[str, Any]]]
Send = Callable[[MutableMapping[str, Any]], Awaitable[None]]
ASGIApp = Callable[[Scope, Receive, Send], Awaitable[None]]
EvaluationsCallback = Callable[
    [tuple[EvaluationSnapshot, ...], Scope],
    Union[None, Awaitable[None]],
]
ErrorResponseFactory = Callable[
    [Scope, RampartEvaluationError],
    tuple[int, list[tuple[bytes, bytes]], bytes],
]


def default_error_response(
    scope: Scope,
    exc: RampartEvaluationError,
) -> tuple[int, list[tuple[bytes, bytes]], bytes]:
    """Default safe error response factory.

    Returns HTTP 500 with a safe payload. Inspects the client's ``Accept``
    header:
    - If ``text/plain`` is explicitly requested (and not ``application/json``),
      returns plain text ``b"Internal Server Error"``.
    - Otherwise (default / ``application/json`` / ``*/*``), returns JSON:
      ``b'{"error":"internal_server_error","message":"Feature evaluation failed"}'``.

    SDK error details, credentials, and identity identifiers are never exposed.
    """
    headers_raw = dict(scope.get("headers", []))
    accept = headers_raw.get(b"accept", b"").decode("latin-1", errors="replace").lower()

    if "text/plain" in accept and "application/json" not in accept:
        body = b"Internal Server Error"
        headers = [
            (b"content-type", b"text/plain; charset=utf-8"),
            (b"content-length", str(len(body)).encode("ascii")),
        ]
        return 500, headers, body

    body = b'{"error":"internal_server_error","message":"Feature evaluation failed"}'
    headers = [
        (b"content-type", b"application/json"),
        (b"content-length", str(len(body)).encode("ascii")),
    ]
    return 500, headers, body


class RampartMiddleware:
    """ASGI-compatible middleware for FastAPI and Starlette.

    Manages request-local evaluation lifecycle and isolates evaluation state
    between concurrent and sequential HTTP requests across async coroutines and
    sync threadpool workers.

    Parameters
    ----------
    app:
        The ASGI application to wrap.
    on_evaluations:
        Optional callback invoked with ``(snapshots, scope)`` after request
        processing completes, fails, or is cancelled. May be synchronous or
        asynchronous.
    error_response_factory:
        Optional callable producing ``(status_code, headers, body_bytes)`` for
        unhandled ``RampartEvaluationError`` occurring before response headers
        are sent. Defaults to ``default_error_response``.
    cancellation_timeout:
        Timeout in seconds for awaiting ``on_evaluations`` during request
        cancellation. Defaults to 1.0s.
    """

    def __init__(
        self,
        app: ASGIApp,
        *,
        on_evaluations: EvaluationsCallback | None = None,
        error_response_factory: ErrorResponseFactory | None = None,
        cancellation_timeout: float = 1.0,
        metrics: RampartMetrics | None = None,
    ) -> None:
        self.app = app
        self.on_evaluations = on_evaluations
        self.error_response_factory = error_response_factory or default_error_response
        self.cancellation_timeout = cancellation_timeout
        self.metrics = metrics

    async def _invoke_on_evaluations(
        self, evaluations: tuple[EvaluationSnapshot, ...], scope: Scope
    ) -> None:
        """Safely invoke on_evaluations callback (sync or async)."""
        if self.on_evaluations is None:
            return
        try:
            result = self.on_evaluations(evaluations, scope)
            if inspect.isawaitable(result):
                await result
        except Exception:
            logger.warning(
                "RAMPART: exception in on_evaluations callback",
                exc_info=True,
            )

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """Process an ASGI connection."""
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        start_time = time.perf_counter()
        token = clear_evaluations()
        collector = get_current_collector()
        response_started = False
        status_code: int | None = None
        evaluations: tuple[EvaluationSnapshot, ...] = ()

        def _finalize_state(current_status: int | None) -> tuple[EvaluationSnapshot, ...]:
            nonlocal evaluations
            if collector is not None and not collector.is_finalized:
                evaluations = collector.finalize()
            else:
                evaluations = get_current_evaluations()

            duration = time.perf_counter() - start_time
            state = scope.setdefault("state", {})
            state["rampart_evaluations"] = evaluations
            state["rampart_status_code"] = current_status
            state["rampart_duration_seconds"] = duration

            if self.metrics is not None:
                try:
                    self.metrics.record_request(
                        evaluations,
                        scope,
                        current_status,
                        duration,
                    )
                except Exception:
                    logger.warning(
                        "RAMPART: exception recording Prometheus metrics",
                        exc_info=True,
                    )

            return evaluations

        async def wrapped_send(message: MutableMapping[str, Any]) -> None:
            nonlocal response_started, status_code
            if message["type"] == "http.response.start":
                response_started = True
                status_code = message.get("status")
            await send(message)

        try:
            try:
                await self.app(scope, receive, wrapped_send)
            except RampartEvaluationError as exc:
                if response_started:
                    # Headers already committed (mid-stream). Re-raise to abort stream.
                    logger.error(
                        "RAMPART: SDK evaluation error occurred mid-stream for feature %r: %s "
                        "(re-raising to abort connection)",
                        exc.feature_name,
                        type(exc.cause).__name__ if exc.cause else type(exc).__name__,
                    )
                    _finalize_state(500)
                    raise

                status_code = 500
                logger.error(
                    "RAMPART: SDK evaluation error in request for feature %r: %s "
                    "(SDK exception details suppressed — inspect .cause only in a secure, redacted log sink)",
                    exc.feature_name,
                    type(exc.cause).__name__ if exc.cause else type(exc).__name__,
                )
                status, headers, body = self.error_response_factory(scope, exc)
                status_code = status
                response_started = True
                await send({
                    "type": "http.response.start",
                    "status": status,
                    "headers": headers,
                })
                await send({
                    "type": "http.response.body",
                    "body": body,
                    "more_body": False,
                })
            except asyncio.CancelledError:
                evals = _finalize_state(status_code)
                if self.on_evaluations is not None:
                    try:
                        await asyncio.wait_for(
                            self._invoke_on_evaluations(evals, scope),
                            timeout=self.cancellation_timeout,
                        )
                    except Exception:
                        logger.warning(
                            "RAMPART: exception or timeout in on_evaluations callback during cancellation",
                            exc_info=True,
                        )
                raise
            except Exception:
                # Normal application exceptions must NOT be swallowed.
                evals = _finalize_state(status_code)
                await self._invoke_on_evaluations(evals, scope)
                raise

            evals = _finalize_state(status_code)
            await self._invoke_on_evaluations(evals, scope)
        finally:
            if collector is not None and not collector.is_finalized:
                collector.finalize()
            _current_collector.reset(token)


class clean_evaluation_context:
    """Context manager providing an empty, isolated evaluation context.

    Can be used both synchronously and asynchronously:

    .. code-block:: python

        # Synchronous background task
        def sync_worker():
            with clean_evaluation_context():
                evaluate(...)

        # Asynchronous background task
        async def async_worker():
            async with clean_evaluation_context():
                evaluate(...)

    Background tasks in FastAPI (``fastapi.BackgroundTasks``) or spawned via
    ``asyncio.create_task()`` inherit the parent task's context at creation
    time. Wrapping background work in ``clean_evaluation_context()`` ensures:
    1. Background operations start with a clean evaluation slate.
    2. Background evaluations do not leak into subsequent calls.
    3. The prior ContextVar state is restored on exit.
    """

    def __enter__(self) -> clean_evaluation_context:
        self.token = clear_evaluations()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: Any,
    ) -> None:
        collector = get_current_collector()
        if collector is not None and not collector.is_finalized:
            collector.finalize()
        _current_collector.reset(self.token)

    async def __aenter__(self) -> clean_evaluation_context:
        return self.__enter__()

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: Any,
    ) -> None:
        self.__exit__(exc_type, exc_val, exc_tb)


def get_request_evaluations(request_or_scope: Any) -> tuple[EvaluationSnapshot, ...]:
    """Retrieve evaluation snapshots recorded during a request.

    Accepts a Starlette / FastAPI ``Request`` object or a raw ASGI ``scope``
    dictionary.

    If called after request processing (e.g. in middleware or telemetry hooks),
    retrieves snapshots attached to request state. If called during request
    handling (e.g. inside an endpoint handler), falls back to the current
    request context's evaluations.

    Returns an empty tuple if called outside an instrumented request or if no
    evaluations were performed.
    """
    if hasattr(request_or_scope, "state"):
        evals = getattr(request_or_scope.state, "rampart_evaluations", None)
        if evals is not None:
            return evals
    if isinstance(request_or_scope, dict):
        state = request_or_scope.get("state", {})
        if isinstance(state, dict) and "rampart_evaluations" in state:
            return state["rampart_evaluations"]
    return get_current_evaluations()

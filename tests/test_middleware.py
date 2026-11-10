"""Tests for RAMPART ASGI Middleware (Component 2 — Stage 1).

Covers:
- Normal request with feature evaluation.
- Request with no evaluation.
- Concurrent requests with different variants (isolation verification).
- Application exception preservation.
- Flagsmith evaluation error containing fake sensitive data (PII safety).
- Request cancellation (ensuring cleanup via finally).
- Context cleanup after every request.
- Sequential requests reusing the same application process.
- Background task isolation with clean_evaluation_context.
- Helper functions and non-HTTP ASGI scope pass-through.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any
from unittest.mock import MagicMock

import httpx
import pytest
from fastapi import BackgroundTasks, FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.responses import StreamingResponse
from starlette.testclient import TestClient

from rampart.exceptions import RampartEvaluationError
from rampart.middleware import (
    RampartMiddleware,
    clean_evaluation_context,
    get_request_evaluations,
)
from rampart.snapshot import EvaluationSnapshot
from rampart.wrapper import (
    clear_evaluations,
    evaluate,
    get_current_collector,
    get_current_evaluations,
)
from tests.helpers import (
    ALLOWED_VARIANTS,
    FEATURE_NAME,
    IDENTITY,
    make_flag,
)
from tests.test_security import (
    _FAKE_API_TOKEN,
    _FAKE_API_URL,
    _FAKE_IDENTITY_EMAIL,
    _client_raising_pii_sdk_error,
)


# ── Helpers ───────────────────────────────────────────────────────────────────

def _make_client_with_flag(variant: str | None = "treatment_a", enabled: bool = True) -> MagicMock:
    """Mock Flagsmith client returning a Flag with the requested variant."""
    client = MagicMock()
    flags_mock = MagicMock()
    flags_mock.get_flag.return_value = make_flag(enabled=enabled, variant=variant)
    client.get_identity_flags.return_value = flags_mock
    return client


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture(autouse=True)
def ensure_context_clean() -> None:
    """Ensure context is clean before and after every test."""
    clear_evaluations()
    yield
    clear_evaluations()


# ── Tests ─────────────────────────────────────────────────────────────────────

class TestMiddlewareFoundation:
    """Basic request lifecycle tests for RampartMiddleware."""

    def test_request_with_one_evaluation(self) -> None:
        """A normal request evaluating a single feature should record one snapshot."""
        app = FastAPI()
        recorded_evals: list[tuple[EvaluationSnapshot, ...]] = []
        app.add_middleware(
            RampartMiddleware,
            on_evaluations=lambda evals, scope: recorded_evals.append(evals),
        )
        client_mock = _make_client_with_flag(variant="treatment_a")

        @app.get("/checkout")
        def checkout(request: Request):
            snap = evaluate(
                client_mock,
                feature_name=FEATURE_NAME,
                identity=IDENTITY,
                allowed_variants=ALLOWED_VARIANTS,
            )
            # Within request handler, evaluations should be retrievable
            current = get_current_evaluations()
            assert len(current) == 1
            assert current[0].variant_label == "treatment_a"
            return {"status": "ok", "variant": snap.variant_label}

        client = TestClient(app)
        res = client.get("/checkout")
        assert res.status_code == 200
        assert res.json() == {"status": "ok", "variant": "treatment_a"}

        # Middleware must have captured the evaluation on request completion
        assert len(recorded_evals) == 1
        assert len(recorded_evals[0]) == 1
        assert recorded_evals[0][0].variant_label == "treatment_a"

        # Outside the request, context must be empty
        assert get_current_evaluations() == ()

    def test_sync_endpoint_evaluations_captured_by_middleware(self) -> None:
        """Evaluations in synchronous 'def' endpoints executed in AnyIO worker threads

        must be captured by middleware and request state (Fix C.1 / L.2).
        """
        app = FastAPI()
        recorded_evals: list[tuple[EvaluationSnapshot, ...]] = []
        app.add_middleware(
            RampartMiddleware,
            on_evaluations=lambda evals, scope: recorded_evals.append(evals),
        )
        client_mock = _make_client_with_flag(variant="treatment_b")

        @app.get("/sync_endpoint")
        def sync_endpoint(request: Request):
            snap = evaluate(
                client_mock,
                feature_name=FEATURE_NAME,
                identity=IDENTITY,
                allowed_variants=ALLOWED_VARIANTS,
            )
            return {"variant": snap.variant_label}

        client = TestClient(app)
        res = client.get("/sync_endpoint")
        assert res.status_code == 200
        assert res.json() == {"variant": "treatment_b"}

        assert len(recorded_evals) == 1
        assert len(recorded_evals[0]) == 1
        assert recorded_evals[0][0].variant_label == "treatment_b"

    def test_request_with_no_evaluation(self) -> None:
        """A request that does not evaluate any flags works normally with empty evaluations."""
        app = FastAPI()
        recorded_evals: list[tuple[EvaluationSnapshot, ...]] = []

        app.add_middleware(
            RampartMiddleware,
            on_evaluations=lambda evals, scope: recorded_evals.append(evals),
        )

        @app.get("/health")
        def health(request: Request):
            return {"status": "healthy"}

        client = TestClient(app)
        res = client.get("/health")
        assert res.status_code == 200
        assert res.json() == {"status": "healthy"}

        # Evaluations recorded for this request must be empty tuple
        assert len(recorded_evals) == 1
        assert recorded_evals[0] == ()
        assert get_current_evaluations() == ()

    def test_request_evaluations_attached_to_request_state(self) -> None:
        """Snapshots must be accessible via request.state.rampart_evaluations."""
        app = FastAPI()
        app.add_middleware(RampartMiddleware)
        client_mock = _make_client_with_flag(variant="treatment_b")

        @app.get("/info")
        def info(request: Request):
            evaluate(
                client_mock,
                feature_name=FEATURE_NAME,
                identity=IDENTITY,
                allowed_variants=ALLOWED_VARIANTS,
            )
            # Read from request.state directly and via helper
            evals_via_helper = get_request_evaluations(request)
            return {"count": len(evals_via_helper)}

        client = TestClient(app)
        res = client.get("/info")
        assert res.status_code == 200
        assert res.json() == {"count": 1}

    def test_sequential_requests_do_not_contaminate_each_other(self) -> None:
        """Sequential requests on the same process must each have an isolated context."""
        app = FastAPI()
        app.add_middleware(RampartMiddleware)
        client_mock = _make_client_with_flag(variant="treatment_a")

        eval_counts: list[int] = []

        @app.get("/item")
        def get_item(eval_flag: bool = False):
            if eval_flag:
                evaluate(
                    client_mock,
                    feature_name=FEATURE_NAME,
                    identity=IDENTITY,
                    allowed_variants=ALLOWED_VARIANTS,
                )
            count = len(get_current_evaluations())
            eval_counts.append(count)
            return {"count": count}

        client = TestClient(app)

        # Request 1: evaluates flag
        res1 = client.get("/item?eval_flag=true")
        assert res1.status_code == 200

        # Request 2: does NOT evaluate flag (must see 0 evaluations, not 1 from req 1)
        res2 = client.get("/item?eval_flag=false")
        assert res2.status_code == 200

        # Request 3: evaluates flag again (must see 1 evaluation, not 2)
        res3 = client.get("/item?eval_flag=true")
        assert res3.status_code == 200

        assert eval_counts == [1, 0, 1]
        assert get_current_evaluations() == ()


class TestConcurrentRequests:
    """Concurrency and context isolation tests."""

    def test_concurrent_requests_with_different_variants(self) -> None:
        """Concurrent async requests must not bleed variants into one another."""
        app = FastAPI()
        app.add_middleware(RampartMiddleware)

        client_a = _make_client_with_flag(variant="treatment_a")
        client_b = _make_client_with_flag(variant="treatment_b")

        @app.get("/variant_a")
        async def route_a():
            evaluate(
                client_a,
                feature_name=FEATURE_NAME,
                identity="user_a",
                allowed_variants=ALLOWED_VARIANTS,
            )
            # Sleep to allow route_b to interleave in the event loop
            await asyncio.sleep(0.04)
            return {"variants": [s.variant_label for s in get_current_evaluations()]}

        @app.get("/variant_b")
        async def route_b():
            evaluate(
                client_b,
                feature_name=FEATURE_NAME,
                identity="user_b",
                allowed_variants=ALLOWED_VARIANTS,
            )
            await asyncio.sleep(0.02)
            return {"variants": [s.variant_label for s in get_current_evaluations()]}

        async def _run() -> None:
            transport = httpx.ASGITransport(app=app)
            async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
                res_a, res_b = await asyncio.gather(
                    client.get("/variant_a"),
                    client.get("/variant_b"),
                )

            assert res_a.status_code == 200
            assert res_b.status_code == 200
            assert res_a.json() == {"variants": ["treatment_a"]}
            assert res_b.json() == {"variants": ["treatment_b"]}

        asyncio.run(_run())

        # Outside context must remain clean
        assert get_current_evaluations() == ()


class TestExceptionSafetyAndPreservation:
    """Exception handling and PII protection tests."""

    def test_application_exception_preserved(self) -> None:
        """Normal application exceptions must not be swallowed by middleware."""
        app = FastAPI()
        app.add_middleware(RampartMiddleware)
        client_mock = _make_client_with_flag(variant="treatment_a")

        @app.get("/app_crash")
        def app_crash():
            evaluate(
                client_mock,
                feature_name=FEATURE_NAME,
                identity=IDENTITY,
                allowed_variants=ALLOWED_VARIANTS,
            )
            raise RuntimeError("Database connection lost")

        client = TestClient(app, raise_server_exceptions=False)
        res = client.get("/app_crash")
        assert res.status_code == 500

        # ContextVar must be cleaned up in finally despite the exception
        assert get_current_evaluations() == ()

    def test_application_custom_exception_handler_preserved(self) -> None:
        """Custom exception handlers registered on FastAPI must work normally."""
        app = FastAPI()
        app.add_middleware(RampartMiddleware)

        @app.exception_handler(ValueError)
        async def handle_value_error(request: Request, exc: ValueError):
            return JSONResponse({"error": "invalid_input", "detail": str(exc)}, status_code=400)

        @app.get("/validate")
        def validate():
            raise ValueError("item_id must be positive")

        client = TestClient(app)
        res = client.get("/validate")
        assert res.status_code == 400
        assert res.json() == {"error": "invalid_input", "detail": "item_id must be positive"}
        assert get_current_evaluations() == ()

    def test_rampart_evaluation_error_handled_safely_without_pii(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        """RampartEvaluationError with fake sensitive data must not leak into logs or responses."""
        app = FastAPI()
        app.add_middleware(RampartMiddleware)
        bad_client = _client_raising_pii_sdk_error()

        @app.get("/flaky_feature")
        def flaky_feature():
            evaluate(
                bad_client,
                feature_name=FEATURE_NAME,
                identity=IDENTITY,
                allowed_variants=ALLOWED_VARIANTS,
            )
            return {"status": "unreachable"}

        with caplog.at_level(logging.DEBUG, logger="rampart"):
            client = TestClient(app)
            res = client.get("/flaky_feature")

        # Must return standard HTTP 500 JSON without leaking details in body
        assert res.status_code == 500
        assert res.json() == {
            "error": "internal_server_error",
            "message": "Feature evaluation failed",
        }
        assert _FAKE_IDENTITY_EMAIL not in res.text
        assert _FAKE_API_TOKEN not in res.text

        # Middleware log output must NOT contain fake email, token, or API URL
        log_text = caplog.text
        assert _FAKE_IDENTITY_EMAIL not in log_text, f"Email found in log: {log_text!r}"
        assert _FAKE_API_TOKEN not in log_text, f"API token found in log: {log_text!r}"
        assert _FAKE_API_URL not in log_text, f"API URL found in log: {log_text!r}"

        # Must log safe diagnostic explanation
        assert "SDK evaluation error in request for feature" in log_text
        assert FEATURE_NAME in log_text
        assert "suppressed" in log_text.lower()

        # Context must be cleaned up
        assert get_current_evaluations() == ()

    def test_rampart_evaluation_error_plain_text_negotiation(self) -> None:
        """When client requests text/plain, default error response provides plain text."""
        app = FastAPI()
        app.add_middleware(RampartMiddleware)
        bad_client = _client_raising_pii_sdk_error()

        @app.get("/flaky_text")
        def flaky_text():
            evaluate(
                bad_client,
                feature_name=FEATURE_NAME,
                identity=IDENTITY,
                allowed_variants=ALLOWED_VARIANTS,
            )
            return {"status": "unreachable"}

        client = TestClient(app)
        res = client.get("/flaky_text", headers={"Accept": "text/plain"})
        assert res.status_code == 500
        assert res.text == "Internal Server Error"
        assert res.headers["content-type"].startswith("text/plain")

    def test_custom_error_response_factory(self) -> None:
        """Applications can configure a custom error response factory (Fix H.2)."""
        def custom_factory(scope: Any, exc: RampartEvaluationError):
            body = b'{"custom_code":"EVAL_ERROR","safe_msg":"Feature flag check failed"}'
            headers = [
                (b"content-type", b"application/json"),
                (b"x-custom-guard", b"active"),
            ]
            return 503, headers, body

        app = FastAPI()
        app.add_middleware(RampartMiddleware, error_response_factory=custom_factory)
        bad_client = _client_raising_pii_sdk_error()

        @app.get("/flaky_custom")
        def flaky_custom():
            evaluate(
                bad_client,
                feature_name=FEATURE_NAME,
                identity=IDENTITY,
                allowed_variants=ALLOWED_VARIANTS,
            )
            return {"status": "unreachable"}

        client = TestClient(app)
        res = client.get("/flaky_custom")
        assert res.status_code == 503
        assert res.headers["x-custom-guard"] == "active"
        assert res.json() == {
            "custom_code": "EVAL_ERROR",
            "safe_msg": "Feature flag check failed",
        }

    def test_streaming_response_failure_reraises_midstream(self) -> None:
        """Mid-stream RampartEvaluationError must be re-raised rather than swallowed (Fix H.1)."""
        app = FastAPI()
        app.add_middleware(RampartMiddleware)
        bad_client = _client_raising_pii_sdk_error()

        async def stream_chunks():
            yield b"part1"
            evaluate(
                bad_client,
                feature_name=FEATURE_NAME,
                identity=IDENTITY,
                allowed_variants=ALLOWED_VARIANTS,
            )
            yield b"part2"

        @app.get("/stream_fail")
        def stream_fail():
            return StreamingResponse(stream_chunks())

        client = TestClient(app, raise_server_exceptions=True)
        with pytest.raises(RampartEvaluationError):
            client.get("/stream_fail")

        assert get_current_evaluations() == ()

    def test_async_on_evaluations_callback_awaited(self) -> None:
        """Asynchronous on_evaluations callbacks must be properly awaited (Fix M.1)."""
        app = FastAPI()
        captured: list[tuple[EvaluationSnapshot, ...]] = []
        ran_async = False

        async def async_cb(evals: tuple[EvaluationSnapshot, ...], scope: Any) -> None:
            nonlocal ran_async
            await asyncio.sleep(0.01)
            captured.append(evals)
            ran_async = True

        app.add_middleware(RampartMiddleware, on_evaluations=async_cb)
        client_mock = _make_client_with_flag(variant="treatment_a")

        @app.get("/async_cb_test")
        async def async_cb_test():
            evaluate(
                client_mock,
                feature_name=FEATURE_NAME,
                identity=IDENTITY,
                allowed_variants=ALLOWED_VARIANTS,
            )
            return {"ok": True}

        async def _run() -> None:
            transport = httpx.ASGITransport(app=app)
            async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
                res = await client.get("/async_cb_test")
            assert res.status_code == 200

        asyncio.run(_run())
        assert ran_async is True
        assert len(captured) == 1
        assert len(captured[0]) == 1
        assert captured[0][0].variant_label == "treatment_a"

    def test_on_evaluations_callback_exception_does_not_break_response(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        """Exceptions in on_evaluations callback must be logged as warnings and not break responses."""
        def broken_cb(evals: Any, scope: Any) -> None:
            raise RuntimeError("Callback telemetry sink failure")

        app = FastAPI()
        app.add_middleware(RampartMiddleware, on_evaluations=broken_cb)
        client_mock = _make_client_with_flag(variant="treatment_a")

        @app.get("/test_cb_err")
        def test_cb_err():
            evaluate(
                client_mock,
                feature_name=FEATURE_NAME,
                identity=IDENTITY,
                allowed_variants=ALLOWED_VARIANTS,
            )
            return {"ok": True}

        with caplog.at_level(logging.WARNING, logger="rampart"):
            client = TestClient(app)
            res = client.get("/test_cb_err")

        assert res.status_code == 200
        assert res.json() == {"ok": True}
        assert "exception in on_evaluations callback" in caplog.text


        # Context must be cleaned up
        assert get_current_evaluations() == ()


class TestRequestCancellationAndCleanup:
    """Cancellation and ContextVar cleanup tests."""

    def test_request_cancellation_cleans_up_context(self) -> None:
        """When a request coroutine is cancelled, ContextVar state must be restored."""
        app = FastAPI()
        app.add_middleware(RampartMiddleware)
        client_mock = _make_client_with_flag(variant="treatment_a")

        eval_ran = asyncio.Event()

        @app.get("/hanging_request")
        async def hanging_request():
            evaluate(
                client_mock,
                feature_name=FEATURE_NAME,
                identity=IDENTITY,
                allowed_variants=ALLOWED_VARIANTS,
            )
            assert len(get_current_evaluations()) == 1
            eval_ran.set()
            await asyncio.sleep(10.0)
            return {"done": True}

        scope: dict[str, Any] = {
            "type": "http",
            "asgi": {"version": "3.0"},
            "http_version": "1.1",
            "method": "GET",
            "path": "/hanging_request",
            "raw_path": b"/hanging_request",
            "query_string": b"",
            "headers": [],
        }

        async def dummy_receive() -> dict[str, Any]:
            return {"type": "http.request"}

        async def dummy_send(msg: Any) -> None:
            pass

        async def _run() -> None:
            task = asyncio.create_task(app(scope, dummy_receive, dummy_send))
            # Wait until evaluation has happened
            await asyncio.wait_for(eval_ran.wait(), timeout=1.0)
            # Cancel task mid-request
            task.cancel()

            try:
                await task
            except asyncio.CancelledError:
                pass

        asyncio.run(_run())

        # Context must have been restored in finally:
        assert get_current_evaluations() == ()

    def test_request_cancellation_captures_evaluations(self) -> None:
        """When a request is cancelled, pre-cancellation evaluations must be delivered to on_evaluations (Fix M.2)."""
        captured: list[tuple[EvaluationSnapshot, ...]] = []
        app = FastAPI()
        app.add_middleware(
            RampartMiddleware,
            on_evaluations=lambda ev, sc: captured.append(ev),
        )
        client_mock = _make_client_with_flag(variant="treatment_a")

        eval_ran = asyncio.Event()

        @app.get("/cancel_capture")
        async def cancel_capture():
            evaluate(
                client_mock,
                feature_name=FEATURE_NAME,
                identity=IDENTITY,
                allowed_variants=ALLOWED_VARIANTS,
            )
            eval_ran.set()
            await asyncio.sleep(10.0)
            return {"done": True}

        scope: dict[str, Any] = {
            "type": "http",
            "asgi": {"version": "3.0"},
            "http_version": "1.1",
            "method": "GET",
            "path": "/cancel_capture",
            "raw_path": b"/cancel_capture",
            "query_string": b"",
            "headers": [],
        }

        async def dummy_receive() -> dict[str, Any]:
            return {"type": "http.request"}

        async def dummy_send(msg: Any) -> None:
            pass

        async def _run() -> None:
            task = asyncio.create_task(app(scope, dummy_receive, dummy_send))
            await asyncio.wait_for(eval_ran.wait(), timeout=1.0)
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass

        asyncio.run(_run())

        assert len(captured) == 1
        assert len(captured[0]) == 1
        assert captured[0][0].variant_label == "treatment_a"
        assert scope["state"]["rampart_evaluations"] == captured[0]
        assert get_current_evaluations() == ()

    def test_cancellation_timeout_prevents_hanging(self) -> None:
        """A hanging on_evaluations callback during cancellation is bounded by cancellation_timeout."""
        hanging_ran = False

        async def hanging_cb(evals: Any, sc: Any) -> None:
            nonlocal hanging_ran
            hanging_ran = True
            await asyncio.sleep(10.0)

        app = FastAPI()
        app.add_middleware(
            RampartMiddleware,
            on_evaluations=hanging_cb,
            cancellation_timeout=0.05,
        )
        client_mock = _make_client_with_flag(variant="treatment_a")
        eval_ran = asyncio.Event()

        @app.get("/cancel_hang")
        async def cancel_hang():
            evaluate(
                client_mock,
                feature_name=FEATURE_NAME,
                identity=IDENTITY,
                allowed_variants=ALLOWED_VARIANTS,
            )
            eval_ran.set()
            await asyncio.sleep(10.0)

        scope: dict[str, Any] = {
            "type": "http",
            "asgi": {"version": "3.0"},
            "http_version": "1.1",
            "method": "GET",
            "path": "/cancel_hang",
            "raw_path": b"/cancel_hang",
            "query_string": b"",
            "headers": [],
        }

        async def dummy_receive() -> dict[str, Any]:
            return {"type": "http.request"}

        async def dummy_send(msg: Any) -> None:
            pass

        async def _run() -> None:
            task = asyncio.create_task(app(scope, dummy_receive, dummy_send))
            await asyncio.wait_for(eval_ran.wait(), timeout=1.0)
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass

        asyncio.run(_run())
        assert hanging_ran is True
        assert get_current_evaluations() == ()


class TestBackgroundTasksAndHelpers:
    """Background task context isolation and utility function tests."""

    def test_late_writes_to_finalized_collector_rejected(self) -> None:
        """Recording to an evaluation collector after request finalization raises RuntimeError."""
        from tests.test_wrapper import _client_returning
        saved_collector = None
        app = FastAPI()
        app.add_middleware(RampartMiddleware)
        client_mock = _make_client_with_flag(variant="treatment_a")

        @app.get("/leak_collector")
        def leak_collector():
            nonlocal saved_collector
            saved_collector = get_current_collector()
            evaluate(
                client_mock,
                feature_name=FEATURE_NAME,
                identity=IDENTITY,
                allowed_variants=ALLOWED_VARIANTS,
            )
            return {"ok": True}

        client = TestClient(app)
        res = client.get("/leak_collector")
        assert res.status_code == 200
        assert saved_collector is not None
        assert saved_collector.is_finalized is True

        flag = make_flag(enabled=True, variant="treatment_a")
        snap = evaluate(
            _client_returning(flag),
            feature_name=FEATURE_NAME,
            identity=IDENTITY,
            allowed_variants=ALLOWED_VARIANTS,
        )
        with pytest.raises(RuntimeError, match="finalized"):
            saved_collector.record(snap)


    def test_fastapi_background_tasks_isolation(self) -> None:
        """Background task running with clean_evaluation_context should not pollute context."""
        app = FastAPI()
        app.add_middleware(RampartMiddleware)
        client_mock = _make_client_with_flag(variant="treatment_a")

        bg_evals: list[int] = []

        def background_worker():
            with clean_evaluation_context():
                # Should start with an empty evaluation context
                assert get_current_evaluations() == ()
                evaluate(
                    client_mock,
                    feature_name="bg_feature",
                    identity="bg_user",
                    allowed_variants=frozenset({"treatment_a"}),
                )
                bg_evals.append(len(get_current_evaluations()))

        @app.post("/trigger_bg")
        def trigger_bg(bg: BackgroundTasks):
            evaluate(
                client_mock,
                feature_name=FEATURE_NAME,
                identity=IDENTITY,
                allowed_variants=ALLOWED_VARIANTS,
            )
            bg.add_task(background_worker)
            return {"status": "queued"}

        client = TestClient(app)
        res = client.post("/trigger_bg")
        assert res.status_code == 200
        assert bg_evals == [1]
        assert get_current_evaluations() == ()

    def test_async_clean_evaluation_context(self) -> None:
        """async with clean_evaluation_context() should isolate context in async background tasks."""
        client_mock = _make_client_with_flag(variant="treatment_a")

        async def _run() -> None:
            # Simulate dirty context
            evaluate(
                client_mock,
                feature_name=FEATURE_NAME,
                identity=IDENTITY,
                allowed_variants=ALLOWED_VARIANTS,
            )
            assert len(get_current_evaluations()) == 1

            async with clean_evaluation_context():
                # Inside clean context, evaluations should start empty
                assert get_current_evaluations() == ()
                evaluate(
                    client_mock,
                    feature_name="async_bg_feature",
                    identity="async_user",
                    allowed_variants=frozenset({"treatment_a"}),
                )
                assert len(get_current_evaluations()) == 1

            # Outside clean context, previous state should be restored
            assert len(get_current_evaluations()) == 1
            clear_evaluations()

        asyncio.run(_run())

    def test_non_http_scope_passthrough(self) -> None:
        """Non-HTTP scopes (e.g. lifespan or websocket) pass through without modification."""
        called = False

        async def inner_app(scope: Any, receive: Any, send: Any) -> None:
            nonlocal called
            called = True
            assert scope["type"] == "lifespan"

        middleware = RampartMiddleware(inner_app)
        scope = {"type": "lifespan"}

        async def run() -> None:
            await middleware(scope, None, None)  # type: ignore[arg-type]

        asyncio.run(run())
        assert called is True

    def test_get_request_evaluations_helper(self) -> None:
        """get_request_evaluations returns empty tuple for uninstrumented objects."""
        assert get_request_evaluations(None) == ()
        assert get_request_evaluations({}) == ()
        assert get_request_evaluations({"state": {}}) == ()
        assert get_request_evaluations({"state": {"rampart_evaluations": ("snap",)}}) == ("snap",)

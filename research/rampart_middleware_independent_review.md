# RAMPART — Component 2 Stage 1 Independent Code Review

## Executive Summary

An independent, read-only code review of RAMPART's Component 2 Stage 1 (`RampartMiddleware`, `clean_evaluation_context`, and associated helpers) was conducted. The middleware achieves clean request isolation for asynchronous endpoints, prevents direct PII leakage from unhandled `RampartEvaluationError`, and safely handles callback exceptions.

However, the review uncovered **one Critical defect** (evaluations performed in synchronous FastAPI endpoints are completely lost to the middleware), **two High-severity issues** (mid-stream evaluation failures in streaming responses are silently swallowed, and hardcoded plain-text 500 responses override API contracts and global error handlers), as well as several Medium and Low issues regarding async callbacks and cancellation telemetry.

---

## Findings Summary Table

| ID | Title | Severity | File & Lines |
|---|---|---|---|
| **C.1** | Evaluations in synchronous endpoints (`def`) are completely lost to the middleware | **Critical** | `src/rampart/middleware.py`:84, 145; `src/rampart/wrapper.py`:55, 144 |
| **H.1** | Streaming responses hang or truncate silently on mid-stream evaluation failures | **High** | `src/rampart/middleware.py`:111–125 |
| **H.2** | Hardcoded plain-text 500 overrides JSON API contracts and global 500 exception handlers | **High** | `src/rampart/middleware.py`:113–125 |
| **M.1** | Asynchronous `on_evaluations` callbacks are never awaited (`RuntimeWarning`) | **Medium** | `src/rampart/middleware.py`:136, 152 |
| **M.2** | Evaluated snapshots are discarded on cancelled requests (missing telemetry) | **Medium** | `src/rampart/middleware.py`:126–142, 145 |
| **L.1** | Chained SDK exceptions leak sensitive data if application wraps `RampartEvaluationError` | **Low** | `src/rampart/middleware.py`:142; `src/rampart/exceptions.py`:60–68 |
| **L.2** | `tests/test_middleware.py` false-positive test for synchronous route evaluations | **Low** | `tests/test_middleware.py`:88–100 |

---

## Detailed Findings

### C.1 — Evaluations in synchronous endpoints (`def`) are completely lost to the middleware
- **Severity:** **Critical**
- **Location:** [`src/rampart/middleware.py` L84, L145](file:///Users/gadda/Downloads/RAMPART/src/rampart/middleware.py#L84), [`src/rampart/wrapper.py` L55–57, L144](file:///Users/gadda/Downloads/RAMPART/src/rampart/wrapper.py#L55-L57)
- **Current Behaviour:**
  FastAPI executes synchronous route handlers (defined as `def endpoint():` instead of `async def endpoint():`) in an AnyIO worker thread using Starlette's `run_in_threadpool`. In Python, threadpools execute using a context copy (`contextvars.copy_context()`). Because `_current_evaluations` in `wrapper.py` stores an immutable `tuple` and rebinds it via `_current_evaluations.set(...)`, the update occurs strictly inside the worker thread's local context copy. When the synchronous endpoint completes and control returns to the async coroutine running `RampartMiddleware`, `get_current_evaluations()` is evaluated in the main asyncio task, which still holds the initial empty tuple `()`.
- **Impact:**
  For any standard synchronous route in FastAPI, `scope["state"]["rampart_evaluations"]` is set to `()`, and `on_evaluations` receives an empty tuple. All feature flag evaluations in synchronous routes are silently lost from request state and metrics.
- **Reproduction:**
  ```python
  app = FastAPI()
  recorded = []
  app.add_middleware(RampartMiddleware, on_evaluations=lambda ev, sc: recorded.append(ev))

  @app.get("/sync_eval")
  def sync_eval():
      evaluate(client, feature_name="feature", identity="user", allowed_variants=frozenset({"v1"}))
      return {"ok": True}

  TestClient(app).get("/sync_eval")
  assert recorded == [()]  # Fails to capture the evaluation!
  ```
- **Recommended Fix:**
  Store evaluations in a mutable container (e.g. a request-scoped `list[EvaluationSnapshot]` initialized at the start of each request) inside the `ContextVar`. Because `copy_context()` performs a shallow copy of the context mapping, both the main asyncio coroutine and the threadpool worker thread hold references to the exact same list instance. Appending to that list (`lst.append(snapshot)`) is immediately visible to both the thread and the main coroutine.

---

### H.1 — Streaming responses hang or truncate silently on mid-stream evaluation failures
- **Severity:** **High**
- **Location:** [`src/rampart/middleware.py` L111–125](file:///Users/gadda/Downloads/RAMPART/src/rampart/middleware.py#L111-L125)
- **Current Behaviour:**
  In a streaming response (e.g. Starlette `StreamingResponse`), `http.response.start` is sent with status 200 before streaming chunks. If an evaluation error occurs while generating stream chunks, `RampartEvaluationError` is raised with `response_started == True`. `RampartMiddleware` checks `if not response_started:` before sending a 500 response. Because `response_started` is `True`, it skips sending 500, but then swallows the exception completely without re-raising or sending a closing ASGI message (`more_body: False`).
- **Impact:**
  The ASGI server (Uvicorn) never receives an error or terminal message, causing the client connection to hang until a socket timeout occurs, or delivering a truncated body under a misleading HTTP 200 status code.
- **Reproduction:**
  ```python
  async def stream_gen():
      yield b"chunk1"
      raise RampartEvaluationError("stream_feat", Exception("fail"))

  @app.get("/stream")
  def stream():
      return StreamingResponse(stream_gen())

  res = TestClient(app).get("/stream")
  # res.status_code is 200 with truncated content b"", and no error is raised.
  ```
- **Recommended Fix:**
  If `response_started` is `True` when `RampartEvaluationError` is caught, the middleware cannot send a new HTTP status header. It must re-raise the exception or close the ASGI channel so the underlying server aborts the connection with a protocol error, explicitly notifying the client of the failure.

---

### H.2 — Hardcoded plain-text 500 overrides JSON API contracts and global 500 exception handlers
- **Severity:** **High**
- **Location:** [`src/rampart/middleware.py` L113–125](file:///Users/gadda/Downloads/RAMPART/src/rampart/middleware.py#L113-L125)
- **Current Behaviour:**
  When `RampartEvaluationError` escapes an endpoint, the middleware catches it and sends raw bytes: `b"Internal Server Error"` with `Content-Type: text/plain; charset=utf-8`. In FastAPI applications, clients expect JSON error payloads (e.g. `{"detail": "..."}` or RFC 7807 problem details). Furthermore, applications registering global error handlers via `@app.exception_handler(Exception)` or `@app.exception_handler(500)` have those handlers bypassed because Starlette's `ServerErrorMiddleware` is located outside `RampartMiddleware`.
- **Impact:**
  API clients attempting to parse response JSON crash with `JSONDecodeError`. Applications cannot customize the 500 response structure for evaluation errors.
- **Recommended Fix:**
  Allow callers to provide a custom error response factory to `RampartMiddleware(app, error_response_factory=...)`, defaulting to standard JSON or plain text based on the request's `Accept` header.

---

### M.1 — Asynchronous `on_evaluations` callbacks are never awaited
- **Severity:** **Medium**
- **Location:** [`src/rampart/middleware.py` L136, L152](file:///Users/gadda/Downloads/RAMPART/src/rampart/middleware.py#L136)
- **Current Behaviour:**
  The middleware executes `self.on_evaluations(evaluations, scope)` synchronously. If an application developer registers an asynchronous callback (`async def on_evaluations(evals, scope):`), the call returns an unawaited coroutine.
- **Impact:**
  Python issues a `RuntimeWarning: coroutine '...' was never awaited`. The callback logic never executes, silently failing any asynchronous telemetry or auditing hooks.
- **Reproduction:**
  ```python
  async def async_cb(evals, scope):
      pass  # Telemetry logic

  middleware = RampartMiddleware(app, on_evaluations=async_cb)
  # On request completion: RuntimeWarning is emitted and async_cb never executes.
  ```
- **Recommended Fix:**
  Check whether the callback result is awaitable and await it:
  ```python
  import inspect

  res = self.on_evaluations(evaluations, scope)
  if inspect.isawaitable(res):
      await res
  ```

---

### M.2 — Evaluated snapshots are discarded on cancelled requests
- **Severity:** **Medium**
- **Location:** [`src/rampart/middleware.py` L126–142, L145](file:///Users/gadda/Downloads/RAMPART/src/rampart/middleware.py#L126-L142)
- **Current Behaviour:**
  When a request is cancelled (e.g. client disconnects or times out), `asyncio.CancelledError` is raised. In Python 3.8+, `CancelledError` inherits from `BaseException`, so it bypasses `except Exception:` and the normal post-`await self.app` block, jumping directly into `finally:`.
- **Impact:**
  `on_evaluations` is never called, and evaluations recorded before the cancellation are discarded without being recorded in metrics or telemetry. Metrics will suffer attribution blind spots for slow or aborted requests.
- **Recommended Fix:**
  Add an `except asyncio.CancelledError:` block (or extract evaluations in `finally:` prior to `reset(token)`) to invoke `on_evaluations` with whatever evaluations were completed before re-raising the cancellation.

---

### L.1 — Chained SDK exceptions leak sensitive data if application wraps `RampartEvaluationError`
- **Severity:** **Low / Inherent Risk**
- **Location:** [`src/rampart/middleware.py` L142](file:///Users/gadda/Downloads/RAMPART/src/rampart/middleware.py#L142), [`src/rampart/exceptions.py` L60–68](file:///Users/gadda/Downloads/RAMPART/src/rampart/exceptions.py#L60-L68)
- **Current Behaviour:**
  `RampartMiddleware` successfully catches unhandled `RampartEvaluationError`. However, if application code catches `RampartEvaluationError` and re-raises a custom application exception using standard exception chaining (`raise CustomServiceError(...) from err`), the chained exception bubbles past the middleware into framework logging (`except Exception: raise`). Standard traceback formatters (`traceback.format_exception`) traverse `__cause__` and format the underlying SDK error string containing user identifiers or API URLs.
- **Recommended Fix:**
  Document in the RAMPART operational manual that application teams must avoid chaining `RampartEvaluationError` into unhandled exceptions unless an automated log redaction filter is active.

---

### L.2 — `tests/test_middleware.py` false-positive test for synchronous route evaluations
- **Severity:** **Low**
- **Location:** [`tests/test_middleware.py` L88–100](file:///Users/gadda/Downloads/RAMPART/tests/test_middleware.py#L88-L100)
- **Current Behaviour:**
  `test_request_with_one_evaluation` defines a synchronous route (`def checkout(request: Request)`). Inside the route, it asserts `len(get_current_evaluations()) == 1`, which passes inside the worker thread context. However, it never asserts that `request.state.rampart_evaluations` or `on_evaluations` captured the evaluation on the response side.
- **Impact:**
  Gives a false impression that synchronous FastAPI routes are supported, masking defect **C.1**.
- **Recommended Fix:**
  Update `test_request_with_one_evaluation` to assert that evaluations are present on `request.state.rampart_evaluations` or the `on_evaluations` callback.

---

## Critical Areas Review Summary

### 1. Exception Handling
- **Forced 500:** `RampartEvaluationError` unconditionally returns a hardcoded plain text 500, which overrides JSON response structures and bypasses outer `ServerErrorMiddleware` 500 handlers (**H.2**).
- **Application Behaviour:** Preserves `HTTPException` and custom `@app.exception_handler` handlers. However, mid-stream evaluation failures are swallowed silently (**H.1**).
- **Chained Exception Leakage:** Direct `RampartEvaluationError` is logged securely without `exc_info=True`. If wrapped by application code in a custom exception (`raise AppError from err`), tracebacks can still leak SDK exception details (**L.1**).

### 2. ContextVar Lifecycle
- **Concurrent Requests:** Confirmed isolated for `async def` routes.
- **Sequential Requests:** Confirmed isolated via token restoration in `finally:`.
- **Background Tasks:** Confirmed that `clean_evaluation_context` provides an isolated context when used.
- **Synchronous Routes (`def`):** **Broken.** Worker thread context copies prevent evaluations from returning to the middleware coroutine (**C.1**).

### 3. Cancellation
- **Application Execution:** Task cancellation triggers `finally:`, which restores the `ContextVar`.
- **Transmission:** Mid-transmission cancellation restores the `ContextVar`, but drops evaluations without notifying `on_evaluations` (**M.2**).

### 4. ASGI Correctness
- **Response Headers & Status:** Properly intercepted via `http.response.start`.
- **Streaming Responses:** Broken when an evaluation fails mid-stream (**H.1**).
- **Non-HTTP Scopes:** Passes through `lifespan` and `websocket` scopes cleanly.
- **Custom Exception Handlers:** Specific exception handlers work normally.

### 5. Callback Safety
- **Exception in Callback:** Safely caught and logged as a warning; does not crash or alter the HTTP response.
- **Async Callback Support:** Broken. `async def` callbacks return unawaited coroutines and emit a `RuntimeWarning` (**M.1**).

---

## Missing Test Cases to Add in Stage 2

1. **Synchronous route evaluation capture:** Test that `request.state.rampart_evaluations` and `on_evaluations` capture evaluations performed in synchronous `def` endpoints.
2. **Streaming response evaluation failure:** Test middleware behavior when a `StreamingResponse` raises `RampartEvaluationError` after headers have been sent.
3. **Async `on_evaluations` callback:** Test that `async def on_evaluations(evals, scope)` is properly awaited.
4. **Cancelled request evaluation capture:** Test that evaluations occurring before a cancellation are accessible.
5. **Multiple distinct feature evaluations in one request:** Verify that multiple evaluations accumulate in the correct order.
6. **JSON error response negotiation:** Verify that evaluation 500 errors honor client `Accept` headers or can produce JSON.


# RAMPART — Component 1 Security and Correctness Fixes

> Review gate: all issues from `rampart_component1_review.md` addressed before middleware.

---

## 1. Changes made

### Finding 4.1 (High) — PII / credential leakage from SDK exception messages

Two surfaces were emitting the raw Flagsmith SDK exception message verbatim:

**`src/rampart/exceptions.py` — `RampartEvaluationError.__init__`**

| | Before | After |
|---|---|---|
| Exception string | `f"{type(cause).__name__}: {cause}"` | `f"{type(cause).__name__} (SDK exception details suppressed — inspect .cause only in a secure, redacted log sink)"` |
| `str(cause)` in message | Yes | No |

The `{cause}` format expression calls `str(cause)`, which returns the full SDK exception message. The Flagsmith SDK embeds the identity identifier in URL-encoded form in its error messages for identity resolution failures. This string was reachable via `str(RampartEvaluationError)`, exception `repr()`, and any logger that formatted the exception.

**`src/rampart/wrapper.py` — `logger.error()` in `evaluate()`**

| | Before | After |
|---|---|---|
| Format string | `"... %s: %s"` with args `(type(exc).__name__, exc)` | `"... %s (SDK exception details suppressed ...)"` with arg `type(exc).__name__` only |
| `str(exc)` in log output | Yes | No |

Removing `exc` from the positional format arguments prevents `logging`'s internal `%s % exc` from calling `str(exc)` and embedding the full SDK message in the `LogRecord`.

Both surfaces now emit only the exception type name. The original SDK exception is preserved on `RampartEvaluationError.cause` and `__cause__` for structured log sinks.

The module docstring of `exceptions.py` was updated to document the security contract on those attributes.

---

### Finding 2.1 (Medium) — `_RESERVED_LABELS` unenforced

**`src/rampart/snapshot.py` — top of `classify_flag()`**

A runtime guard was added immediately after the docstring and before any flag
inspection:

```python
_reserved_overlap = allowed_variants & _RESERVED_LABELS
if _reserved_overlap:
    raise ValueError(
        f"allowed_variants contains reserved metric label(s): "
        f"{sorted(_reserved_overlap)}. "
        "These strings are used internally by RAMPART's classification "
        "logic and must not be used as experiment variant keys. "
        f"Full set of reserved labels: {sorted(_RESERVED_LABELS)}"
    )
```

The guard fires before any flag attribute is accessed, so it catches the error
regardless of flag state (including `DefaultFlag`). An empty `allowed_variants`
frozenset produces an empty intersection and passes without raising.

---

### Finding 3.1 (Low) — Disabled raw variant suppression undocumented

**`src/rampart/snapshot.py` — DISABLED branch comment**

The comment was replaced with an explicit explanation:

> The raw variant is intentionally not stored as a Prometheus label for
> disabled flags. Including it would make disabled-flag observations
> indistinguishable from treatment exposures in PromQL queries. `experiment_id`
> IS preserved so callers can correlate with the Flagsmith experiment API
> when investigating disabled assignments.

---

### Findings 1.1, 1.2, 1.3 (Medium / Low / Negligible) — Documentation

**`src/rampart/wrapper.py` — three documentation additions**

| Location | Added |
|---|---|
| `_current_evaluations` block comment | `asyncio.create_task()` task-inheritance risk and consequence for middleware design |
| After `_current_evaluations.set(...)` | Tuple rebuild O(n) rationale and future upgrade note |
| `clear_evaluations()` docstring | Intended token-based request lifecycle pattern for FastAPI middleware (deferred); clarification that `reset(token)` restores prior scope, not necessarily `()` |

---

## 2. Files modified

| File | Change type |
|---|---|
| `src/rampart/exceptions.py` | Security fix — module docstring + `RampartEvaluationError` message |
| `src/rampart/wrapper.py` | Security fix — `logger.error()` args; documentation — ContextVar comment, tuple comment, `clear_evaluations()` docstring |
| `src/rampart/snapshot.py` | Correctness fix — reserved label guard in `classify_flag()`; documentation — DISABLED branch comment |
| `tests/test_security.py` | New — 24 security regression tests |

No Flagsmith repository files were modified. No middleware was implemented.

---

## 3. Security regression tests

**File:** [`tests/test_security.py`](../tests/test_security.py)

### Class 1 — `TestRampartEvaluationErrorMessageSafety` (7 tests)

Uses a fake SDK exception whose message contains a realistic identity email,
API token, and API URL. Verifies `str(RampartEvaluationError)` against each.

| Test | Assertion |
|---|---|
| `test_str_does_not_contain_identity_email` | Email absent from exception string |
| `test_str_does_not_contain_api_token` | Token absent from exception string |
| `test_str_does_not_contain_api_url` | URL absent from exception string |
| `test_str_contains_feature_name` | Feature key present (diagnostic value preserved) |
| `test_str_contains_sdk_exception_type` | SDK exception class name present |
| `test_cause_attribute_preserves_original_exception` | `.cause` holds the original SDK exception |
| `test_feature_not_found_message_does_not_contain_pii` | `RampartFeatureNotFoundError` also clean |

### Class 2 — `TestWrapperLoggerDoesNotEmitPII` (6 tests)

Captures `rampart.wrapper` logger output via pytest `caplog` while triggering
the SDK-error path. Verifies the captured text against each PII string.

| Test | Assertion |
|---|---|
| `test_log_does_not_contain_identity_email` | Email absent from log output |
| `test_log_does_not_contain_api_token` | Token absent from log output |
| `test_log_does_not_contain_api_url` | URL absent from log output |
| `test_log_contains_feature_name` | Feature key present (diagnostic value preserved) |
| `test_log_contains_sdk_exception_type` | SDK exception class name present |
| `test_log_contains_suppression_notice` | Log text includes "suppressed" |

### Class 3 — `TestReservedLabelEnforcement` (11 tests)

Verifies that `classify_flag()` raises `ValueError` for every reserved label
individually, for combinations, and that valid inputs still succeed.

| Test | Assertion |
|---|---|
| `test_each_reserved_label_raises_value_error[default]` | `ValueError` for `"default"` |
| `test_each_reserved_label_raises_value_error[disabled]` | `ValueError` for `"disabled"` |
| `test_each_reserved_label_raises_value_error[not_reported]` | `ValueError` for `"not_reported"` |
| `test_each_reserved_label_raises_value_error[unrecognised]` | `ValueError` for `"unrecognised"` |
| `test_error_message_contains_reserved_label` | Label named in error message |
| `test_error_message_uses_word_reserved` | Word "reserved" in error message |
| `test_reserved_label_cannot_become_assigned_variant_label` | No silent `variant_label="default"` |
| `test_multiple_reserved_labels_all_reported` | All overlapping labels named |
| `test_valid_allowed_variants_does_not_raise` | Clean set succeeds |
| `test_empty_allowed_variants_does_not_raise` | Empty set succeeds |
| `test_reserved_label_guard_fires_before_flag_inspection` | Guard fires even for `DefaultFlag` |

---

## 4. Full test results

```
============================= test session starts ==============================
platform darwin — Python 3.12.2, pytest-8.3.3
collected 98 items

tests/test_security.py     24 passed
tests/test_snapshot.py     46 passed
tests/test_wrapper.py      28 passed
                           ─────────
                           98 passed in 0.14s
```

All 74 original tests pass unchanged, confirming no regression in existing
classification behaviour.

---

## 5. Remaining limitations

### a) `__cause__` and `.cause` still contain the full SDK exception

The original SDK exception is preserved for structured logging. If a caller
does any of the following, the PII is exposed:

```python
# All of these leak SDK message content:
logging.exception("evaluation failed")          # formats traceback chain
print(err.__cause__)                            # calls str() on SDK exc
logger.error("%s", err, exc_info=True)          # includes chained traceback
traceback.format_exc()                          # formats full chain
raise err  # then caught by a framework logger  # framework formats __cause__
```

RAMPART cannot prevent this. The module docstring now documents the
requirement for redacted log sinks. The middleware design must catch
`RampartEvaluationError` before the ASGI framework's default exception
handler can log the full traceback.

### b) `RampartFeatureNotFoundError.__cause__` carries `FlagsmithFeatureDoesNotExistError`

The SDK's `FlagsmithFeatureDoesNotExistError` message typically contains the
feature key (a non-sensitive string), but this is not guaranteed across SDK
versions. The same caution about `__cause__` applies.

### c) Python `logging` default exception formatting

Python's `logging.exception()` and `logger.error(..., exc_info=True)` both
format `sys.exc_info()`, which includes the full chained traceback. Any
framework middleware that uses these calls to handle uncaught exceptions will
expose `__cause__`. Application operators must configure their log pipeline to
suppress or redact chained exception details when processing RAMPART errors.

### d) Reserved label guard is per-call, not per-configuration

`allowed_variants` is validated on every `classify_flag()` invocation. There
is no validated configuration type that rejects reserved labels at
construction time. If the middleware component holds `allowed_variants` as a
long-lived object, it should validate once at startup rather than relying
solely on the per-call guard.

### e) `feature_name` is not validated against an allowlist

`feature_name` is accepted as a caller-supplied string and stored directly in
the snapshot's `feature_name` field. If a caller passes an arbitrary string
(rather than a controlled feature key from a configuration allowlist), that
string becomes a Prometheus label. The middleware component must enforce a
feature allowlist at the `evaluate()` call site.


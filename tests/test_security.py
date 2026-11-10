"""Security regression tests for RAMPART Component 1.

Confirms two properties established by the code review:

1. PII / credential non-exposure
   ``str(RampartEvaluationError)`` and RAMPART's own ``rampart.wrapper``
   log output must not contain identity identifiers, API endpoint URLs, or
   credential fragments — even when the underlying Flagsmith SDK exception
   carries that information in its own message.

2. Reserved metric label enforcement
   ``classify_flag()`` must reject any ``allowed_variants`` set that
   contains a reserved internal label, preventing variant_label ambiguity
   in Prometheus series.

What these tests do NOT cover
------------------------------
``__cause__`` and ``.cause`` intentionally preserve the full original SDK
exception, which MAY contain sensitive information. These tests do not assert
that those attributes are clean — it is the caller's responsibility to handle
them only in a secure, field-level-redacted log sink.
"""

from __future__ import annotations

import logging
from unittest.mock import MagicMock

import pytest

from rampart.exceptions import RampartEvaluationError
from rampart.snapshot import _RESERVED_LABELS, classify_flag
from rampart.wrapper import clear_evaluations, evaluate
from tests.helpers import ALLOWED_VARIANTS, FEATURE_NAME, IDENTITY, make_flag

# ── PII payload simulating a Flagsmith SDK exception message ──────────────────
# These strings represent the kind of sensitive content the SDK may embed.
_FAKE_IDENTITY_EMAIL: str = "user@acme-corp.example.com"
_FAKE_API_TOKEN: str = "sk-live-secret-token-abc123"
_FAKE_API_URL: str = (
    "https://edge.api.flagsmith.com/api/v1/identities/"
    "?identifier=user%40acme-corp.example.com"
)


class _FakeSDKErrorWithPII(Exception):
    """Simulates a Flagsmith SDK exception whose message contains PII."""


def _make_pii_sdk_error() -> _FakeSDKErrorWithPII:
    return _FakeSDKErrorWithPII(
        f"Failed to resolve identity '{_FAKE_IDENTITY_EMAIL}' "
        f"at {_FAKE_API_URL} using token={_FAKE_API_TOKEN}"
    )


def _client_raising_pii_sdk_error() -> MagicMock:
    """Mock Flagsmith client whose get_identity_flags() raises with PII content."""
    client = MagicMock()
    client.get_identity_flags.side_effect = _make_pii_sdk_error()
    return client


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture(autouse=True)
def reset_context() -> None:
    """Reset ContextVar before and after every test in this module."""
    clear_evaluations()
    yield
    clear_evaluations()


# ── 1. RampartEvaluationError does not expose PII in str() ───────────────────

class TestRampartEvaluationErrorMessageSafety:
    """str(RampartEvaluationError) must not contain identity or credential data."""

    def _make_error(self) -> RampartEvaluationError:
        return RampartEvaluationError(FEATURE_NAME, _make_pii_sdk_error())

    def test_str_does_not_contain_identity_email(self) -> None:
        err = self._make_error()
        assert _FAKE_IDENTITY_EMAIL not in str(err), (
            f"str(RampartEvaluationError) must not contain identity email.\n"
            f"Got: {str(err)!r}"
        )

    def test_str_does_not_contain_api_token(self) -> None:
        err = self._make_error()
        assert _FAKE_API_TOKEN not in str(err), (
            f"str(RampartEvaluationError) must not contain API token.\n"
            f"Got: {str(err)!r}"
        )

    def test_str_does_not_contain_api_url(self) -> None:
        err = self._make_error()
        assert _FAKE_API_URL not in str(err), (
            f"str(RampartEvaluationError) must not contain API URL.\n"
            f"Got: {str(err)!r}"
        )

    def test_str_contains_feature_name(self) -> None:
        """Exception message must still identify the feature for diagnostics."""
        err = self._make_error()
        assert FEATURE_NAME in str(err)

    def test_str_contains_sdk_exception_type(self) -> None:
        """Exception message must include the SDK type name for diagnostics."""
        err = self._make_error()
        assert "_FakeSDKErrorWithPII" in str(err)

    def test_cause_attribute_preserves_original_exception(self) -> None:
        """The .cause attribute must hold the original SDK exception for redacted sinks."""
        cause = _make_pii_sdk_error()
        err = RampartEvaluationError(FEATURE_NAME, cause)
        assert err.cause is cause
        # NOTE: err.cause contains PII. Only access it in a secure log sink.

    def test_traceback_formatting_does_not_contain_pii(self) -> None:
        """traceback.format_exception() on RampartEvaluationError must not expose PII."""
        import traceback
        cause = _make_pii_sdk_error()
        err = RampartEvaluationError(FEATURE_NAME, cause)
        tb_str = "".join(traceback.format_exception(type(err), err, err.__traceback__))
        assert _FAKE_IDENTITY_EMAIL not in tb_str
        assert _FAKE_API_TOKEN not in tb_str
        assert _FAKE_API_URL not in tb_str

    def test_application_exception_chaining_does_not_leak_pii_in_traceback(self) -> None:
        """Chaining RampartEvaluationError in an app exception must not leak PII in tracebacks."""
        import traceback
        cause = _make_pii_sdk_error()
        rampart_err = RampartEvaluationError(FEATURE_NAME, cause)
        try:
            raise RuntimeError("Application service error") from rampart_err
        except RuntimeError as app_err:
            tb_str = "".join(traceback.format_exception(type(app_err), app_err, app_err.__traceback__))
            assert _FAKE_IDENTITY_EMAIL not in tb_str
            assert _FAKE_API_TOKEN not in tb_str
            assert _FAKE_API_URL not in tb_str

    def test_feature_not_found_message_does_not_contain_pii(self) -> None:
        """RampartFeatureNotFoundError message contains only the feature key."""
        from rampart.exceptions import RampartFeatureNotFoundError
        err = RampartFeatureNotFoundError(FEATURE_NAME)
        assert _FAKE_IDENTITY_EMAIL not in str(err)
        assert _FAKE_API_TOKEN not in str(err)
        assert FEATURE_NAME in str(err)


# ── 2. RAMPART logger does not emit PII ───────────────────────────────────────

class TestWrapperLoggerDoesNotEmitPII:
    """The rampart.wrapper logger must not emit PII from SDK exception messages."""

    def _captured_log(self, caplog: pytest.LogCaptureFixture) -> str:
        """Run evaluate() with a PII-bearing SDK error and return captured log text."""
        with caplog.at_level(logging.DEBUG, logger="rampart.wrapper"):
            with pytest.raises(RampartEvaluationError):
                evaluate(
                    _client_raising_pii_sdk_error(),
                    feature_name=FEATURE_NAME,
                    identity=IDENTITY,
                    allowed_variants=ALLOWED_VARIANTS,
                )
        return caplog.text

    def test_log_does_not_contain_identity_email(self, caplog: pytest.LogCaptureFixture) -> None:
        log = self._captured_log(caplog)
        assert _FAKE_IDENTITY_EMAIL not in log, (
            f"rampart.wrapper log must not contain identity email.\n"
            f"Log output: {log!r}"
        )

    def test_log_does_not_contain_api_token(self, caplog: pytest.LogCaptureFixture) -> None:
        log = self._captured_log(caplog)
        assert _FAKE_API_TOKEN not in log, (
            f"rampart.wrapper log must not contain API token.\n"
            f"Log output: {log!r}"
        )

    def test_log_does_not_contain_api_url(self, caplog: pytest.LogCaptureFixture) -> None:
        log = self._captured_log(caplog)
        assert _FAKE_API_URL not in log, (
            f"rampart.wrapper log must not contain API URL.\n"
            f"Log output: {log!r}"
        )

    def test_log_contains_feature_name(self, caplog: pytest.LogCaptureFixture) -> None:
        """Log entry must still identify which feature failed."""
        log = self._captured_log(caplog)
        assert FEATURE_NAME in log

    def test_log_contains_sdk_exception_type(self, caplog: pytest.LogCaptureFixture) -> None:
        """Log entry must include the SDK exception type for diagnostics."""
        log = self._captured_log(caplog)
        assert "_FakeSDKErrorWithPII" in log

    def test_log_contains_suppression_notice(self, caplog: pytest.LogCaptureFixture) -> None:
        """Log entry must state that SDK details are suppressed."""
        log = self._captured_log(caplog)
        assert "suppressed" in log.lower()


# ── 3. Reserved label enforcement ─────────────────────────────────────────────

class TestReservedLabelEnforcement:
    """classify_flag() must reject any allowed_variants containing reserved labels."""

    @pytest.mark.parametrize("reserved", sorted(_RESERVED_LABELS))
    def test_each_reserved_label_raises_value_error(self, reserved: str) -> None:
        """Every reserved label string individually causes a ValueError."""
        flag = make_flag(enabled=True, variant=reserved)
        with pytest.raises(ValueError) as exc_info:
            classify_flag(
                flag,
                feature_name=FEATURE_NAME,
                allowed_variants=frozenset({reserved, "treatment_a"}),
            )
        assert reserved in str(exc_info.value)

    def test_error_message_contains_reserved_label(self) -> None:
        flag = make_flag(enabled=True, variant="default")
        with pytest.raises(ValueError) as exc_info:
            classify_flag(
                flag,
                feature_name=FEATURE_NAME,
                allowed_variants=frozenset({"default", "treatment_a"}),
            )
        assert "default" in str(exc_info.value)

    def test_error_message_uses_word_reserved(self) -> None:
        flag = make_flag(enabled=True, variant="disabled")
        with pytest.raises(ValueError) as exc_info:
            classify_flag(
                flag,
                feature_name=FEATURE_NAME,
                allowed_variants=frozenset({"disabled"}),
            )
        assert "reserved" in str(exc_info.value).lower()

    def test_reserved_label_cannot_become_assigned_variant_label(self) -> None:
        """'default' in allowed_variants must not silently produce label='default' for ASSIGNED."""
        flag = make_flag(enabled=True, variant="default")
        with pytest.raises(ValueError):
            classify_flag(
                flag,
                feature_name=FEATURE_NAME,
                allowed_variants=frozenset({"default", "treatment_a"}),
            )

    def test_multiple_reserved_labels_all_reported(self) -> None:
        """When multiple reserved labels are present, all are named in the error."""
        flag = make_flag(enabled=True, variant="default")
        bad = frozenset({"default", "disabled", "treatment_a"})
        with pytest.raises(ValueError) as exc_info:
            classify_flag(flag, feature_name=FEATURE_NAME, allowed_variants=bad)
        msg = str(exc_info.value)
        assert "default" in msg
        assert "disabled" in msg

    def test_valid_allowed_variants_does_not_raise(self) -> None:
        """A clean allowed_variants set must succeed without raising."""
        flag = make_flag(enabled=True, variant="treatment_a")
        snap = classify_flag(
            flag,
            feature_name=FEATURE_NAME,
            allowed_variants=frozenset({"control", "treatment_a", "treatment_b"}),
        )
        assert snap.variant_label == "treatment_a"

    def test_empty_allowed_variants_does_not_raise(self) -> None:
        """An empty allowed_variants is valid (all variants become 'unrecognised')."""
        flag = make_flag(enabled=True, variant="treatment_a")
        snap = classify_flag(
            flag,
            feature_name=FEATURE_NAME,
            allowed_variants=frozenset(),
        )
        assert snap.variant_label == "unrecognised"

    def test_reserved_label_guard_fires_before_flag_inspection(self) -> None:
        """Guard must run regardless of flag state — even for a DefaultFlag."""
        from tests.helpers import make_default_flag
        flag = make_default_flag()
        with pytest.raises(ValueError):
            classify_flag(
                flag,
                feature_name=FEATURE_NAME,
                allowed_variants=frozenset({"default"}),
            )


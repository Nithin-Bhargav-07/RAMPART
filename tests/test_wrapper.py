"""Tests for the evaluate() wrapper function.

Uses unittest.mock to simulate Flagsmith SDK responses without real API calls.
Tests verify error propagation, exception chaining, context management, and
PII exclusion. SDK model objects (Flag, DefaultFlag) are real SDK instances.

Coverage
--------
Happy path
  - Returns correct snapshot for all four states
  - Calls get_identity_flags with transient=True
  - Passes traits to the SDK when provided
  - Stores snapshot in ContextVar
  - Identity not stored in snapshot

Error handling
  - FlagsmithFeatureDoesNotExistError → RampartFeatureNotFoundError
  - Exception is chained (__cause__)
  - SDK network/auth error → RampartEvaluationError
  - SDK error exception chained
  - Error message contains feature_name
  - No snapshot stored on any error path

Context management
  - Multiple evaluations accumulate in tuple order
  - clear_evaluations() resets to empty tuple
  - clear_evaluations() returns a ContextVar token
  - Evaluations isolated between independent context copies
"""

from __future__ import annotations

import contextvars
from unittest.mock import MagicMock

import pytest
from flagsmith.exceptions import FlagsmithFeatureDoesNotExistError

from rampart.exceptions import (
    RampartEvaluationError,
    RampartFeatureNotFoundError,
    SanitizedSDKError,
)
from rampart.snapshot import VariantState
from rampart.wrapper import (
    EvaluationCollector,
    clear_evaluations,
    evaluate,
    get_current_evaluations,
)
from tests.helpers import (
    ALLOWED_VARIANTS,
    FEATURE_NAME,
    IDENTITY,
    make_default_flag,
    make_experiment,
    make_flag,
)


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture(autouse=True)
def reset_context() -> None:
    """Reset ContextVar before and after every wrapper test."""
    clear_evaluations()
    yield
    clear_evaluations()


# ── Mock helpers ──────────────────────────────────────────────────────────────

def _client_returning(flag) -> MagicMock:
    """Mock Flagsmith client whose get_flag() returns the given flag."""
    client = MagicMock()
    flags_mock = MagicMock()
    flags_mock.get_flag.return_value = flag
    client.get_identity_flags.return_value = flags_mock
    return client


def _client_missing_feature() -> MagicMock:
    """Mock Flagsmith client whose get_flag() raises FlagsmithFeatureDoesNotExistError."""
    client = MagicMock()
    flags_mock = MagicMock()
    flags_mock.get_flag.side_effect = FlagsmithFeatureDoesNotExistError(FEATURE_NAME)
    client.get_identity_flags.return_value = flags_mock
    return client


def _client_sdk_error(exc: Exception) -> MagicMock:
    """Mock Flagsmith client whose get_identity_flags() raises the given exception."""
    client = MagicMock()
    client.get_identity_flags.side_effect = exc
    return client


# ── Happy path ────────────────────────────────────────────────────────────────

class TestEvaluateHappyPath:
    def test_assigned_variant_returns_correct_snapshot(self) -> None:
        flag = make_flag(enabled=True, variant="treatment_a")
        snap = evaluate(
            _client_returning(flag),
            feature_name=FEATURE_NAME,
            identity=IDENTITY,
            allowed_variants=ALLOWED_VARIANTS,
        )
        assert snap.state is VariantState.ASSIGNED
        assert snap.variant_label == "treatment_a"
        assert snap.feature_name == FEATURE_NAME
        assert snap.enabled is True

    def test_disabled_flag_returns_disabled_snapshot(self) -> None:
        flag = make_flag(enabled=False)
        snap = evaluate(
            _client_returning(flag),
            feature_name=FEATURE_NAME,
            identity=IDENTITY,
            allowed_variants=ALLOWED_VARIANTS,
        )
        assert snap.state is VariantState.DISABLED
        assert snap.variant_label == "disabled"

    def test_default_flag_returns_default_snapshot(self) -> None:
        flag = make_default_flag()
        snap = evaluate(
            _client_returning(flag),
            feature_name=FEATURE_NAME,
            identity=IDENTITY,
            allowed_variants=ALLOWED_VARIANTS,
        )
        assert snap.state is VariantState.DEFAULT
        assert snap.is_default is True

    def test_not_reported_flag_never_produces_control_label(self) -> None:
        flag = make_flag(enabled=True, variant=None)
        snap = evaluate(
            _client_returning(flag),
            feature_name=FEATURE_NAME,
            identity=IDENTITY,
            allowed_variants=ALLOWED_VARIANTS,
        )
        assert snap.state is VariantState.NOT_REPORTED
        assert snap.variant_label != "control"

    def test_unrecognised_variant_produces_unrecognised_label(self) -> None:
        flag = make_flag(enabled=True, variant="unknown_internal_z")
        snap = evaluate(
            _client_returning(flag),
            feature_name=FEATURE_NAME,
            identity=IDENTITY,
            allowed_variants=ALLOWED_VARIANTS,
        )
        assert snap.variant_label == "unrecognised"

    def test_calls_get_identity_flags_with_transient_true_no_traits(self) -> None:
        """Verify SDK is called with transient=True and empty traits by default."""
        flag = make_flag(enabled=True, variant="treatment_a")
        client = _client_returning(flag)
        evaluate(
            client,
            feature_name=FEATURE_NAME,
            identity=IDENTITY,
            allowed_variants=ALLOWED_VARIANTS,
        )
        client.get_identity_flags.assert_called_once_with(
            IDENTITY, traits={}, transient=True
        )

    def test_passes_traits_to_sdk_unmodified(self) -> None:
        """Traits must be passed through to the SDK for evaluation."""
        flag = make_flag(enabled=True, variant="treatment_a")
        client = _client_returning(flag)
        traits = {"plan": "pro", "region": "us-east"}
        evaluate(
            client,
            feature_name=FEATURE_NAME,
            identity=IDENTITY,
            allowed_variants=ALLOWED_VARIANTS,
            traits=traits,
        )
        client.get_identity_flags.assert_called_once_with(
            IDENTITY, traits={"plan": "pro", "region": "us-east"}, transient=True
        )

    def test_snapshot_stored_in_context(self) -> None:
        flag = make_flag(enabled=True, variant="treatment_a")
        snap = evaluate(
            _client_returning(flag),
            feature_name=FEATURE_NAME,
            identity=IDENTITY,
            allowed_variants=ALLOWED_VARIANTS,
        )
        assert get_current_evaluations() == (snap,)

    def test_identity_not_stored_in_snapshot(self) -> None:
        """Identity must not appear in any snapshot field value."""
        flag = make_flag(enabled=True, variant="treatment_a")
        snap = evaluate(
            _client_returning(flag),
            feature_name=FEATURE_NAME,
            identity=IDENTITY,
            allowed_variants=ALLOWED_VARIANTS,
        )
        import dataclasses
        all_values = str({f.name: getattr(snap, f.name) for f in dataclasses.fields(snap)})
        assert IDENTITY not in all_values, (
            f"Identity {IDENTITY!r} must not appear in any snapshot field: {all_values}"
        )

    def test_traits_not_stored_in_snapshot(self) -> None:
        """Traits must not appear in any snapshot field value."""
        flag = make_flag(enabled=True, variant="treatment_a")
        snap = evaluate(
            _client_returning(flag),
            feature_name=FEATURE_NAME,
            identity=IDENTITY,
            allowed_variants=ALLOWED_VARIANTS,
            traits={"plan": "enterprise_secret_plan"},
        )
        import dataclasses
        all_values = str({f.name: getattr(snap, f.name) for f in dataclasses.fields(snap)})
        assert "enterprise_secret_plan" not in all_values, (
            f"Trait value must not appear in any snapshot field: {all_values}"
        )

    def test_experiment_id_in_snapshot_from_flag(self) -> None:
        exp = make_experiment(id=42)
        flag = make_flag(enabled=True, variant="treatment_a", experiment=exp)
        snap = evaluate(
            _client_returning(flag),
            feature_name=FEATURE_NAME,
            identity=IDENTITY,
            allowed_variants=ALLOWED_VARIANTS,
        )
        assert snap.experiment_id == "42"


# ── Error handling ────────────────────────────────────────────────────────────

class TestEvaluateErrorHandling:
    def test_missing_feature_raises_rampart_error(self) -> None:
        with pytest.raises(RampartFeatureNotFoundError) as exc_info:
            evaluate(
                _client_missing_feature(),
                feature_name=FEATURE_NAME,
                identity=IDENTITY,
                allowed_variants=ALLOWED_VARIANTS,
            )
        assert exc_info.value.feature_name == FEATURE_NAME

    def test_missing_feature_chains_sdk_exception(self) -> None:
        """__cause__ must be the original FlagsmithFeatureDoesNotExistError."""
        with pytest.raises(RampartFeatureNotFoundError) as exc_info:
            evaluate(
                _client_missing_feature(),
                feature_name=FEATURE_NAME,
                identity=IDENTITY,
                allowed_variants=ALLOWED_VARIANTS,
            )
        assert isinstance(exc_info.value.__cause__, FlagsmithFeatureDoesNotExistError)

    def test_missing_feature_does_not_store_snapshot(self) -> None:
        with pytest.raises(RampartFeatureNotFoundError):
            evaluate(
                _client_missing_feature(),
                feature_name=FEATURE_NAME,
                identity=IDENTITY,
                allowed_variants=ALLOWED_VARIANTS,
            )
        assert get_current_evaluations() == ()

    def test_missing_feature_error_message_contains_feature_name(self) -> None:
        with pytest.raises(RampartFeatureNotFoundError) as exc_info:
            evaluate(
                _client_missing_feature(),
                feature_name=FEATURE_NAME,
                identity=IDENTITY,
                allowed_variants=ALLOWED_VARIANTS,
            )
        assert FEATURE_NAME in str(exc_info.value)

    def test_sdk_network_error_raises_evaluation_error(self) -> None:
        with pytest.raises(RampartEvaluationError) as exc_info:
            evaluate(
                _client_sdk_error(ConnectionError("connection timed out")),
                feature_name=FEATURE_NAME,
                identity=IDENTITY,
                allowed_variants=ALLOWED_VARIANTS,
            )
        assert exc_info.value.feature_name == FEATURE_NAME

    def test_sdk_error_chains_original_exception(self) -> None:
        """__cause__ must be a SanitizedSDKError while .cause preserves the original."""
        original = ConnectionError("connection timed out")
        with pytest.raises(RampartEvaluationError) as exc_info:
            evaluate(
                _client_sdk_error(original),
                feature_name=FEATURE_NAME,
                identity=IDENTITY,
                allowed_variants=ALLOWED_VARIANTS,
            )
        assert isinstance(exc_info.value.__cause__, SanitizedSDKError)
        assert exc_info.value.__cause__.original_type_name == "ConnectionError"
        assert exc_info.value.cause is original

    def test_sdk_error_does_not_store_snapshot(self) -> None:
        with pytest.raises(RampartEvaluationError):
            evaluate(
                _client_sdk_error(ConnectionError("timeout")),
                feature_name=FEATURE_NAME,
                identity=IDENTITY,
                allowed_variants=ALLOWED_VARIANTS,
            )
        assert get_current_evaluations() == ()

    def test_sdk_auth_error_raises_evaluation_error(self) -> None:
        with pytest.raises(RampartEvaluationError):
            evaluate(
                _client_sdk_error(PermissionError("403 Forbidden")),
                feature_name=FEATURE_NAME,
                identity=IDENTITY,
                allowed_variants=ALLOWED_VARIANTS,
            )

    def test_sdk_error_message_contains_feature_name(self) -> None:
        with pytest.raises(RampartEvaluationError) as exc_info:
            evaluate(
                _client_sdk_error(RuntimeError("internal server error")),
                feature_name=FEATURE_NAME,
                identity=IDENTITY,
                allowed_variants=ALLOWED_VARIANTS,
            )
        assert FEATURE_NAME in str(exc_info.value)

    def test_sdk_error_message_contains_exception_type(self) -> None:
        with pytest.raises(RampartEvaluationError) as exc_info:
            evaluate(
                _client_sdk_error(RuntimeError("boom")),
                feature_name=FEATURE_NAME,
                identity=IDENTITY,
                allowed_variants=ALLOWED_VARIANTS,
            )
        assert "RuntimeError" in str(exc_info.value)


# ── Context management ────────────────────────────────────────────────────────

class TestContextManagement:
    def test_initial_context_is_empty(self) -> None:
        assert get_current_evaluations() == ()

    def test_single_evaluation_stored(self) -> None:
        flag = make_flag(enabled=True, variant="treatment_a")
        snap = evaluate(
            _client_returning(flag),
            feature_name=FEATURE_NAME,
            identity=IDENTITY,
            allowed_variants=ALLOWED_VARIANTS,
        )
        assert get_current_evaluations() == (snap,)

    def test_multiple_evaluations_accumulate_in_order(self) -> None:
        flag = make_flag(enabled=True, variant="treatment_a")
        client = _client_returning(flag)
        snap1 = evaluate(client, feature_name="feature_x", identity=IDENTITY, allowed_variants=ALLOWED_VARIANTS)
        snap2 = evaluate(client, feature_name="feature_y", identity=IDENTITY, allowed_variants=ALLOWED_VARIANTS)
        assert get_current_evaluations() == (snap1, snap2)

    def test_clear_evaluations_resets_to_empty(self) -> None:
        flag = make_flag(enabled=True, variant="treatment_a")
        evaluate(
            _client_returning(flag),
            feature_name=FEATURE_NAME,
            identity=IDENTITY,
            allowed_variants=ALLOWED_VARIANTS,
        )
        clear_evaluations()
        assert get_current_evaluations() == ()

    def test_clear_evaluations_returns_context_var_token(self) -> None:
        """clear_evaluations() must return a ContextVar token for restoration."""
        token = clear_evaluations()
        assert isinstance(token, contextvars.Token)

    def test_evaluations_isolated_between_context_copies(self) -> None:
        """ContextVar state must not cross between independent copied contexts."""
        flag = make_flag(enabled=True, variant="treatment_a")
        # Evaluate in the current context.
        evaluate(
            _client_returning(flag),
            feature_name=FEATURE_NAME,
            identity=IDENTITY,
            allowed_variants=ALLOWED_VARIANTS,
        )
        assert len(get_current_evaluations()) == 1

        # Create a copy of the current context (simulates a new ASGI task).
        # Changes inside ctx.run() affect only the copy, not the original.
        ctx = contextvars.copy_context()
        ctx.run(clear_evaluations)
        result_in_copy = ctx.run(get_current_evaluations)

        # The copy was cleared.
        assert result_in_copy == ()
        # The original context is unaffected.
        assert len(get_current_evaluations()) == 1

    def test_error_path_does_not_add_partial_snapshot(self) -> None:
        """An exception during evaluation must leave the context unchanged."""
        flag = make_flag(enabled=True, variant="treatment_a")
        # First, store one good snapshot.
        evaluate(
            _client_returning(flag),
            feature_name=FEATURE_NAME,
            identity=IDENTITY,
            allowed_variants=ALLOWED_VARIANTS,
        )
        assert len(get_current_evaluations()) == 1

        # Now trigger an SDK error.
        with pytest.raises(RampartEvaluationError):
            evaluate(
                _client_sdk_error(RuntimeError("boom")),
                feature_name="other_feature",
                identity=IDENTITY,
                allowed_variants=ALLOWED_VARIANTS,
            )

        # Context must still have exactly 1 snapshot (not a partial second one).
        assert len(get_current_evaluations()) == 1


# ── EvaluationCollector tests ─────────────────────────────────────────────────

class TestEvaluationCollector:
    """Unit tests for EvaluationCollector lifecycle and thread safety."""

    def test_empty_collector_returns_empty_tuple(self) -> None:
        collector = EvaluationCollector()
        assert collector.get_snapshots() == ()
        assert collector.is_finalized is False

    def test_record_appends_snapshots(self) -> None:
        collector = EvaluationCollector()
        flag = make_flag(enabled=True, variant="treatment_a")
        snap = evaluate(
            _client_returning(flag),
            feature_name=FEATURE_NAME,
            identity=IDENTITY,
            allowed_variants=ALLOWED_VARIANTS,
        )
        collector.record(snap)
        assert collector.get_snapshots() == (snap,)

    def test_get_snapshots_returns_immutable_tuple(self) -> None:
        collector = EvaluationCollector()
        snaps = collector.get_snapshots()
        assert isinstance(snaps, tuple)

    def test_finalize_freezes_collector_and_returns_snapshots(self) -> None:
        collector = EvaluationCollector()
        flag = make_flag(enabled=True, variant="treatment_a")
        snap = evaluate(
            _client_returning(flag),
            feature_name=FEATURE_NAME,
            identity=IDENTITY,
            allowed_variants=ALLOWED_VARIANTS,
        )
        collector.record(snap)
        final = collector.finalize()
        assert final == (snap,)
        assert collector.is_finalized is True

    def test_record_after_finalize_raises_runtime_error(self) -> None:
        collector = EvaluationCollector()
        collector.finalize()
        flag = make_flag(enabled=True, variant="treatment_a")
        snap = evaluate(
            _client_returning(flag),
            feature_name=FEATURE_NAME,
            identity=IDENTITY,
            allowed_variants=ALLOWED_VARIANTS,
        )
        with pytest.raises(RuntimeError, match="finalized"):
            collector.record(snap)

    def test_thread_safe_concurrent_record(self) -> None:
        import concurrent.futures
        collector = EvaluationCollector()
        flag = make_flag(enabled=True, variant="treatment_a")
        snap = evaluate(
            _client_returning(flag),
            feature_name=FEATURE_NAME,
            identity=IDENTITY,
            allowed_variants=ALLOWED_VARIANTS,
        )

        def worker() -> None:
            for _ in range(50):
                collector.record(snap)

        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as executor:
            futures = [executor.submit(worker) for _ in range(8)]
            for f in futures:
                f.result()

        assert len(collector.get_snapshots()) == 400



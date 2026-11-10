"""Shared pytest fixtures for RAMPART tests."""

from __future__ import annotations

import pytest

from rampart.wrapper import clear_evaluations


@pytest.fixture(autouse=False)
def reset_evaluation_context() -> None:
    """Reset ContextVar before and after each test that requests it.

    Not autouse: only tests that explicitly request this fixture (or test
    classes that declare it) will have their context reset. Snapshot tests
    do not touch the ContextVar and do not need it.
    """
    clear_evaluations()
    yield
    clear_evaluations()


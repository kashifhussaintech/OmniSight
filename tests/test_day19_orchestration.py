"""Tests for OmniSight Day 19 Recovery Orchestration."""

import pytest

from src.recovery_orchestrator import orchestrate_recovery


def test_passed_execution():
    result = orchestrate_recovery({
        "test": "Login Test",
        "status": "passed",
    })

    assert result["orchestration_status"] == "no_recovery_needed"
    assert result["analysis"]["category"] == "none"
    assert result["automated_recovery_executed"] is False


def test_locator_failure():
    result = orchestrate_recovery({
        "test": "Login Test",
        "status": "failed",
        "error": "locator not found",
    })

    assert result["analysis"]["category"] == "locator_failure"
    assert result["recommendation"]["strategy"] == "semantic_locator_recovery"
    assert result["orchestration_status"] == "awaiting_validation"
    assert result["repair_verified"] is False


def test_timeout_failure():
    result = orchestrate_recovery({
        "status": "failed",
        "error": "Timeout exceeded",
    })

    assert result["analysis"]["category"] == "timeout"
    assert result["orchestration_status"] == "manual_review_required"


def test_browser_failure():
    result = orchestrate_recovery({
        "status": "error",
        "error": "Browser closed unexpectedly",
    })

    assert result["analysis"]["category"] == "browser_error"
    assert result["orchestration_status"] == "manual_review_required"


def test_assertion_failure():
    result = orchestrate_recovery({
        "status": "failed",
        "error": "Assertion failed",
    })

    assert result["analysis"]["category"] == "assertion_failure"
    assert result["orchestration_status"] == "manual_review_required"


def test_unknown_failure():
    result = orchestrate_recovery({
        "status": "failed",
        "error": "Unexpected execution issue",
    })

    assert result["analysis"]["category"] == "unknown"
    assert result["orchestration_status"] == "manual_review_required"


def test_invalid_input():
    with pytest.raises(TypeError):
        orchestrate_recovery("invalid")


@pytest.mark.parametrize(
    "status,error",
    [
        ("failed", "locator not found"),
        ("failed", "Timeout exceeded"),
        ("error", "Browser closed"),
        ("failed", "Assertion failed"),
        ("failed", "Unknown error"),
    ],
)
def test_automated_recovery_never_executes(status, error):
    result = orchestrate_recovery({
        "status": status,
        "error": error,
    })

    assert result["automated_recovery_executed"] is False
    assert result["repair_verified"] is False
    assert result["recommendation"]["automated_recovery_allowed"] is False

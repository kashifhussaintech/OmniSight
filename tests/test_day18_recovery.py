"""Automated tests for OmniSight Day 18 recovery recommendations."""

import pytest

from src.recovery_recommender import recommend_recovery


@pytest.mark.parametrize(
    "category, expected_strategy",
    [
        ("locator_failure", "semantic_locator_recovery"),
        ("timeout", "synchronization_diagnostics"),
        ("browser_error", "browser_environment_diagnostics"),
        ("assertion_failure", "assertion_diagnostics"),
        ("unknown", "collect_additional_evidence"),
        ("none", "no_action"),
    ],
)
def test_recovery_strategy_mapping(category, expected_strategy):
    result = recommend_recovery({"category": category})

    assert result["strategy"] == expected_strategy
    assert result["category"] == category


def test_locator_failure_is_potentially_recoverable():
    result = recommend_recovery({
        "category": "locator_failure",
        "confidence": 0.85,
    })

    assert result["potentially_recoverable"] is True
    assert result["diagnostic_confidence"] == 0.85


@pytest.mark.parametrize(
    "category",
    [
        "locator_failure",
        "timeout",
        "browser_error",
        "assertion_failure",
        "unknown",
    ],
)
def test_automated_recovery_is_disabled(category):
    result = recommend_recovery({"category": category})

    assert result["automated_recovery_allowed"] is False


@pytest.mark.parametrize(
    "category",
    [
        "locator_failure",
        "timeout",
        "browser_error",
        "assertion_failure",
        "unknown",
    ],
)
def test_failure_recovery_requires_validation(category):
    result = recommend_recovery({"category": category})

    assert result["requires_outcome_validation"] is True
    assert len(result["validation"]) > 0


def test_passed_execution_requires_no_recovery():
    result = recommend_recovery({"category": "none"})

    assert result["strategy"] == "no_action"
    assert result["automated_recovery_allowed"] is False
    assert result["requires_outcome_validation"] is False


def test_invalid_input_raises_type_error():
    with pytest.raises(TypeError):
        recommend_recovery("locator_failure")


def test_missing_category_uses_unknown_strategy():
    result = recommend_recovery({})

    assert result["strategy"] == "collect_additional_evidence"


def test_unrecognized_category_uses_safe_fallback():
    result = recommend_recovery({"category": "unexpected_failure"})

    assert result["strategy"] == "collect_additional_evidence"
    assert result["automated_recovery_allowed"] is False


def test_recommendation_preserves_diagnostic_confidence():
    result = recommend_recovery({
        "category": "timeout",
        "confidence": 0.72,
    })

    assert result["diagnostic_confidence"] == 0.72
def test_recovery_api_locator_failure(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient
    from src.api import app
    from src import run_history

    monkeypatch.setattr(
        run_history,
        "DB_PATH",
        tmp_path / "day18_recovery.db",
    )

    run_id = run_history.save_run(
        {
            "test": "Day 18 Locator Failure",
            "status": "failed",
        },
        0.25,
        error="locator not found",
    )

    response = TestClient(app).get(
        f"/api/history/runs/{run_id}/recovery"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["run_id"] == run_id
    assert data["analysis"]["category"] == "locator_failure"
    assert data["recovery"]["strategy"] == "semantic_locator_recovery"
    assert data["recovery"]["automated_recovery_allowed"] is False
    assert data["recovery"]["requires_outcome_validation"] is True


def test_recovery_api_passed_execution(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient
    from src.api import app
    from src import run_history

    monkeypatch.setattr(
        run_history,
        "DB_PATH",
        tmp_path / "day18_passed.db",
    )

    run_id = run_history.save_run(
        {
            "test": "Day 18 Passed Execution",
            "status": "passed",
        },
        0.15,
    )

    response = TestClient(app).get(
        f"/api/history/runs/{run_id}/recovery"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["analysis"]["category"] == "none"
    assert data["recovery"]["strategy"] == "no_action"
    assert data["recovery"]["automated_recovery_allowed"] is False


def test_recovery_api_missing_run(monkeypatch):
    from fastapi.testclient import TestClient
    from src.api import app

    monkeypatch.setattr("src.api.get_run", lambda run_id: None)

    response = TestClient(app).get(
        "/api/history/runs/999999999/recovery"
    )

    assert response.status_code == 404


def test_recovery_api_invalid_run():
    from fastapi.testclient import TestClient
    from src.api import app

    response = TestClient(app).get(
        "/api/history/runs/0/recovery"
    )

    assert response.status_code == 422

"""Day 20 tests for the Recovery Orchestration API."""

from fastapi.testclient import TestClient

from src.api import app
from src import run_history


client = TestClient(app)


def test_orchestration_api_locator_failure(tmp_path, monkeypatch):
    monkeypatch.setattr(
        run_history,
        "DB_PATH",
        tmp_path / "day20_failed.db",
    )

    run_id = run_history.save_run(
        {
            "test": "Day 20 Locator Failure",
            "status": "failed",
        },
        0.25,
        error="locator not found",
    )

    response = client.get(
        f"/api/history/runs/{run_id}/orchestration"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["run_id"] == run_id
    assert data["analysis"]["category"] == "locator_failure"
    assert data["orchestration_status"] == "awaiting_validation"
    assert data["automated_recovery_executed"] is False
    assert data["repair_verified"] is False


def test_orchestration_api_passed_run(tmp_path, monkeypatch):
    monkeypatch.setattr(
        run_history,
        "DB_PATH",
        tmp_path / "day20_passed.db",
    )

    run_id = run_history.save_run(
        {
            "test": "Day 20 Passed Test",
            "status": "passed",
        },
        0.15,
    )

    response = client.get(
        f"/api/history/runs/{run_id}/orchestration"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["orchestration_status"] == "no_recovery_needed"
    assert data["automated_recovery_executed"] is False


def test_orchestration_api_missing_run(monkeypatch):
    monkeypatch.setattr(
        "src.api.get_run",
        lambda run_id: None,
    )

    response = client.get(
        "/api/history/runs/999999999/orchestration"
    )

    assert response.status_code == 404


def test_orchestration_api_invalid_run():
    response = client.get(
        "/api/history/runs/0/orchestration"
    )

    assert response.status_code == 422

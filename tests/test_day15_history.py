import pytest
from fastapi.testclient import TestClient

from src.api import app
from src import run_history


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(
        run_history,
        "DB_PATH",
        tmp_path / "day15_history.sqlite3",
    )

    return TestClient(app)


@pytest.fixture
def sample_runs(client):
    passed_id = run_history.save_run(
        {
            "test": "Login Test",
            "status": "passed",
            "strategy": "primary",
            "expected": "Dashboard visible",
            "observed": "Dashboard visible",
            "repaired": None,
        },
        1.25,
    )

    failed_id = run_history.save_run(
        {
            "test": "Checkout Test",
            "status": "failed",
            "strategy": "fallback",
            "expected": "Payment successful",
            "observed": "Payment rejected",
            "repaired": False,
        },
        2.5,
    )

    return passed_id, failed_id


def test_get_individual_run(client, sample_runs):
    passed_id, _ = sample_runs

    response = client.get(
        f"/api/history/runs/{passed_id}"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == passed_id
    assert data["test_name"] == "Login Test"
    assert data["status"] == "passed"
    assert data["expected"] == "Dashboard visible"
    assert data["observed"] == "Dashboard visible"
    assert data["repaired"] is None


def test_filter_passed_runs(client, sample_runs):
    response = client.get(
        "/api/history/runs?status=passed"
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1
    assert data[0]["status"] == "passed"


def test_filter_failed_runs(client, sample_runs):
    response = client.get(
        "/api/history/runs?status=failed"
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1
    assert data[0]["test_name"] == "Checkout Test"
    assert data[0]["repaired"] is False


def test_nonexistent_run_returns_404(client):
    response = client.get(
        "/api/history/runs/999999"
    )

    assert response.status_code == 404


def test_invalid_status_returns_422(client):
    response = client.get(
        "/api/history/runs?status=invalid"
    )

    assert response.status_code == 422


def test_invalid_run_id_returns_422(client):
    response = client.get(
        "/api/history/runs/0"
    )

    assert response.status_code == 422


def test_filtered_history_preserves_metrics(client, sample_runs):
    response = client.get(
        "/api/history/metrics"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 2
    assert data["passed"] == 1
    assert data["failed"] == 1
    assert data["unknown_repairs"] == 1
    assert data["confirmed_repairs"] == 0

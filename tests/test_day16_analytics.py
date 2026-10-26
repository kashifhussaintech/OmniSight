"""Tests for Day 16 execution analytics."""

from datetime import datetime, timezone
import sqlite3

import pytest
from fastapi.testclient import TestClient

from src.api import app
from src import run_history
from src.analytics import execution_analytics


@pytest.fixture
def isolated_history(tmp_path, monkeypatch):
    database = tmp_path / "analytics_test.sqlite3"
    monkeypatch.setattr(run_history, "DB_PATH", database)
    run_history.initialize()
    return database


def test_analytics_empty_history(isolated_history):
    result = execution_analytics(days=7)

    assert result["period_days"] == 7
    assert len(result["daily_trend"]) == 7
    assert result["summary"]["total"] == 0
    assert result["summary"]["pass_rate"] == 0
    assert result["summary"]["average_duration"] == 0


def test_analytics_calculations(isolated_history):
    run_history.save_run(
        {"test": "Passed Test", "status": "passed", "repaired": True},
        2.0,
    )
    run_history.save_run(
        {"test": "Failed Test", "status": "failed", "repaired": False},
        4.0,
    )
    run_history.save_run(
        {"test": "Error Test", "status": "error"},
        6.0,
    )

    result = execution_analytics(days=7)
    summary = result["summary"]

    assert summary["total"] == 3
    assert summary["passed"] == 1
    assert summary["failed"] == 1
    assert summary["errors"] == 1
    assert summary["pass_rate"] == 33.3
    assert summary["average_duration"] == 4.0
    assert summary["confirmed_repairs"] == 1

    today = datetime.now(timezone.utc).date().isoformat()
    today_data = next(
        item for item in result["daily_trend"]
        if item["date"] == today
    )

    assert today_data["total"] == 3
    assert today_data["pass_rate"] == 33.3
    assert today_data["average_duration"] == 4.0


def test_analytics_excludes_old_executions(isolated_history):
    run_history.save_run(
        {"test": "Old Test", "status": "passed"},
        2.0,
    )

    with sqlite3.connect(isolated_history) as connection:
        connection.execute(
            "UPDATE runs SET created_at = ?",
            ("2020-01-01T00:00:00+00:00",),
        )

    result = execution_analytics(days=7)

    assert result["summary"]["total"] == 0


@pytest.mark.parametrize("days", [0, -1, 366])
def test_invalid_analytics_period(days, isolated_history):
    with pytest.raises(ValueError):
        execution_analytics(days=days)


def test_analytics_api(isolated_history):
    client = TestClient(app)

    response = client.get("/api/analytics/executions?days=7")

    assert response.status_code == 200
    assert response.json()["period_days"] == 7
    assert len(response.json()["daily_trend"]) == 7


@pytest.mark.parametrize("days", [0, -1, 366, "invalid"])
def test_analytics_api_rejects_invalid_days(days, isolated_history):
    client = TestClient(app)

    response = client.get(f"/api/analytics/executions?days={days}")

    assert response.status_code == 422

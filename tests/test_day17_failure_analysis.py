from src.failure_analysis import analyze_failure


def test_locator_failure():
    result = analyze_failure({
        "status": "error",
        "error": "Timeout 30000ms exceeded while waiting for locator",
    })
    assert result["category"] == "locator_failure"
    assert result["severity"] == "high"


def test_timeout_failure():
    result = analyze_failure({
        "status": "error",
        "error": "Navigation timed out after 30000ms",
    })
    assert result["category"] == "timeout"


def test_browser_failure():
    result = analyze_failure({
        "status": "error",
        "error": "Browser has been closed",
    })
    assert result["category"] == "browser_error"


def test_assertion_failure():
    result = analyze_failure({
        "status": "failed",
        "expected": "Success",
        "observed": "Failure",
    })
    assert result["category"] == "assertion_failure"


def test_passed_execution():
    result = analyze_failure({
        "status": "passed",
        "expected": "Success",
        "observed": "Success",
    })
    assert result["category"] == "none"
    assert result["severity"] == "none"


def test_unknown_failure():
    result = analyze_failure({
        "status": "error",
        "error": "Unexpected internal problem",
    })
    assert result["category"] == "unknown"


def test_failure_evidence():
    result = analyze_failure({
        "status": "failed",
        "expected": "Dashboard loaded",
        "observed": "Blank screen",
    })
    assert result["evidence"]
    assert any("Dashboard loaded" in item for item in result["evidence"])


def test_analysis_api_success(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient
    from src.api import app
    from src import run_history

    monkeypatch.setattr(
        run_history,
        "DB_PATH",
        tmp_path / "day17_test.db",
    )

    run_id = run_history.save_run(
        {
            "test": "Day 17 Failure Test",
            "status": "failed",
            "expected": "Success",
            "observed": "Failure",
        },
        0.25,
    )

    client = TestClient(app)
    response = client.get(
        f"/api/history/runs/{run_id}/analysis"
    )

    assert response.status_code == 200

    data = response.json()
    assert data["run_id"] == run_id
    assert data["analysis"]["category"] == "assertion_failure"
    assert data["analysis"]["severity"] == "medium"


def test_analysis_api_missing_run():
    from fastapi.testclient import TestClient
    from src.api import app

    client = TestClient(app)
    response = client.get("/api/history/runs/999999999/analysis")

    assert response.status_code == 404


def test_analysis_api_invalid_run():
    from fastapi.testclient import TestClient
    from src.api import app

    client = TestClient(app)
    response = client.get("/api/history/runs/0/analysis")

    assert response.status_code == 422

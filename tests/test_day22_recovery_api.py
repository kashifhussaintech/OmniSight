from fastapi.testclient import TestClient

from src.api import app
from src import run_history


client = TestClient(app)


def test_recovery_metadata_persists_through_api(tmp_path, monkeypatch):
    monkeypatch.setattr(
        run_history,
        "DB_PATH",
        tmp_path / "day22_recovery.sqlite3",
    )

    recovery_result = {
        "test": "Day 22 Semantic Recovery",
        "status": "passed",
        "strategy": "semantic",
        "healed": True,
        "repair_verified": True,
        "repair_reason": "Observed outcome matches expected outcome.",
        "confidence": 1.0,
        "explanation": "Element selected using semantic DOM matching.",
        "expected": "Success",
        "observed": "Success",
    }

    monkeypatch.setattr(
        "src.browser_service.run_demo_test",
        lambda correlation_id: {
            **recovery_result,
            "correlation_id": correlation_id,
        },
    )

    response = client.post("/api/tests/run")

    assert response.status_code == 200

    result = response.json()
    run_id = result["run_id"]
    correlation_id = result["correlation_id"]

    assert correlation_id
    assert result["strategy"] == "semantic"
    assert result["healed"] is True
    assert result["repair_verified"] is True
    assert result["confidence"] == 1.0
    assert result["explanation"] == recovery_result["explanation"]

    history_response = client.get(
        f"/api/history/runs/{run_id}"
    )

    assert history_response.status_code == 200

    history = history_response.json()

    assert history["correlation_id"] == correlation_id
    assert history["healed"] is True
    assert history["repair_verified"] is True
    assert history["confidence"] == 1.0
    assert history["explanation"] == recovery_result["explanation"]
    assert history["repair_reason"] == recovery_result["repair_reason"]
    assert history["repaired"] is True

    recent_response = client.get("/api/history/runs")

    assert recent_response.status_code == 200
    assert recent_response.json()[0]["id"] == run_id
    assert recent_response.json()[0]["strategy"] == "semantic"

from fastapi.testclient import TestClient

from src.api import app


client = TestClient(app)


def test_health_endpoint():
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_project_endpoint():
    response = client.get("/api/project")

    assert response.status_code == 200
    assert response.json()["name"] == "OmniSight"


def test_automation_endpoint():
    response = client.post("/api/tests/run")

    assert response.status_code == 200

    result = response.json()

    assert result["test"] == "OmniSight Demo"
    assert result["status"] == "passed"
    assert result["strategy"] in {"primary", "role", "fallback"}
    assert result["observed"] == result["expected"]

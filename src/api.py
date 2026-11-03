from src.recovery_recommender import recommend_recovery
from src.failure_analysis import analyze_failure
from src.analytics import execution_analytics
from time import perf_counter
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Query

from src.run_history import (
    get_run,
    metrics,
    recent_runs,
    save_run,
)

app = FastAPI(
    title="OmniSight API",
    description="AI-Powered Multimodal UI Self-Healing Platform",
    version="0.1.0",
)


@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "service": "OmniSight Backend",
    }


@app.get("/api/project")
def project_info():
    return {
        "name": "OmniSight",
        "domain": "Multimodal AI & Autonomous RPA",
        "features": [
            "Browser Automation",
            "Self-Healing Locators",
            "DOM Discovery",
            "Visual UI Testing",
            "AI-Powered Analysis",
        ],
        "version": "0.1.0",
    }


@app.post("/api/tests/run")
def run_automation_test():
    from src.browser_service import run_demo_test

    correlation_id = str(uuid4())
    started = perf_counter()

    try:
        result = run_demo_test(correlation_id=correlation_id)

    except Exception as exc:
        duration = round(perf_counter() - started, 3)

        save_run(
            {
                "test": "OmniSight Demo",
                "status": "error",
                "correlation_id": correlation_id,
            },
            duration,
            error=str(exc),
        )

        raise

    duration = round(perf_counter() - started, 3)

    result["correlation_id"] = correlation_id
    run_id = save_run(result, duration)

    return {
        **result,
        "duration_seconds": duration,
        "run_id": run_id,
    }


@app.get("/api/history/runs")
def get_run_history(
    limit: int = Query(default=30, ge=1, le=100),
    status: str | None = Query(
        default=None,
        pattern="^(passed|failed|error)$",
    ),
):
    return recent_runs(limit=limit, status=status)


@app.get("/api/history/metrics")
def get_run_metrics():
    return metrics()


@app.get("/api/history/runs/{run_id}")
def get_run_details(run_id: int):
    if run_id < 1:
        raise HTTPException(
            status_code=422,
            detail="Run ID must be positive",
        )

    run = get_run(run_id)

    if run is None:
        raise HTTPException(
            status_code=404,
            detail="Test execution not found",
        )

    return run


@app.get("/api/analytics/executions")
def get_execution_analytics(
    days: int = Query(default=30, ge=1, le=365),
):
    return execution_analytics(days=days)


@app.get("/api/history/runs/{run_id}/analysis")
def get_run_failure_analysis(run_id: int):
    if run_id < 1:
        raise HTTPException(
            status_code=422,
            detail="Run ID must be positive",
        )

    run = get_run(run_id)

    if run is None:
        raise HTTPException(
            status_code=404,
            detail="Test execution not found",
        )

    return {
        "run_id": run_id,
        "test_name": run["test_name"],
        "status": run["status"],
        "analysis": analyze_failure(run),
    }
@app.get("/api/history/runs/{run_id}/recovery")
def get_run_recovery_recommendation(run_id: int):
    """Return failure analysis and safe recovery recommendations."""

    if run_id < 1:
        raise HTTPException(
            status_code=422,
            detail="Run ID must be positive",
        )

    run = get_run(run_id)

    if run is None:
        raise HTTPException(
            status_code=404,
            detail="Test execution not found",
        )

    analysis = analyze_failure(run)
    recommendation = recommend_recovery(analysis)

    return {
        "run_id": run_id,
        "test_name": run["test_name"],
        "status": run["status"],
        "analysis": analysis,
        "recovery": recommendation,
    }
@app.get("/api/history/runs/{run_id}/orchestration")
def get_run_orchestration(run_id: int):
    """Return the safe recovery orchestration decision for a test run."""

    from src.recovery_orchestrator import orchestrate_recovery

    if run_id < 1:
        raise HTTPException(
            status_code=422,
            detail="Run ID must be positive",
        )

    run = get_run(run_id)

    if run is None:
        raise HTTPException(
            status_code=404,
            detail="Test execution not found",
        )

    return {
        "run_id": run_id,
        **orchestrate_recovery(run),
    }

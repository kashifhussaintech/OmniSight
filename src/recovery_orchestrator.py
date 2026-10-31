"""Recovery orchestration for OmniSight.

Coordinates failure analysis and recovery recommendations without
authorizing or executing automated repairs.
"""

from typing import Any

from src.failure_analysis import analyze_failure
from src.recovery_recommender import recommend_recovery


def orchestrate_recovery(run: dict[str, Any]) -> dict[str, Any]:
    """Analyze a test run and prepare a safe recovery decision."""

    if not isinstance(run, dict):
        raise TypeError("Test run must be a dictionary.")

    analysis = analyze_failure(run)
    recommendation = recommend_recovery(analysis)

    category = analysis["category"]

    if category == "none":
        status = "no_recovery_needed"
        next_step = "Test passed. No corrective action required."

    elif recommendation.get("potentially_recoverable", False):
        status = "awaiting_validation"
        next_step = (
            "Inspect current DOM evidence, evaluate a safe replacement "
            "locator, and validate the outcome before accepting recovery."
        )

    else:
        status = "manual_review_required"
        next_step = recommendation["action"]

    return {
        "test": run.get("test"),
        "original_status": run.get("status"),
        "analysis": analysis,
        "recommendation": recommendation,
        "orchestration_status": status,
        "automated_recovery_executed": False,
        "repair_verified": False,
        "next_step": next_step,
    }

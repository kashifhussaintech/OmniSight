"""Safe, evidence-based recovery recommendations for OmniSight."""

from typing import Any


RECOVERY_STRATEGIES = {
    "locator_failure": {
        "strategy": "semantic_locator_recovery",
        "action": "Discover and evaluate alternative DOM locators.",
        "reason": (
            "The original locator may no longer identify the intended element."
        ),
        "automated_recovery_allowed": True,
        "validation": [
            "Confirm the candidate is unique, visible, and enabled.",
            "Verify its identity using current DOM evidence.",
            "Validate the outcome before accepting the repair.",
        ],
    },
    "timeout": {
        "strategy": "synchronization_diagnostics",
        "action": "Inspect page readiness, visibility, and network activity.",
        "reason": "The operation exceeded its allowed execution time.",
        "automated_recovery_allowed": False,
        "validation": [
            "Check whether the page loaded successfully.",
            "Inspect element visibility and readiness.",
            "Identify slow or failed network requests.",
        ],
    },
    "browser_error": {
        "strategy": "browser_environment_diagnostics",
        "action": "Inspect browser installation and execution environment.",
        "reason": "The browser or page may have become unavailable.",
        "automated_recovery_allowed": False,
        "validation": [
            "Verify browser installation.",
            "Inspect browser launch configuration.",
            "Check browser and page lifecycle events.",
        ],
    },
    "assertion_failure": {
        "strategy": "assertion_diagnostics",
        "action": "Compare expected and observed application behavior.",
        "reason": "The observed outcome did not match the expected result.",
        "automated_recovery_allowed": False,
        "validation": [
            "Compare expected and observed values.",
            "Inspect application state.",
            "Confirm the original assertion remains valid.",
        ],
    },
    "unknown": {
        "strategy": "collect_additional_evidence",
        "action": "Collect additional diagnostic evidence.",
        "reason": "The available evidence is insufficient for recovery.",
        "automated_recovery_allowed": False,
        "validation": [
            "Capture a screenshot.",
            "Collect a DOM snapshot.",
            "Inspect browser console logs and exception traces.",
        ],
    },
}


def recommend_recovery(analysis: dict[str, Any]) -> dict[str, Any]:
    """Recommend a recovery strategy without executing any actions."""

    if not isinstance(analysis, dict):
        raise TypeError("Failure analysis must be a dictionary.")

    category = str(analysis.get("category") or "unknown").lower()
    confidence = analysis.get("confidence", 0.0)

    if category == "none":
        return {
            "category": "none",
            "strategy": "no_action",
            "action": "No recovery required.",
            "reason": "The test execution passed.",
            "automated_recovery_allowed": False,
            "requires_outcome_validation": False,
            "validation": [],
        }

    recommendation = RECOVERY_STRATEGIES.get(
        category,
        RECOVERY_STRATEGIES["unknown"],
    )

    # A diagnosis alone cannot authorize an automated repair.
    # Confidence is diagnostic evidence, not repair authorization.
    return {
        "category": category,
        "strategy": recommendation["strategy"],
        "action": recommendation["action"],
        "reason": recommendation["reason"],
        "automated_recovery_allowed": False,
        "potentially_recoverable": recommendation[
            "automated_recovery_allowed"
        ],
        "diagnostic_confidence": confidence,
        "requires_outcome_validation": True,
        "validation": list(recommendation["validation"]),
    }
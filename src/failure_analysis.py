"""Evidence-based failure diagnostics for OmniSight."""

import re


FAILURE_RULES = [
    {
        "category": "locator_failure",
        "patterns": [
            r"no element matches",
            r"strict mode violation",
            r"locator.*not found",
            r"waiting for locator",
            r"element.*not found",
        ],
        "cause": "The target element could not be located reliably.",
        "recommendation": (
            "Inspect the current DOM and verify the target element's "
            "role, accessible name, and stable attributes. "
            "Review alternative locators before attempting a repair."
        ),
    },
    {
        "category": "timeout",
        "patterns": [
            r"timeout",
            r"timed out",
            r"exceeded.*ms",
        ],
        "cause": "The operation did not complete within the allowed time.",
        "recommendation": (
            "Check page loading, network requests, element visibility, "
            "and synchronization conditions before increasing timeouts."
        ),
    },
    {
        "category": "browser_error",
        "patterns": [
            r"browser.*closed",
            r"target.*closed",
            r"page.*closed",
            r"browser.*launch",
            r"executable doesn't exist",
        ],
        "cause": "The browser or page became unavailable during execution.",
        "recommendation": (
            "Verify browser installation, launch configuration, "
            "resource availability, and page lifecycle handling."
        ),
    },
    {
        "category": "assertion_failure",
        "patterns": [
            r"assertion",
            r"expected.*received",
            r"expected.*actual",
            r"expect\(.*\)",
        ],
        "cause": "The observed application behavior did not satisfy an assertion.",
        "recommendation": (
            "Compare expected and observed values, inspect application "
            "state, and confirm the test expectation is still valid."
        ),
    },
]


def analyze_failure(run):
    """Classify a recorded execution using available evidence."""

    status = str(run.get("status") or "").lower()

    if status == "passed":
        return {
            "category": "none",
            "severity": "none",
            "confidence": 1.0,
            "cause": "The test execution passed.",
            "recommendation": "No corrective action is required.",
            "evidence": [],
        }

    error = str(run.get("error") or "")
    expected = str(run.get("expected") or "")
    observed = str(run.get("observed") or "")

    evidence = []

    if error:
        evidence.append(f"Execution error: {error[:500]}")

    if expected:
        evidence.append(f"Expected: {expected[:250]}")

    if observed:
        evidence.append(f"Observed: {observed[:250]}")

    for rule in FAILURE_RULES:
        if any(
            re.search(pattern, error, flags=re.IGNORECASE)
            for pattern in rule["patterns"]
        ):
            return {
                "category": rule["category"],
                "severity": "high" if status == "error" else "medium",
                "confidence": 0.85,
                "cause": rule["cause"],
                "recommendation": rule["recommendation"],
                "evidence": evidence,
            }

    if expected and observed and expected != observed:
        return {
            "category": "assertion_failure",
            "severity": "medium",
            "confidence": 0.95,
            "cause": "The recorded expected and observed results differ.",
            "recommendation": (
                "Inspect the application response and confirm whether "
                "the test expectation or application behavior is incorrect."
            ),
            "evidence": evidence,
        }

    return {
        "category": "unknown",
        "severity": "high" if status == "error" else "medium",
        "confidence": 0.0,
        "cause": "The available evidence is insufficient to identify the failure.",
        "recommendation": (
            "Collect a screenshot, DOM snapshot, browser console logs, "
            "and a detailed exception trace for further investigation."
        ),
        "evidence": evidence,
    }

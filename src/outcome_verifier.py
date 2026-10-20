from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class VerificationResult:
    passed: bool
    expected: Any
    observed: Any
    reason: str


def verify_outcome(observed, expected):
    return observed == expected


def validate_outcome(observed, expected):
    passed = verify_outcome(observed, expected)

    return VerificationResult(
        passed=passed,
        expected=expected,
        observed=observed,
        reason=(
            "Observed outcome matches expected outcome."
            if passed
            else "Observed outcome does not match expected outcome."
        ),
    )
from dataclasses import dataclass

from src.outcome_verifier import validate_outcome


@dataclass(frozen=True)
class RepairResult:
    accepted: bool
    strategy: str
    healed: bool
    confidence: float
    reason: str


def execute_safe_repair(
    recovery_result,
    observe_outcome,
    expected_outcome,
):
    """
    Execute a recovered action and accept it only
    after verifying the observed outcome.
    """

    strategy = recovery_result["strategy"]
    healed = recovery_result["healed"]
    confidence = recovery_result["confidence"]

    locator = recovery_result["locator"]

    if locator.count() != 1:
        raise RuntimeError(
            "Safe repair rejected: Locator is not unique."
        )

    if not locator.is_visible() or not locator.is_enabled():
        raise RuntimeError(
            "Safe repair rejected: Target is not actionable."
        )

    try:
        locator.click(timeout=2000)

        observed = observe_outcome()

        verification = validate_outcome(
            observed,
            expected_outcome,
        )

        return RepairResult(
            accepted=verification.passed,
            strategy=strategy,
            healed=healed,
            confidence=confidence,
            reason=verification.reason,
        )

    except Exception as error:
        return RepairResult(
            accepted=False,
            strategy=strategy,
            healed=healed,
            confidence=confidence,
            reason=f"Repair execution failed: {error}",
        )
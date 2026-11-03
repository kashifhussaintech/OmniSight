from uuid import uuid4

from src.dom_discovery import discover_candidates
from src.recovery_logger import log_recovery
from src.semantic_matcher import select_best_candidate


STRATEGY_CONFIDENCE = {
    "primary": 1.0,
    "role": 0.95,
    "text": 0.85,
    "fallback": 0.90,
}

MIN_CONFIDENCE = 0.90


def find_element_with_fallbacks(
    page,
    strategies,
    enable_logging=False,
    run_id=None,
    correlation_id=None,
):
    """Find a unique visible element using approved locator strategies."""

    if not strategies:
        raise RuntimeError(
            "Self-healing failed: No locator strategies provided."
        )

    original_strategy = strategies[0][0]
    attempt_id = str(uuid4())

    for strategy_name, locator_factory in strategies:
        confidence = STRATEGY_CONFIDENCE.get(strategy_name, 0.75)

        if confidence < MIN_CONFIDENCE:
            continue

        try:
            locator = locator_factory(page)

            if locator.count() == 1 and locator.is_visible():
                healed = strategy_name != original_strategy

                result = {
                    "locator": locator,
                    "strategy": strategy_name,
                    "healed": healed,
                    "confidence": confidence,
                    "attempt_id": attempt_id,
                    "run_id": run_id,
                    "correlation_id": correlation_id,
                }

                if enable_logging:
                    log_recovery({
                        "event": "self_healing",
                        "attempt_id": attempt_id,
                        "run_id": run_id,
                        "correlation_id": correlation_id,
                        "stage": "locator_selection",
                        "original_strategy": original_strategy,
                        "selected_strategy": strategy_name,
                        "confidence": confidence,
                        "healed": healed,
                        "status": "success",
                    })

                return result

        except Exception:
            continue

    if enable_logging:
        log_recovery({
            "event": "self_healing",
            "attempt_id": attempt_id,
            "run_id": run_id,
            "correlation_id": correlation_id,
            "stage": "locator_selection",
            "original_strategy": original_strategy,
            "selected_strategy": None,
            "confidence": None,
            "healed": False,
            "status": "failed",
        })

    raise RuntimeError(
        "Self-healing failed: No unique visible element found "
        "above the confidence threshold."
    )


def find_element_semantically(
    page,
    expected,
    candidates=None,
    enable_logging=False,
    run_id=None,
    correlation_id=None,
):
    """
    Recover from independently observed DOM data.

    Supplied candidate role/name metadata is never trusted.
    No click or other action is performed by this function.
    """

    attempt_id = str(uuid4())

    try:
        observed = discover_candidates(page)

        if candidates is not None:
            selectors = {
                item.get("selector")
                for item in candidates
                if isinstance(item, dict)
            }
            observed = [
                item for item in observed
                if item["selector"] in selectors
            ]

        evaluated = []

        for candidate in observed:
            locator = page.locator(candidate["selector"])

            if (
                locator.count() != 1
                or not locator.is_visible()
                or not locator.is_enabled()
            ):
                continue

            evaluated.append({
                **candidate,
                "visible": True,
                "enabled": True,
            })

        selection = select_best_candidate(evaluated, expected)
        selected = selection["candidate"]

        locator = page.locator(selected["selector"])

        if (
            locator.count() != 1
            or not locator.is_visible()
            or not locator.is_enabled()
        ):
            raise RuntimeError(
                "Semantic recovery failed: Selected element changed."
            )

        refreshed = {
            item["selector"]: item
            for item in discover_candidates(page)
        }

        current = refreshed.get(selected["selector"])

        if (
            current is None
            or current["role"] != selected["role"]
            or current["name"] != selected["name"]
        ):
            raise RuntimeError(
                "Semantic recovery failed: Selected element identity changed."
            )

        result = {
            "locator": locator,
            "strategy": "semantic",
            "healed": True,
            "confidence": selection["score"],
            "explanation": selection["explanation"],
            "selector": selected["selector"],
            "attempt_id": attempt_id,
            "run_id": run_id,
            "correlation_id": correlation_id,
        }

        if enable_logging:
            log_recovery({
                "event": "semantic_recovery",
                "attempt_id": attempt_id,
                "run_id": run_id,
                "correlation_id": correlation_id,
                "stage": "semantic_selection",
                "selected_strategy": "semantic",
                "selector": selected["selector"],
                "confidence": selection["score"],
                "healed": True,
                "status": "success",
                "explanation": selection["explanation"],
            })

        return result

    except RuntimeError as error:
        if enable_logging:
            log_recovery({
                "event": "semantic_recovery",
                "attempt_id": attempt_id,
                "run_id": run_id,
                "correlation_id": correlation_id,
                "stage": "semantic_selection",
                "selected_strategy": None,
                "confidence": None,
                "healed": False,
                "status": "failed",
                "reason": str(error),
            })

        raise

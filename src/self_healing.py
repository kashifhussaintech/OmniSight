from src.recovery_logger import log_recovery


STRATEGY_CONFIDENCE = {
    "primary": 1.0,
    "role": 0.95,
    "text": 0.85,
    "fallback": 0.90
}

MIN_CONFIDENCE = 0.90


def find_element_with_fallbacks(
    page,
    strategies,
    enable_logging=False
):
    """
    Find a unique visible element using approved locator strategies.
    Optionally record successful and failed recovery attempts.
    """

    if not strategies:
        raise RuntimeError(
            "Self-healing failed: No locator strategies provided."
        )

    original_strategy = strategies[0][0]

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
                    "confidence": confidence
                }

                if enable_logging:
                    log_recovery({
                        "event": "self_healing",
                        "original_strategy": original_strategy,
                        "selected_strategy": strategy_name,
                        "confidence": confidence,
                        "healed": healed,
                        "status": "success"
                    })

                return result

        except Exception:
            continue

    if enable_logging:
        log_recovery({
            "event": "self_healing",
            "original_strategy": original_strategy,
            "selected_strategy": None,
            "confidence": None,
            "healed": False,
            "status": "failed"
        })

    raise RuntimeError(
        "Self-healing failed: No unique visible element found "
        "above the confidence threshold."
    )
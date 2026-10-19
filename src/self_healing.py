def find_element_with_fallbacks(page, strategies):
    """
    Find a visible element using approved locator strategies.
    """

    for strategy_name, locator_factory in strategies:
        try:
            locator = locator_factory(page)

            if locator.count() == 1 and locator.is_visible():
                return {
                    "locator": locator,
                    "strategy": strategy_name,
                    "healed": strategy_name != strategies[0][0]
                }

        except Exception:
            continue

    raise RuntimeError(
        "Self-healing failed: No unique visible element found."
    )
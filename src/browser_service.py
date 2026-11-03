from playwright.sync_api import sync_playwright

from src.run_demo import DEMO_FILE, click_with_fallbacks


def run_demo_test(correlation_id):
    if not DEMO_FILE.exists():
        raise FileNotFoundError(f"Demo page not found: {DEMO_FILE}")

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)

        try:
            page = browser.new_page()
            page.goto(DEMO_FILE.resolve().as_uri())

            recovery = click_with_fallbacks(
                page,
                correlation_id=correlation_id,
            )

            expected = "Success: demo action completed."
            observed = page.get_by_role("status").inner_text()

            passed = observed == expected

            return {
                "test": "OmniSight Demo",
                "status": "passed" if passed else "failed",
                "strategy": recovery["strategy"],
                "healed": recovery["healed"],
                "repair_verified": recovery["repair_verified"],
                "repair_reason": recovery["reason"],
                "confidence": recovery.get("confidence"),
                "explanation": recovery.get("explanation"),
                "expected": expected,
                "observed": observed,
                "correlation_id": correlation_id,
            }
        finally:
            browser.close()

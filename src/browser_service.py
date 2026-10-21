from pathlib import Path

from playwright.sync_api import sync_playwright

from src.run_demo import DEMO_FILE, click_with_fallbacks
from src.outcome_verifier import verify_outcome


def run_demo_test():
    if not DEMO_FILE.exists():
        raise FileNotFoundError(f"Demo page not found: {DEMO_FILE}")

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)

        try:
            page = browser.new_page()
            page.goto(DEMO_FILE.resolve().as_uri())

            strategy = click_with_fallbacks(page)

            expected = "Success: demo action completed."
            observed = page.get_by_role("status").inner_text()

            passed = verify_outcome(observed, expected)

            return {
                "test": "OmniSight Demo",
                "status": "passed" if passed else "failed",
                "strategy": strategy,
                "expected": expected,
                "observed": observed
            }
        finally:
            browser.close()

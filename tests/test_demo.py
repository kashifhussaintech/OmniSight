from pathlib import Path

from playwright.sync_api import sync_playwright

from src.run_demo import click_with_fallbacks


ROOT = Path(__file__).resolve().parents[1]
DEMO_FILE = ROOT / "examples" / "demo.html"


def test_demo_action_updates_status():
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            headless=True
        )

        try:
            page = browser.new_page()
            page.goto(DEMO_FILE.resolve().as_uri())

            page.get_by_role(
                "button",
                name="Run demo action"
            ).click()

            assert (
                page.get_by_role("status").inner_text()
                == "Success: demo action completed."
            )
        finally:
            browser.close()


def test_semantic_recovery_executes_and_verifies_repair():
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            headless=True
        )

        try:
            page = browser.new_page()

            page.set_content("""
                <button id="updated-action"
                        aria-label="Run demo action">
                    Proceed
                </button>

                <div role="status">Waiting</div>

                <script>
                    document.querySelector("button").onclick = () => {
                        document.querySelector("[role=status]").textContent =
                            "Success: demo action completed.";
                    };
                </script>
            """)

            strategies = [
                ("primary", lambda p: p.locator("#missing-primary")),
                ("role", lambda p: p.get_by_role(
                    "button",
                    name="Missing role"
                )),
                ("fallback", lambda p: p.locator("#missing-fallback")),
            ]

            result = click_with_fallbacks(page, strategies)

            assert result["strategy"] == "semantic"
            assert result["healed"] is True
            assert result["repair_verified"] is True
            assert result["confidence"] >= 0.85

            assert (
                page.get_by_role("status").inner_text()
                == "Success: demo action completed."
            )

        finally:
            browser.close()
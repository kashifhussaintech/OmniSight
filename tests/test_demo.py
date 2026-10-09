from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
DEMO_FILE = ROOT / "examples" / "demo.html"


def test_demo_action_updates_status():
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=r"C:\Program Files\Google\Chrome\Application\chrome.exe", headless=True)
        page = browser.new_page()
        page.goto(DEMO_FILE.resolve().as_uri())
        page.get_by_role("button", name="Run demo action").click()
        assert page.get_by_role("status").inner_text() == "Success: demo action completed."
        browser.close()

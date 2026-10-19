import pytest
from playwright.sync_api import sync_playwright

from src.self_healing import find_element_with_fallbacks


@pytest.fixture
def page():
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            headless=True
        )
        try:
            page = browser.new_page()
            yield page
        finally:
            browser.close()


def test_primary_locator_success(page):
    page.set_content('<button id="submit-button">Submit Order</button>')

    strategies = [
        ("primary", lambda p: p.locator("#submit-button")),
        ("fallback", lambda p: p.get_by_role("button", name="Submit Order"))
    ]

    result = find_element_with_fallbacks(page, strategies)

    assert result["strategy"] == "primary"
    assert result["healed"] is False


def test_broken_selector_recovery(page):
    page.set_content('<button id="checkout-action">Submit Order</button>')

    strategies = [
        ("primary", lambda p: p.locator("#submit-button")),
        ("fallback", lambda p: p.get_by_role("button", name="Submit Order"))
    ]

    result = find_element_with_fallbacks(page, strategies)

    assert result["strategy"] == "fallback"
    assert result["healed"] is True
    assert result["locator"].inner_text() == "Submit Order"


def test_ambiguous_locator_rejected(page):
    page.set_content("""
        <button>Submit Order</button>
        <button>Submit Order</button>
    """)

    strategies = [
        ("primary", lambda p: p.get_by_role("button", name="Submit Order"))
    ]

    with pytest.raises(RuntimeError, match="Self-healing failed"):
        find_element_with_fallbacks(page, strategies)


def test_missing_element_rejected(page):
    page.set_content("<h1>No checkout button</h1>")

    strategies = [
        ("primary", lambda p: p.locator("#submit-button"))
    ]

    with pytest.raises(RuntimeError, match="Self-healing failed"):
        find_element_with_fallbacks(page, strategies)
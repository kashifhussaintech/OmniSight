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


def test_primary_confidence_score(page):
    page.set_content('<button id="submit-button">Submit Order</button>')

    strategies = [
        ("primary", lambda p: p.locator("#submit-button"))
    ]

    result = find_element_with_fallbacks(page, strategies)

    assert result["confidence"] == 1.0
    assert result["healed"] is False


def test_fallback_confidence_score(page):
    page.set_content('<button id="checkout-action">Submit Order</button>')

    strategies = [
        ("primary", lambda p: p.locator("#submit-button")),
        ("fallback", lambda p: p.get_by_role("button", name="Submit Order"))
    ]

    result = find_element_with_fallbacks(page, strategies)

    assert result["confidence"] == 0.90
    assert result["healed"] is True


def test_empty_strategies_rejected(page):
    with pytest.raises(RuntimeError, match="No locator strategies provided"):
        find_element_with_fallbacks(page, [])


def test_low_confidence_locator_rejected(page):
    page.set_content('<button>Submit Order</button>')

    strategies = [
        ("text", lambda p: p.get_by_role("button", name="Submit Order"))
    ]

    with pytest.raises(RuntimeError, match="confidence threshold"):
        find_element_with_fallbacks(page, strategies)


def test_high_confidence_fallback_accepted(page):
    page.set_content('<button>Submit Order</button>')

    strategies = [
        ("primary", lambda p: p.locator("#missing-button")),
        ("role", lambda p: p.get_by_role("button", name="Submit Order"))
    ]

    result = find_element_with_fallbacks(page, strategies)

    assert result["strategy"] == "role"
    assert result["confidence"] == 0.95
    assert result["healed"] is True


def test_successful_recovery_creates_log(page, monkeypatch):
    recorded_events = []

    monkeypatch.setattr(
        "src.self_healing.log_recovery",
        lambda event: recorded_events.append(event)
    )

    page.set_content('<button>Submit Order</button>')

    strategies = [
        ("primary", lambda p: p.locator("#missing-button")),
        ("role", lambda p: p.get_by_role("button", name="Submit Order"))
    ]

    result = find_element_with_fallbacks(
        page,
        strategies,
        enable_logging=True
    )

    assert result["healed"] is True
    assert len(recorded_events) == 1
    assert recorded_events[0]["status"] == "success"
    assert recorded_events[0]["selected_strategy"] == "role"
    assert recorded_events[0]["confidence"] == 0.95


def test_failed_recovery_creates_log(page, monkeypatch):
    recorded_events = []

    monkeypatch.setattr(
        "src.self_healing.log_recovery",
        lambda event: recorded_events.append(event)
    )

    page.set_content("<h1>No checkout button</h1>")

    strategies = [
        ("primary", lambda p: p.locator("#missing-button"))
    ]

    with pytest.raises(RuntimeError, match="Self-healing failed"):
        find_element_with_fallbacks(
            page,
            strategies,
            enable_logging=True
        )

    assert len(recorded_events) == 1
    assert recorded_events[0]["status"] == "failed"
    assert recorded_events[0]["selected_strategy"] is None

def test_recovery_log_includes_traceability_fields(page, monkeypatch):
    recorded_events = []

    monkeypatch.setattr(
        "src.self_healing.log_recovery",
        lambda event: recorded_events.append(event)
    )

    page.set_content('<button>Submit Order</button>')

    strategies = [
        ("primary", lambda p: p.locator("#missing-button")),
        ("role", lambda p: p.get_by_role("button", name="Submit Order"))
    ]

    find_element_with_fallbacks(
        page,
        strategies,
        enable_logging=True,
        run_id="test-run-123"
    )

    assert len(recorded_events) == 1
    event = recorded_events[0]

    assert event["attempt_id"]
    assert event["run_id"] == "test-run-123"
    assert event["stage"] == "locator_selection"
    assert event["status"] == "success"


def test_recovery_attempt_ids_are_unique(page, monkeypatch):
    recorded_events = []

    monkeypatch.setattr(
        "src.self_healing.log_recovery",
        lambda event: recorded_events.append(event)
    )

    page.set_content('<button>Submit Order</button>')

    strategies = [
        ("primary", lambda p: p.get_by_role("button", name="Submit Order"))
    ]

    find_element_with_fallbacks(page, strategies, enable_logging=True)
    find_element_with_fallbacks(page, strategies, enable_logging=True)

    assert len(recorded_events) == 2
    assert recorded_events[0]["attempt_id"]
    assert recorded_events[1]["attempt_id"]
    assert recorded_events[0]["attempt_id"] != recorded_events[1]["attempt_id"]

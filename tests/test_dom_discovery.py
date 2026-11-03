import os
import pytest
from playwright.sync_api import sync_playwright
from src.dom_discovery import discover_candidates
from src.self_healing import find_element_semantically
from src.safe_repair import execute_safe_repair


@pytest.fixture
def page():
    with sync_playwright() as p:
        executable = os.environ.get('OMNISIGHT_CHROME_PATH')
        browser = p.chromium.launch(executable_path=executable, headless=True) if executable else p.chromium.launch(headless=True)
        try:
            yield browser.new_page()
        finally:
            browser.close()


def test_auto_discovery_and_recovery(page):
    page.set_content('<button>Cancel</button><button>Complete Purchase</button>')
    found = discover_candidates(page)
    assert len(found) == 2
    result = find_element_semantically(page, {'role': 'button', 'name': 'Complete Purchase'})
    assert result['confidence'] == 1.0
    assert result['locator'].inner_text() == 'Complete Purchase'


def test_spoofed_metadata_is_rejected(page):
    page.set_content('<button id="danger">Delete Account</button>')
    selector = discover_candidates(page)[0]['selector']
    with pytest.raises(RuntimeError, match='below threshold'):
        find_element_semantically(page, {'role': 'button', 'name': 'Complete Purchase'}, [
            {'selector': selector, 'role': 'button', 'name': 'Complete Purchase'}
        ])


def test_duplicate_actions_are_ambiguous(page):
    page.set_content('<button>Complete Purchase</button><button>Complete Purchase</button>')
    with pytest.raises(RuntimeError, match='Ambiguous'):
        find_element_semantically(page, {'role': 'button', 'name': 'Complete Purchase'})


def test_hidden_and_disabled_elements_not_selected(page):
    page.set_content('<button hidden>Complete Purchase</button><button disabled>Complete Purchase</button>')
    with pytest.raises(RuntimeError, match='No candidates'):
        find_element_semantically(page, {'role': 'button', 'name': 'Complete Purchase'})


def test_labelled_button(page):
    page.set_content('<span id="title">Complete Purchase</span><button aria-labelledby="title">Proceed</button>')
    result = find_element_semantically(page, {'role': 'button', 'name': 'Complete Purchase'})
    assert result['confidence'] == 1.0


def test_wrong_role_rejected(page):
    page.set_content('<a href="/checkout">Complete Purchase</a>')
    with pytest.raises(RuntimeError, match='below threshold'):
        find_element_semantically(page, {'role': 'button', 'name': 'Complete Purchase'})


def test_selector_allowlist(page):
    page.set_content('<button>Cancel</button><button>Complete Purchase</button>')
    candidates = discover_candidates(page)
    with pytest.raises(RuntimeError, match='below threshold'):
        find_element_semantically(page, {'role': 'button', 'name': 'Complete Purchase'}, [candidates[0]])


def test_semantic_recovery_executes_verified_safe_repair(page):
    page.set_content("""
        <button id="updated-action" aria-label="Complete Purchase Order">
            Proceed
        </button>
        <div role="status">Waiting for action.</div>

        <script>
            document.querySelector("#updated-action")
                .addEventListener("click", () => {
                    document.querySelector('[role="status"]').textContent =
                        "Success: purchase completed.";
                });
        </script>
    """)

    original_locator = page.locator("#submit-button")
    assert original_locator.count() == 0

    recovery = find_element_semantically(
        page,
        {"role": "button", "name": "Complete Purchase Order"},
    )

    assert recovery["strategy"] == "semantic"
    assert recovery["healed"] is True

    result = execute_safe_repair(
        recovery_result=recovery,
        observe_outcome=lambda: page.get_by_role("status").inner_text(),
        expected_outcome="Success: purchase completed.",
        authorized=True,
    )

    assert result.accepted is True
    assert result.strategy == "semantic"
    assert result.healed is True


def test_semantic_recovery_traceability(page, monkeypatch):
    recorded_events = []

    monkeypatch.setattr(
        "src.self_healing.log_recovery",
        lambda event: recorded_events.append(event)
    )

    page.set_content('<button>Complete Purchase</button>')

    result = find_element_semantically(
        page,
        {"role": "button", "name": "Complete Purchase"},
        enable_logging=True,
        run_id="semantic-run-001",
    )

    assert result["attempt_id"]
    assert result["run_id"] == "semantic-run-001"

    assert len(recorded_events) == 1
    event = recorded_events[0]

    assert event["attempt_id"] == result["attempt_id"]
    assert event["run_id"] == "semantic-run-001"
    assert event["stage"] == "semantic_selection"
    assert event["status"] == "success"


def test_failed_semantic_recovery_traceability(page, monkeypatch):
    recorded_events = []

    monkeypatch.setattr(
        "src.self_healing.log_recovery",
        lambda event: recorded_events.append(event)
    )

    page.set_content('<button>Delete Account</button>')

    with pytest.raises(RuntimeError):
        find_element_semantically(
            page,
            {"role": "button", "name": "Complete Purchase"},
            enable_logging=True,
            run_id="semantic-run-002",
        )

    assert len(recorded_events) == 1
    event = recorded_events[0]

    assert event["attempt_id"]
    assert event["run_id"] == "semantic-run-002"
    assert event["stage"] == "semantic_selection"
    assert event["status"] == "failed"
    assert event["reason"]

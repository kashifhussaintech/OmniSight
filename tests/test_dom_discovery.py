import os
import pytest
from playwright.sync_api import sync_playwright
from src.dom_discovery import discover_candidates
from src.self_healing import find_element_semantically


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

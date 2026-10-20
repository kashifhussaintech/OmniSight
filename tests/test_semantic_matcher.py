import pytest

from playwright.sync_api import sync_playwright

from src.semantic_matcher import (
    normalize_text,
    text_similarity,
    calculate_semantic_score,
    rank_candidates,
    select_best_candidate
)

from src.self_healing import find_element_semantically


def test_normalize_text():
    assert normalize_text("  Complete   Purchase ") == "complete purchase"


def test_exact_text_similarity():
    assert text_similarity(
        "Complete Purchase",
        "complete purchase"
    ) == 1.0


def test_different_text_similarity():
    score = text_similarity(
        "Cancel",
        "Complete Purchase"
    )

    assert score < 0.85


def test_perfect_semantic_score():
    candidate = {
        "role": "button",
        "name": "Complete Purchase",
        "visible": True,
        "enabled": True
    }

    expected = {
        "role": "button",
        "name": "Complete Purchase"
    }

    assert calculate_semantic_score(candidate, expected) == 1.0


def test_hidden_candidate_rejected():
    candidate = {
        "role": "button",
        "name": "Complete Purchase",
        "visible": False,
        "enabled": True
    }

    expected = {
        "role": "button",
        "name": "Complete Purchase"
    }

    assert calculate_semantic_score(candidate, expected) == 0.0


def test_disabled_candidate_rejected():
    candidate = {
        "role": "button",
        "name": "Complete Purchase",
        "visible": True,
        "enabled": False
    }

    expected = {
        "role": "button",
        "name": "Complete Purchase"
    }

    assert calculate_semantic_score(candidate, expected) == 0.0


def test_wrong_role_rejected():
    candidate = {
        "role": "link",
        "name": "Complete Purchase",
        "visible": True,
        "enabled": True
    }

    expected = {
        "role": "button",
        "name": "Complete Purchase"
    }

    assert calculate_semantic_score(candidate, expected) == 0.0


def test_missing_expected_identity_rejected():
    candidate = {
        "role": "button",
        "name": "Complete Purchase",
        "visible": True,
        "enabled": True
    }

    expected = {
        "role": "button"
    }

    assert calculate_semantic_score(candidate, expected) == 0.0


def test_candidate_ranking():
    expected = {
        "role": "button",
        "name": "Complete Purchase"
    }

    candidates = [
        {
            "selector": "#cancel",
            "role": "button",
            "name": "Cancel",
            "visible": True,
            "enabled": True
        },
        {
            "selector": "#checkout",
            "role": "button",
            "name": "Complete Purchase",
            "visible": True,
            "enabled": True
        }
    ]

    ranked = rank_candidates(candidates, expected)

    assert ranked[0]["candidate"]["selector"] == "#checkout"
    assert ranked[0]["score"] == 1.0


def test_best_candidate_selected():
    expected = {
        "role": "button",
        "name": "Complete Purchase"
    }

    candidates = [
        {
            "selector": "#cancel",
            "role": "button",
            "name": "Cancel",
            "visible": True,
            "enabled": True
        },
        {
            "selector": "#checkout",
            "role": "button",
            "name": "Complete Purchase",
            "visible": True,
            "enabled": True
        }
    ]

    result = select_best_candidate(candidates, expected)

    assert result["candidate"]["selector"] == "#checkout"
    assert result["score"] == 1.0
    assert result["explanation"]


def test_ambiguous_candidates_rejected():
    expected = {
        "role": "button",
        "name": "Complete Purchase"
    }

    candidates = [
        {
            "selector": "#checkout-one",
            "role": "button",
            "name": "Complete Purchase",
            "visible": True,
            "enabled": True
        },
        {
            "selector": "#checkout-two",
            "role": "button",
            "name": "Complete Purchase",
            "visible": True,
            "enabled": True
        }
    ]

    with pytest.raises(RuntimeError, match="Ambiguous"):
        select_best_candidate(candidates, expected)


def test_low_score_rejected():
    expected = {
        "role": "button",
        "name": "Complete Purchase"
    }

    candidates = [
        {
            "selector": "#cancel",
            "role": "button",
            "name": "Cancel",
            "visible": True,
            "enabled": True
        }
    ]

    with pytest.raises(RuntimeError, match="below threshold"):
        select_best_candidate(candidates, expected)


def test_empty_candidates_rejected():
    expected = {
        "role": "button",
        "name": "Complete Purchase"
    }

    with pytest.raises(RuntimeError, match="No candidates"):
        select_best_candidate([], expected)


@pytest.fixture
def browser_page():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            executable_path=r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            headless=True
        )

        try:
            page = browser.new_page()
            yield page
        finally:
            browser.close()


def test_semantic_browser_recovery(browser_page):
    browser_page.set_content("""
        <button id="cancel-order">Cancel</button>
        <button id="place-order">Complete Purchase</button>
    """)

    expected = {
        "role": "button",
        "name": "Complete Purchase"
    }

    candidates = [
        {
            "selector": "#cancel-order",
            "role": "button",
            "name": "Cancel"
        },
        {
            "selector": "#place-order",
            "role": "button",
            "name": "Complete Purchase"
        }
    ]

    result = find_element_semantically(
        browser_page,
        expected,
        candidates
    )

    assert result["strategy"] == "semantic"
    assert result["healed"] is True
    assert result["confidence"] == 1.0
    assert result["selector"] == "#place-order"
    assert result["locator"].inner_text() == "Complete Purchase"


def test_semantic_browser_ambiguity_rejected(browser_page):
    browser_page.set_content("""
        <button id="first">Complete Purchase</button>
        <button id="second">Complete Purchase</button>
    """)

    expected = {
        "role": "button",
        "name": "Complete Purchase"
    }

    candidates = [
        {
            "selector": "#first",
            "role": "button",
            "name": "Complete Purchase"
        },
        {
            "selector": "#second",
            "role": "button",
            "name": "Complete Purchase"
        }
    ]

    with pytest.raises(RuntimeError, match="Ambiguous"):
        find_element_semantically(
            browser_page,
            expected,
            candidates
        )


def test_semantic_recovery_logging(browser_page, monkeypatch):
    events = []

    monkeypatch.setattr(
        "src.self_healing.log_recovery",
        lambda event: events.append(event)
    )

    browser_page.set_content("""
        <button id="place-order">Complete Purchase</button>
    """)

    expected = {
        "role": "button",
        "name": "Complete Purchase"
    }

    candidates = [
        {
            "selector": "#place-order",
            "role": "button",
            "name": "Complete Purchase"
        }
    ]

    result = find_element_semantically(
        browser_page,
        expected,
        candidates,
        enable_logging=True
    )

    assert result["healed"] is True
    assert len(events) == 1
    assert events[0]["status"] == "success"
    assert events[0]["event"] == "semantic_recovery"
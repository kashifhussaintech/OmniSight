from src.change_detector import detect_changes


def test_detect_title_change():
    before = {"title": "Old Title"}
    after = {"title": "New Title"}

    changes = detect_changes(before, after)

    assert changes["title"]["before"] == "Old Title"
    assert changes["title"]["after"] == "New Title"


def test_detect_button_changes():
    before = {
        "buttons": [{"text": "Submit", "label": "Submit Order"}]
    }
    after = {
        "buttons": [{"text": "Continue", "label": "Continue Order"}]
    }

    changes = detect_changes(before, after)

    assert changes["removed_buttons"] == [
        {"text": "Submit", "label": "Submit Order"}
    ]
    assert changes["added_buttons"] == [
        {"text": "Continue", "label": "Continue Order"}
    ]


def test_no_changes():
    evidence = {
        "title": "OmniSight Demo",
        "viewport": {"width": 1280, "height": 720},
        "buttons": [{"text": "Run", "label": "Run"}]
    }

    assert detect_changes(evidence, evidence) == {}
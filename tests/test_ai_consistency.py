from src.ai_diagnosis import validate_claim_consistency


def test_visible_element_cannot_be_described_as_hidden():
    result = validate_claim_consistency(
        {"summary": "The button is hidden."},
        {"dom.candidates[0].visible": True},
    )
    assert result["consistent"] is False


def test_enabled_element_cannot_be_described_as_disabled():
    result = validate_claim_consistency(
        {"possible_root_cause": "The button is disabled."},
        {"dom.candidates[0].enabled": True},
    )
    assert result["consistent"] is False


def test_matching_visibility_claim_is_accepted():
    result = validate_claim_consistency(
        {"summary": "The button is visible."},
        {"dom.candidates[0].visible": True},
    )
    assert result["consistent"] is True


def test_matching_enabled_claim_is_accepted():
    result = validate_claim_consistency(
        {"summary": "The button is enabled."},
        {"dom.candidates[0].enabled": True},
    )
    assert result["consistent"] is True


def test_root_cause_remains_unverified():
    result = validate_claim_consistency(
        {"possible_root_cause": "The selector may have changed."},
        {"dom.candidates[0].visible": True},
    )
    assert result["root_cause_status"] == "unverified_hypothesis"

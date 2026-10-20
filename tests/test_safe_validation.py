from src.outcome_verifier import validate_outcome


def test_successful_validation():
    result = validate_outcome("Success", "Success")

    assert result.passed is True
    assert result.observed == "Success"
    assert result.expected == "Success"


def test_failed_validation():
    result = validate_outcome("Failed", "Success")

    assert result.passed is False
    assert result.reason == "Observed outcome does not match expected outcome."


def test_validation_does_not_accept_different_types():
    result = validate_outcome("1", 1)

    assert result.passed is False
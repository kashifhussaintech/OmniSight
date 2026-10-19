from src.outcome_verifier import verify_outcome


def test_successful_outcome():
    assert verify_outcome("Success", "Success") is True


def test_failed_outcome():
    assert verify_outcome("Error", "Success") is False


def test_empty_outcome():
    assert verify_outcome("", "Success") is False
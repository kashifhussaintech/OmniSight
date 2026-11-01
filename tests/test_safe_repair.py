from unittest.mock import Mock

from src.safe_repair import execute_safe_repair


def make_recovery(locator):
    return {
        "locator": locator,
        "strategy": "semantic",
        "healed": True,
        "confidence": 0.95,
    }


def make_locator():
    locator = Mock()
    locator.count.return_value = 1
    locator.is_visible.return_value = True
    locator.is_enabled.return_value = True
    return locator


def test_rejects_repair_without_authorization():
    locator = make_locator()

    result = execute_safe_repair(
        make_recovery(locator),
        observe_outcome=lambda: "Success",
        expected_outcome="Success",
    )

    assert result.accepted is False
    assert "authorization" in result.reason.lower()
    locator.click.assert_not_called()


def test_rejects_explicitly_unauthorized_repair():
    locator = make_locator()

    result = execute_safe_repair(
        make_recovery(locator),
        observe_outcome=lambda: "Success",
        expected_outcome="Success",
        authorized=False,
    )

    assert result.accepted is False
    locator.click.assert_not_called()


def test_accepts_verified_authorized_repair():
    locator = make_locator()

    result = execute_safe_repair(
        make_recovery(locator),
        observe_outcome=lambda: "Success",
        expected_outcome="Success",
        authorized=True,
    )

    assert result.accepted is True
    locator.click.assert_called_once_with(timeout=2000)


def test_rejects_wrong_outcome():
    locator = make_locator()

    result = execute_safe_repair(
        make_recovery(locator),
        observe_outcome=lambda: "Failed",
        expected_outcome="Success",
        authorized=True,
    )

    assert result.accepted is False
    locator.click.assert_called_once_with(timeout=2000)


def test_rejects_failed_click():
    locator = make_locator()
    locator.click.side_effect = RuntimeError("Click failed")

    result = execute_safe_repair(
        make_recovery(locator),
        observe_outcome=lambda: "Success",
        expected_outcome="Success",
        authorized=True,
    )

    assert result.accepted is False


def test_rejects_ambiguous_locator():
    locator = make_locator()
    locator.count.return_value = 2

    try:
        execute_safe_repair(
            make_recovery(locator),
            observe_outcome=lambda: "Success",
            expected_outcome="Success",
            authorized=True,
        )
    except RuntimeError as error:
        assert "not unique" in str(error)
    else:
        raise AssertionError("Ambiguous locator was not rejected")

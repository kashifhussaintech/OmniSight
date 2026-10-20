from unittest.mock import Mock

from src.safe_repair import execute_safe_repair


def make_recovery(locator):
    return {
        "locator": locator,
        "strategy": "semantic",
        "healed": True,
        "confidence": 0.95,
    }


def test_accepts_verified_repair():
    locator = Mock()
    locator.count.return_value = 1
    locator.is_visible.return_value = True
    locator.is_enabled.return_value = True

    result = execute_safe_repair(
        make_recovery(locator),
        observe_outcome=lambda: "Success",
        expected_outcome="Success",
    )

    assert result.accepted is True
    locator.click.assert_called_once_with(timeout=2000)


def test_rejects_wrong_outcome():
    locator = Mock()
    locator.count.return_value = 1
    locator.is_visible.return_value = True
    locator.is_enabled.return_value = True

    result = execute_safe_repair(
        make_recovery(locator),
        observe_outcome=lambda: "Failed",
        expected_outcome="Success",
    )

    assert result.accepted is False


def test_rejects_failed_click():
    locator = Mock()
    locator.count.return_value = 1
    locator.is_visible.return_value = True
    locator.is_enabled.return_value = True
    locator.click.side_effect = RuntimeError("Click failed")

    result = execute_safe_repair(
        make_recovery(locator),
        observe_outcome=lambda: "Success",
        expected_outcome="Success",
    )

    assert result.accepted is False


def test_rejects_ambiguous_locator():
    locator = Mock()
    locator.count.return_value = 2

    try:
        execute_safe_repair(
            make_recovery(locator),
            observe_outcome=lambda: "Success",
            expected_outcome="Success",
        )
    except RuntimeError as error:
        assert "not unique" in str(error)
    else:
        raise AssertionError("Ambiguous locator was not rejected")
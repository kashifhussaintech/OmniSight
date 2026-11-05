import json

import pytest

from src.ai_diagnosis import (
    diagnose_failure,
    validate_ai_diagnosis,
)


class FakeProvider:
    def __init__(self, response):
        self.response = response
        self.called = False

    def generate(self, **kwargs):
        self.called = True
        return self.response


def valid_response():
    return json.dumps({
        "summary": "The test encountered a locator failure.",
        "possible_root_cause": "The target element may have changed.",
        "cited_evidence": ["run.error"],
        "suggested_investigation": "Inspect the current DOM.",
    })


def test_valid_diagnosis():
    provider = FakeProvider(valid_response())

    result = diagnose_failure(
        {"status": "failed", "error": "locator not found"},
        provider=provider,
    )

    assert result["validation"]["valid"] is True
    assert result["ai_diagnosis"] is not None
    assert result["automated_recovery_authorized"] is False


def test_hallucinated_evidence_reference_rejected():
    response = json.loads(valid_response())
    response["cited_evidence"] = ["dom.button_that_does_not_exist"]

    result = validate_ai_diagnosis(
        response,
        {"run.error": "locator not found"},
    )

    assert result["valid"] is False
    assert result["grounding_status"] == "invalid_evidence_references"


def test_malformed_json_rejected():
    provider = FakeProvider("This is not JSON")

    result = diagnose_failure(
        {"status": "failed", "error": "locator not found"},
        provider=provider,
    )

    assert result["ai_diagnosis"] is None
    assert result["validation"]["valid"] is False


def test_missing_fields_rejected():
    result = validate_ai_diagnosis(
        {"summary": "A failure occurred."},
        {"run.error": "locator not found"},
    )

    assert result["valid"] is False


def test_empty_evidence_references_are_not_grounded():
    response = json.loads(valid_response())
    response["cited_evidence"] = []

    result = validate_ai_diagnosis(
        response,
        {"run.error": "locator not found"},
    )

    assert result["valid"] is True
    assert result["grounding_status"] == "insufficient_evidence"



def test_empty_evidence_diagnosis_is_rejected_with_reason():
    response = json.loads(valid_response())
    response["cited_evidence"] = []

    provider = FakeProvider(json.dumps(response))

    result = diagnose_failure(
        {"status": "failed", "error": "locator not found"},
        provider=provider,
    )

    assert result["ai_diagnosis"] is None
    assert result["rejected_ai_diagnosis"] is not None
    assert result["validation"]["grounding_status"] == "insufficient_evidence"
    assert result["consistency_validation"]["root_cause_status"] == "not_evaluated"
    assert result["rejection_reasons"]
    assert result["automated_recovery_authorized"] is False


def test_provider_failure_is_handled():
    class BrokenProvider:
        def generate(self, **kwargs):
            raise RuntimeError("Ollama unavailable")

    result = diagnose_failure(
        {"status": "failed", "error": "locator not found"},
        provider=BrokenProvider(),
    )

    assert result["ai_diagnosis"] is None
    assert result["validation"]["grounding_status"] == "provider_error"


def test_passed_execution_skips_ai():
    provider = FakeProvider(valid_response())

    result = diagnose_failure(
        {"status": "passed"},
        provider=provider,
    )

    assert provider.called is False
    assert result["ai_diagnosis"] is None
    assert result["validation"]["grounding_status"] == "not_required"


def test_invalid_run_input():
    with pytest.raises(TypeError):
        diagnose_failure("invalid")


def test_invalid_evidence_reference_type():
    response = json.loads(valid_response())
    response["cited_evidence"] = [123]

    result = validate_ai_diagnosis(
        response,
        {"run.error": "locator not found"},
    )

    assert result["valid"] is False


def test_recovery_is_never_authorized():
    provider = FakeProvider(valid_response())

    result = diagnose_failure(
        {"status": "failed", "error": "locator not found"},
        provider=provider,
    )

    assert result["automated_recovery_authorized"] is False

def test_rejected_ai_diagnosis_is_preserved_with_reason():
    response = json.dumps({
        "summary": "The Continue button is hidden.",
        "possible_root_cause": "The button may not be displayed.",
        "cited_evidence": ["run.error"],
        "suggested_investigation": "Inspect the button visibility.",
    })

    provider = FakeProvider(response)

    result = diagnose_failure(
        {"status": "failed", "error": "locator not found"},
        dom_candidates=[{
            "role": "button",
            "name": "Continue",
            "text": "Continue",
            "selector": "button.continue",
            "visible": True,
            "enabled": True,
        }],
        provider=provider,
    )

    assert result["ai_diagnosis"] is None
    assert result["rejected_ai_diagnosis"] is not None
    assert result["rejected_ai_diagnosis"]["summary"] == (
        "The Continue button is hidden."
    )
    assert result["consistency_validation"]["consistent"] is False
    assert result["rejection_reasons"]
    assert result["automated_recovery_authorized"] is False


def test_accepted_ai_diagnosis_is_not_duplicated_as_rejected():
    provider = FakeProvider(valid_response())

    result = diagnose_failure(
        {"status": "failed", "error": "locator not found"},
        provider=provider,
    )

    assert result["ai_diagnosis"] is not None
    assert result["rejected_ai_diagnosis"] is None
    assert result["rejection_reasons"] == []
    assert result["automated_recovery_authorized"] is False

"""Evidence-grounded AI failure diagnosis for OmniSight."""

import json
import re

from src.failure_analysis import analyze_failure
from src.llm_provider import OllamaProvider


SYSTEM_PROMPT = """
You are OmniSight's software testing diagnosis engine.

You will receive an evidence catalog containing evidence IDs and values.

STRICT CITATION RULES:

1. cited_evidence MUST contain evidence IDs, never evidence values.
2. Copy evidence IDs EXACTLY from the allowed_evidence_ids list.
3. NEVER put error messages, button names, selectors or descriptions
   inside cited_evidence.
4. Do not invent elements or application states.
5. If no evidence ID supports your explanation, return an empty list.
6. Never authorize or execute repairs.

Return ONLY valid JSON with these fields:

{
    "summary": "Short explanation",
    "possible_root_cause": "Possible cause or insufficient evidence",
    "cited_evidence": ["run.error"],
    "suggested_investigation": "Safe next investigation step"
}
"""


def build_evidence_catalog(run, evidence=None, dom_candidates=None):
    """Create stable evidence IDs from actual supplied data."""

    catalog = {}

    def add(source, value):
        if value is None:
            return

        if isinstance(value, str) and not value.strip():
            return

        catalog[source] = value

    if isinstance(run, dict):
        for field in ("status", "error", "expected", "observed", "test"):
            add(f"run.{field}", run.get(field))

    if isinstance(evidence, dict):
        for field in ("url", "title"):
            add(f"page.{field}", evidence.get(field))

        viewport = evidence.get("viewport")

        if isinstance(viewport, dict):
            for field in ("width", "height"):
                add(f"page.viewport.{field}", viewport.get(field))

        buttons = evidence.get("buttons", [])

        if isinstance(buttons, list):
            for index, button in enumerate(buttons[:100]):
                if not isinstance(button, dict):
                    continue

                for field in ("text", "label"):
                    add(
                        f"page.buttons[{index}].{field}",
                        button.get(field),
                    )

    if isinstance(dom_candidates, list):
        for index, candidate in enumerate(dom_candidates[:300]):
            if not isinstance(candidate, dict):
                continue

            for field in (
                "role",
                "name",
                "text",
                "selector",
                "visible",
                "enabled",
            ):
                add(
                    f"dom.candidates[{index}].{field}",
                    candidate.get(field),
                )

    return catalog


def validate_ai_diagnosis(result, catalog):
    """Validate response structure and evidence references."""

    required_fields = {
        "summary",
        "possible_root_cause",
        "cited_evidence",
        "suggested_investigation",
    }

    if not isinstance(result, dict):
        return {
            "valid": False,
            "reason": "Response must be a JSON object.",
            "grounding_status": "invalid_response",
        }

    if not required_fields.issubset(result):
        return {
            "valid": False,
            "reason": "Required diagnosis fields are missing.",
            "grounding_status": "invalid_response",
        }

    text_fields = (
        "summary",
        "possible_root_cause",
        "suggested_investigation",
    )

    for field in text_fields:
        value = result.get(field)

        if not isinstance(value, str) or not value.strip():
            return {
                "valid": False,
                "reason": f"Invalid or empty field: {field}",
                "grounding_status": "invalid_response",
            }

        if len(value) > 1000:
            return {
                "valid": False,
                "reason": f"Field exceeds maximum length: {field}",
                "grounding_status": "invalid_response",
            }

    references = result.get("cited_evidence")

    if not isinstance(references, list):
        return {
            "valid": False,
            "reason": "cited_evidence must be a list.",
            "grounding_status": "invalid_response",
        }

    if len(references) > 20:
        return {
            "valid": False,
            "reason": "Too many evidence references.",
            "grounding_status": "invalid_response",
        }

    if any(not isinstance(item, str) for item in references):
        return {
            "valid": False,
            "reason": "Evidence references must be strings.",
            "grounding_status": "invalid_response",
        }

    unsupported = [
        reference
        for reference in references
        if reference not in catalog
    ]

    if unsupported:
        return {
            "valid": False,
            "reason": "The model referenced evidence that was not supplied.",
            "grounding_status": "invalid_evidence_references",
            "unsupported_references": unsupported,
        }

    if not references:
        return {
            "valid": True,
            "reason": "No evidence was cited; diagnosis is ungrounded.",
            "grounding_status": "insufficient_evidence",
        }

    return {
        "valid": True,
        "reason": "All cited evidence IDs exist in the supplied evidence catalog.",
        "grounding_status": "evidence_references_validated",
    }



def validate_claim_consistency(diagnosis, catalog):
    """Detect explicit contradictions between AI claims and DOM evidence.

    This checks known visibility and enabled-state contradictions.
    It does not prove that every natural-language claim is factual.
    """

    if not isinstance(diagnosis, dict):
        return {
            "consistent": False,
            "contradictions": ["Diagnosis must be a dictionary."],
            "root_cause_status": "unverified_hypothesis",
        }

    text = " ".join(
        str(diagnosis.get(field, ""))
        for field in (
            "summary",
            "possible_root_cause",
            "suggested_investigation",
        )
    ).lower()

    contradictions = []

    negative_visibility = re.compile(
        r"\b(hidden|invisible|not visible|isn't visible|"
        r"not displayed|not shown)\b"
    )
    positive_visibility = re.compile(
        r"\b(visible|displayed|shown)\b"
    )
    negative_enabled = re.compile(
        r"\b(disabled|not enabled|cannot be clicked|"
        r"not clickable|cannot interact)\b"
    )
    positive_enabled = re.compile(
        r"\b(enabled|clickable|can be clicked|can interact)\b"
    )

    candidate_indexes = set()

    for key in catalog:
        match = re.match(r"dom\.candidates\[(\d+)\]\.", key)
        if match:
            candidate_indexes.add(int(match.group(1)))

    for index in sorted(candidate_indexes):
        visible = catalog.get(
            f"dom.candidates[{index}].visible"
        )
        enabled = catalog.get(
            f"dom.candidates[{index}].enabled"
        )

        if visible is True and negative_visibility.search(text):
            contradictions.append(
                f"AI describes DOM candidate {index} as hidden, "
                "but supplied evidence says it is visible."
            )

        if visible is False and positive_visibility.search(text):
            if not negative_visibility.search(text):
                contradictions.append(
                    f"AI describes DOM candidate {index} as visible, "
                    "but supplied evidence says it is not visible."
                )

        if enabled is True and negative_enabled.search(text):
            contradictions.append(
                f"AI describes DOM candidate {index} as disabled, "
                "but supplied evidence says it is enabled."
            )

        if enabled is False and positive_enabled.search(text):
            if not negative_enabled.search(text):
                contradictions.append(
                    f"AI describes DOM candidate {index} as enabled, "
                    "but supplied evidence says it is disabled."
                )

    return {
        "consistent": not contradictions,
        "contradictions": contradictions,
        "root_cause_status": "unverified_hypothesis",
        "scope": (
            "Checks explicit visibility and enabled-state contradictions; "
            "does not verify every natural-language claim."
        ),
    }


def diagnose_failure(
    run,
    evidence=None,
    dom_candidates=None,
    provider=None,
):
    """Generate an AI diagnosis without changing recovery decisions."""

    if not isinstance(run, dict):
        raise TypeError("Test run must be a dictionary.")

    deterministic_analysis = analyze_failure(run)

    catalog = build_evidence_catalog(
        run,
        evidence=evidence,
        dom_candidates=dom_candidates,
    )

    if deterministic_analysis["category"] == "none":
        return {
            "deterministic_analysis": deterministic_analysis,
            "ai_diagnosis": None,
            "validation": {
                "valid": True,
                "reason": "Execution passed. AI diagnosis was not required.",
                "grounding_status": "not_required",
            },
            "automated_recovery_authorized": False,
        }

    if not catalog:
        return {
            "deterministic_analysis": deterministic_analysis,
            "ai_diagnosis": None,
            "validation": {
                "valid": False,
                "reason": "No evidence was available for AI diagnosis.",
                "grounding_status": "insufficient_evidence",
            },
            "automated_recovery_authorized": False,
        }

    prompt_analysis = {
        key: value
        for key, value in deterministic_analysis.items()
        if key != "evidence"
    }

    prompt_data = {
        "deterministic_analysis": prompt_analysis,
        "allowed_evidence_ids": list(catalog.keys()),
        "evidence_catalog": catalog,
    }

    active_provider = provider or OllamaProvider()

    try:
        raw_response = active_provider.generate(
            prompt=json.dumps(prompt_data, ensure_ascii=False),
            system=SYSTEM_PROMPT,
            temperature=0.1,
            format_json=True,
        )

        parsed_response = json.loads(raw_response)

    except (ValueError, RuntimeError) as exc:
        return {
            "deterministic_analysis": deterministic_analysis,
            "ai_diagnosis": None,
            "validation": {
                "valid": False,
                "reason": f"AI diagnosis unavailable: {str(exc)[:300]}",
                "grounding_status": "provider_error",
            },
            "automated_recovery_authorized": False,
        }

    validation = validate_ai_diagnosis(
        parsed_response,
        catalog,
    )

    grounded = (
        validation["valid"]
        and validation["grounding_status"] == "evidence_references_validated"
    )

    consistency = (
        validate_claim_consistency(parsed_response, catalog)
        if grounded
        else {
            "consistent": False,
            "contradictions": [],
            "root_cause_status": "not_evaluated",
        }
    )

    diagnosis_accepted = grounded and consistency["consistent"]

    rejection_reasons = []

    if not validation["valid"]:
        rejection_reasons.append(
            validation.get("reason", "AI diagnosis validation failed.")
        )

    if validation["grounding_status"] == "insufficient_evidence":
        rejection_reasons.append(
            "AI diagnosis rejected: no supporting evidence was cited."
        )

    if validation["grounding_status"] == "invalid_evidence_references":
        rejection_reasons.append(
            validation.get("reason", "AI diagnosis cited invalid evidence.")
        )

    if grounded and not consistency["consistent"]:
        rejection_reasons.extend(consistency.get("contradictions", []))

    return {
        "deterministic_analysis": deterministic_analysis,
        "ai_diagnosis": parsed_response if diagnosis_accepted else None,
        "rejected_ai_diagnosis": parsed_response if not diagnosis_accepted else None,
        "rejection_reasons": rejection_reasons,
        "validation": validation,
        "consistency_validation": consistency,
        "automated_recovery_authorized": False,
    }

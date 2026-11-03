import json
from pathlib import Path

from playwright.sync_api import sync_playwright

from src.safe_repair import execute_safe_repair
from src.outcome_verifier import verify_outcome
from src.evidence_collector import collect_evidence
from src.change_detector import detect_changes
from src.self_healing import (
    find_element_with_fallbacks,
    find_element_semantically,
)


ROOT = Path(__file__).resolve().parents[1]
DEMO_FILE = ROOT / "examples" / "demo.html"
ARTIFACTS = ROOT / "artifacts"


def click_with_fallbacks(
    page,
    strategies=None,
    semantic_expected=None,
    correlation_id=None,
):
    if strategies is None:
        strategies = [
            ("primary", lambda p: p.locator("#submit-button")),
            (
                "role",
                lambda p: p.get_by_role(
                    "button",
                    name="Run demo action"
                )
            ),
            ("fallback", lambda p: p.locator("#continue-action")),
        ]

    if semantic_expected is None:
        semantic_expected = {
            "role": "button",
            "name": "Run demo action",
        }

    expected = "Success: demo action completed."

    try:
        # Stage 1: Try predefined locator recovery.
        try:
            recovery = find_element_with_fallbacks(
                page,
                strategies,
                enable_logging=True,
                correlation_id=correlation_id,
            )

        except RuntimeError as fallback_error:
            print("Predefined locator strategies failed.")
            print("Starting DOM-based semantic recovery...")

            # Stage 2: Discover and match the current DOM.
            try:
                recovery = find_element_semantically(
                    page,
                    expected=semantic_expected,
                    enable_logging=True,
                    correlation_id=correlation_id,
                )

                print(
                    "Semantic recovery selected:",
                    recovery["selector"]
                )
                print(
                    "Recovery explanation:",
                    recovery["explanation"]
                )

            except RuntimeError as semantic_error:
                raise RuntimeError(
                    "All recovery strategies failed. "
                    f"Fallback error: {fallback_error}. "
                    f"Semantic error: {semantic_error}."
                ) from semantic_error

        # Stage 3: Execute only through safe repair.
        # True represents authorization for this controlled local demo,
        # not a production human-approval workflow.
        result = execute_safe_repair(
            recovery_result=recovery,
            observe_outcome=lambda: page.get_by_role(
                "status"
            ).inner_text(),
            expected_outcome=expected,
            authorized=True,
        )

        # Stage 4: Reject unsuccessful repairs.
        if not result.accepted:
            raise RuntimeError(
                f"Safe repair rejected: {result.reason}"
            )

        print(
            f"Action verified using strategy: {result.strategy}"
        )

        if result.healed:
            print(
                "Self-healing: SUCCESS - "
                "recovery and outcome verified"
            )
        else:
            print("Self-healing: Not required")

        return {
            "strategy": result.strategy,
            "healed": result.healed,
            "repair_verified": result.accepted,
            "reason": result.reason,
            "confidence": result.confidence,
            "explanation": recovery.get("explanation"),
        }

    except Exception:
        ARTIFACTS.mkdir(exist_ok=True)

        page.screenshot(
            path=str(ARTIFACTS / "failure.png"),
            full_page=True,
        )

        raise


def main():
    if not DEMO_FILE.exists():
        raise FileNotFoundError(
            f"Demo page not found: {DEMO_FILE}"
        )

    ARTIFACTS.mkdir(exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=(
                r"C:\Program Files\Google\Chrome\Application\chrome.exe"
            ),
            headless=False,
        )

        try:
            page = browser.new_page()
            page.goto(DEMO_FILE.resolve().as_uri())

            # Day 04: Collect UI evidence.
            evidence = collect_evidence(page)

            print(f"Page title: {evidence['title']}")
            print(f"Viewport: {evidence['viewport']}")
            print(
                f"Visible buttons: {len(evidence['buttons'])}"
            )

            evidence_file = ARTIFACTS / "page_evidence.json"

            with evidence_file.open(
                "w",
                encoding="utf-8",
            ) as file:
                json.dump(evidence, file, indent=4)

            print(f"Evidence saved to: {evidence_file}")

            # Day 05: Detect UI changes.
            previous_evidence = {
                "title": "OmniSight Previous Demo",
                "viewport": {
                    "width": 1280,
                    "height": 720,
                },
                "buttons": [
                    {
                        "text": "Submit",
                        "label": "Submit Order",
                    }
                ],
            }

            changes = detect_changes(
                previous_evidence,
                evidence,
            )

            if changes:
                print("UI changes detected:")
                print(json.dumps(changes, indent=4))
            else:
                print("No UI changes detected.")

            changes_file = ARTIFACTS / "ui_changes.json"

            with changes_file.open(
                "w",
                encoding="utf-8",
            ) as file:
                json.dump(changes, file, indent=4)

            print(f"UI changes saved to: {changes_file}")

            # Semantic recovery + safe repair workflow.
            click_with_fallbacks(page)

            # Independent outcome verification.
            message = page.get_by_role("status").inner_text()
            expected = "Success: demo action completed."

            print(f"Observed page status: {message}")

            if verify_outcome(message, expected):
                print("Outcome verification: PASSED")
            else:
                raise RuntimeError(
                    f"Outcome verification FAILED. "
                    f"Expected: {expected}, "
                    f"Observed: {message}"
                )

            page.screenshot(
                path=str(ARTIFACTS / "success.png"),
                full_page=True,
            )

        finally:
            browser.close()


if __name__ == "__main__":
    main()
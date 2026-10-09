# Architecture (Proposed)

## Current starter flow
1. Open the local demo page with Playwright.
2. Try the accessible role/name locator.
3. If unavailable, try approved CSS fallback selectors.
4. Verify the resulting status text.
5. Save a screenshot for success or failure.

## Components
- Demo UI: `examples/demo.html`
- Automation and fallback logic: `src/run_demo.py`
- Automated test: `tests/test_demo.py`
- Artifacts: `artifacts/` (generated locally and ignored by Git)

## Future architecture to evaluate
Screenshot → UI perception → structured action proposal → safety checks/human approval → browser action → outcome verification → logs/evaluation.

The future architecture is a proposal, not an implemented feature. Confirm model, API, framework, and deployment choices with the assigned mentor.

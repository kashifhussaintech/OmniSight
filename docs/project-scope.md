# Project Scope

## Problem statement (initial hypothesis)
UI automation can break when an interface changes or an expected element is not found. This project will explore a controlled workflow that detects a failed interaction and tries safe fallback strategies.

## Objectives
- Inspect a UI using accessible names and element locators.
- Try a prioritized set of approved fallback strategies.
- Capture a screenshot and diagnostic log if recovery fails.
- Measure task success, recovery success, and failure cases.
- Document limitations and potential future LLM/multimodal integration.

## MVP boundary
The first implementation runs only on the included local HTML page. It does not interact with real company applications or external accounts.

## Proposed extensions (not implemented yet)
- Screenshot capture and image-based UI analysis.
- LLM-generated structured action plans.
- Human approval before risky actions.
- More robust evaluation on a set of intentionally modified local pages.

## Acceptance criteria to confirm with mentor
- [ ] Mentor approves the scope and technology stack.
- [ ] Demo can run on a clean setup using documented steps.
- [ ] At least one fallback strategy is demonstrated.
- [ ] Failure path saves a screenshot and useful log.
- [ ] Tests run and results are documented.
- [ ] Project report and presentation reflect actual implementation.

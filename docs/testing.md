# Testing Plan

## Current checks
- Verify the local demo page opens.
- Verify the button can be found using the accessible role and name.
- Verify clicking the button changes the status message.
- Verify the automation records which strategy succeeded.

## Proposed recovery tests
1. Preferred selector works.
2. Preferred selector fails but a fallback works.
3. No selector works and a failure screenshot is saved.
4. Page loads slowly or the target is hidden.
5. Action executes but expected result does not appear.

## Metrics to record
- Test cases attempted.
- Task success count and rate.
- Recovery success count and rate.
- Average execution time (if measured consistently).
- Failure types and false recoveries.

Do not invent results. Include the test date, environment, and exact sample size in the final report.

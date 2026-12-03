# Coverage quality policy

Production-code coverage is measured through combined unit
and native Home Assistant tests.

## Quality gates

Statement, branch and combined coverage are enforced for:

- The entire measured project.
- The Home Assistant integration.
- The experimental IR host bridge.

Thresholds are defined in `.coverage-policy.json` and derived
from a successful, reproducible CI baseline.

Any proposed threshold reduction requires explicit review.
Missing, malformed or empty coverage reports fail validation.

## Evidence

The Python Quality workflow publishes:

- Combined coverage JSON and XML.
- Separate integration and IR bridge JSON.
- HTML coverage reports.
- Native validation logs.
- JUnit regression test results.
- Engineering quality reports in Markdown and JSON.

The README status badge tracks the Python Quality workflow
on the main branch.

The baseline report records a verified historical measurement,
not a continuously updated percentage.

## Scope

Coverage measures executed statements and branches.
It does not replace physical hardware tests, code review,
security analysis or Home Assistant Core review.

## Automatic quality badges

The README uses Shields endpoint badges generated from the
verified coverage quality report.

The publication job runs only after successful static analysis,
strict typing and combined coverage validation on main.

Badge data is stored in the dedicated `coverage-badges` branch.
It includes the original machine-readable quality report
with its source commit and workflow run.

Pull request workflows cannot publish badges.

Failed quality checks do not replace the last successful badge
measurement. Consult the live Python Quality workflow status
to identify failures or pending validation.

The generated badges show the latest successfully published main
measurement, which may differ from the latest tagged release.

Shields and GitHub image caching can delay visible badge updates.

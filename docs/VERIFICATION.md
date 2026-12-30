# Final portfolio verification

The final local review ran on December 31, 2026 IST on Windows. The target was the pinned Restful Booker Platform 2.2 Docker stack. The live verification used a fresh SQLite history directory, so the first-use empty state, final run records, and linked defect were observed in the same workspace.

## Actual outcomes

| Surface | Checks | Observed result |
| --- | ---: | --- |
| Local target | 8 health and room probes | 8 healthy |
| Postman collection via Newman | 26 requests and assertions | 25 passed, 1 failed |
| Live dashboard smoke suite | 5 cases | 5 passed |
| Live dashboard individual boundary case | 1 case | 1 passed |
| Live dashboard full suite | 42 cases | 41 passed, 1 failed, 0 skipped, 0 execution errors |
| Separate CI Docker projects | 5 smoke and 42 regression cases | Smoke passed 5/5. Regression passed 41/42. Both private projects were removed. |

The only failing assertion across the full-suite and manual checks was the missing-room lookup. Restful Booker returned **HTTP 500** against the **HTTP 404** expectation. APIForge preserved that expectation and linked the live failure to the confirmed **RBP-ROOM-001** defect. [Original reproduction and contract evidence](MANUAL_EXECUTION.md#confirmed-functional-mismatch)

## End-to-end review

- Reinstalled the dashboard packages from the npm lockfile, built the production dashboard and portfolio, compiled the Python modules, checked the Python environment, and linted the Actions workflow with actionlint.
- Visited all nine live dashboard pages in Edge. Ran smoke, a specific room-price boundary case, and the full suite from the browser. Checked responsive navigation, saved theme preference, and preserved history and defect status after a backend restart.
- Sent public and authorized Explorer requests. Confirmed HTTP 200, masked guest fields, and no `Set-Cookie` header in the returned Explorer evidence. The runner rejected unsupported suite, environment, and command-argument fields. The local API rejected a foreign browser origin and the Explorer rejected an unsupported endpoint.
- Compared seeded room IDs, message IDs, and booking counts before and after the live runs. They matched. Checked both disposable CI projects for cleanup and confirmed the original local sandbox was still healthy.
- Downloaded JSON, CSV, HTML, and Allure from the live full run. Verified the generated report counts and rendered the downloaded Allure archive. JUnit, structured results, and Allure for the two Docker suites agreed with their observed outcomes.
- Served the refreshed portfolio under a static subpath with no backend. Verified all nine routes, a reloadable execution bookmark, read-only controls, and a recorded JSON download. The browser made zero API requests.

This Phase 8 verification ran the workflow's Docker commands and checked the static build locally. The [GitHub Actions history](https://github.com/rushikesh-999/APIForge/actions/workflows/quality.yml) shows subsequent runs and lists their artifacts after upload. The [Pages workflow](https://github.com/rushikesh-999/APIForge/actions/workflows/pages.yml) tracks deployments of the recorded dashboard.

## Evidence

- [Sanitized result summary](evidence/phase8-results.json) and [read-only snapshot](../dashboard/src/portfolio-snapshot.json)
- [Live overview](screenshots/live-overview.png), [runner failure](screenshots/live-runner-failure.png), [API Explorer](screenshots/live-explorer.png), [analytics](screenshots/live-reports.png), and [recorded portfolio](screenshots/portfolio-overview.png)
- The local dashboard results, raw downloads, and rendered Allure report are in `runner-data/phase8-final-ca5KN2/`. The browser's Allure archive was rendered at `dashboard-allure/index.html` inside that directory.
- The isolated suite evidence is in `ci-artifacts/phase8-smoke-20261231-002614/` and `ci-artifacts/phase8-regression-20261231-002614/`. Each directory contains JUnit, structured test results, raw Allure data, and the rendered `allure-report/index.html`.

Use the [dashboard guide](DASHBOARD.md) to repeat the live flow and the [CI and portfolio guide](CI_AND_PORTFOLIO.md) to repeat the isolated checks and static preview.

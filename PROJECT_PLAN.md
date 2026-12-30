# APIForge project plan

## Objective

Build a reusable REST API testing framework and show the results of real Pytest runs in a QA dashboard. Restful Booker Platform is the first target. Framework utilities will handle HTTP, validation, configuration and reporting. Target-specific code will define endpoints, authentication, schemas, test data and business assertions.

```mermaid
flowchart LR
    Dashboard[React dashboard] --> Runner[FastAPI execution engine]
    Runner --> Pytest[Python and Pytest framework]
    Pytest --> Core[Reusable HTTP and validation utilities]
    Pytest --> Target[Restful Booker target tests and clients]
    Target --> AUT[Restful Booker Platform HTTP APIs]
    Runner --> SQLite[(APIForge SQLite history)]
    Pytest --> Reports[JUnit and Allure reports]
```

This diagram describes the application architecture. The Docker target, health script, Postman collection, Python/Pytest suite, FastAPI execution engine and React dashboard run locally.

## Milestones

| Phase | Deliverable | Status |
| --- | --- | --- |
| 1. Environment and target setup | Verify tools, pin the upstream application, configure local isolation, and verify real health and API connectivity | Complete. All seven containers started and all eight live checks passed. |
| 2. API analysis and manual testing | Endpoint inventory, test strategy and plan, Postman collection and environment, manual cases, traceability and observed results | Complete. 26 checks ran, 25 passed and 1 reproduced an upstream Room API mismatch. |
| 3. Core automation | Python environment, reusable client and fixtures, authentication, room and booking tests | Complete. 18 tests ran, 17 passed and 1 reproduced RBP-ROOM-001. All 5 smoke checks passed. |
| 4. Advanced automation | About 30–50 meaningful tests, schema and boundary checks, integration, cleanup, timings, Allure and API-level persistence checks or direct DB checks where safely supported | Complete. 42 tests ran, 41 passed and 1 reproduced RBP-ROOM-001. All 5 smoke checks passed. |
| 5. Execution engine | FastAPI, approved test selectors, timeouts and concurrency controls, sanitized results and SQLite history | Complete. Live suite and single-case execution, report downloads, safeguards, and history persistence verified. |
| 6. Dashboard | React dashboard, restricted API Explorer, test runner, history, defects, reporting, documentation and settings | Complete. All nine pages and real desktop/mobile browser workflows verified locally. |
| 7. CI and deployment | Isolated GitHub Actions smoke and regression testing, report artifacts, reproducible local execution and safe portfolio mode | Complete. Workflow linted, isolated suites and reports verified locally, and static portfolio verified without a backend. |
| 8. Portfolio finalization | Genuine screenshots and results, polished documentation, interview materials and final verification | Complete. Live, isolated Docker, and static browser workflows reran successfully apart from the known Room assertion. |

## Phase 1 environment baseline

| Tool | Observed result | Needed now |
| --- | --- | --- |
| Windows | x64, build 26300 | Yes |
| Python | 3.10.8 | Yes, for the health script |
| pip | 22.2.2 | Later, for Python dependencies |
| Node.js | 22.18.0 | Later, for the dashboard |
| npm | 10.9.3 via `npm.cmd` | Later, for frontend dependencies |
| Git | 2.51.0.windows.1 | Yes, for reviewing upstream source |
| Docker Desktop | 4.103.0, Linux Engine 29.10.2 | Yes |
| Docker Compose | v5.8.1 | Yes |
| WSL | Version 2 is the default in the host status check | Used by the Windows Docker setup |
| Java | 8u202 | Native target build only, below the upstream requirement |
| Maven | Missing from PATH | Native target build only |

### Verification and phase gate

- [x] Inspected the initially empty APIForge workspace and checked the installed tool versions.
- [x] Inspected the upstream repository, direct API routes, cookie authentication and H2 configuration. Cloned release `2.2` into `target_app/upstream/` and verified the source commit.
- [x] Started the installed Docker Desktop and verified the Linux engine reported its server version. No toolchain installation or system restart was required.
- [x] Verified availability and compressed image sizes for the seven Linux amd64 manifests in the maintainer's registry. The images were absent from the local cache.
- [x] Validated the Compose configuration and verified that all seven published ports are bound to loopback and every image has a release digest.
- [x] Ran the health script before startup. All eight connections were refused and the script exited with code 1. This verifies how the script reports an offline target.
- [x] Pulled the seven pinned images after approval and started the isolated Compose project. `docker compose ps` showed all seven containers running with loopback-only port bindings.
- [x] Verified live HTTP responses on December 30, 2026 at 00:26 IST. `python scripts/check_target.py` passed **8/8** checks and exited with code `0`. Booking, Room, Branding, Auth, Report and Message each returned HTTP 200 with status `UP`. The direct room list and the Assets proxy each returned HTTP 200 with a non-empty `rooms` array. A separate check of the site root on port 8080 returned HTTP 200.
- [x] Received approval before beginning Phase 2.

The attempt in the restricted shell immediately after startup timed out. The successful verification ran directly on the Windows host.

## Phase 2 outcomes

- [x] Compared the pinned service controllers with the maintainer's documentation and created the [API inventory](docs/API_INVENTORY.md).
- [x] Created the [test strategy, plan and traceability matrix](docs/TEST_STRATEGY.md) and [26 manual API cases](docs/TEST_CASES.md).
- [x] Created a [Postman collection](postman/APIForge.postman_collection.json) and a [local environment](postman/APIForge-Local.postman_environment.json) with blank credential fields.
- [x] Ran the collection locally using Newman's Postman runtime and recorded 25 passes, one failure and zero skips. Independently reproduced the absent-room 500 response and retained the expected 404. [Execution record](docs/MANUAL_EXECUTION.md)
- [x] Received approval before beginning Phase 3.

## Phase 3 outcomes

- [x] Created the local virtual environment, installed pinned Requests and Pytest, and verified the package dependencies with `pip check`.
- [x] Implemented the reusable HTTP client and status assertion, plus Restful Booker clients, private credential configuration and fixtures with automatic cleanup.
- [x] Ran 18 tests locally. Authentication passed 4/4, Room passed 5/6 and Booking passed 8/8. The unresolved absent-room failure matched the Phase 2 observation. The smoke selection passed 5/5.
- [x] Verified that the existing room IDs were unchanged after the test run and documented how to reproduce the results. [Phase 3 guide and observed results](docs/AUTOMATION.md)
- [x] Received approval before beginning Phase 4.

## Phase 4 outcomes

- [x] Added 12 data-driven boundary cases, five dedicated schema cases, three integration workflows, and four response-time checks. Six JSON Schemas cover positive and validation-error responses.
- [x] Verified booking and message state via follow-up HTTP requests. The local container configuration keeps H2 TCP access disabled. Snapshot verification confirmed the seeded room IDs, message IDs, and per-room booking counts matched after cleanup.
- [x] Ran all 42 cases locally. The run passed 41 cases, reproduced the known Room 404/500 mismatch, and skipped none. The separate smoke selection passed 5/5 and all four single-request checks met the 2,000 ms budget.
- [x] Generated and verified the standalone Allure report with sanitized per-test HTTP evidence and per-endpoint timing summaries. [Phase 4 guide and observed results](docs/ADVANCED_AUTOMATION.md)
- [x] Received approval before beginning Phase 5.

## Phase 5 outcomes

- [x] Implemented the local FastAPI worker and 11 approved suites built from 42 collected cases. Verified execution by suite and by exact parameterized case, plus live sandbox health.
- [x] Persisted executions and case results in SQLite. Confirmed that a restarted Uvicorn process could read the same runs and their case results.
- [x] Verified local-only selection, allowlisted inputs, concurrency and rate controls, timeout handling and missing-credential classification. Reports and logs derive from structured Pytest output.
- [x] Verified JSON, CSV and HTML downloads. The full suite returned 41 passes and the known missing-room 404/500 failure. Smoke passed 5/5 and the individual minimum-room-price case passed. [Phase 5 guide and verification](docs/EXECUTION_ENGINE.md)
- [x] Received approval before beginning Phase 6.

## Phase 6 outcomes

- [x] Built a responsive React and TypeScript workspace with the nine planned pages, both themes and API-driven loading, empty and error states.
- [x] Connected all pages to FastAPI, including approved Explorer requests, the test catalogue, status polling, SQLite history and manually recorded defects.
- [x] Ran the full suite, a single room boundary case and the smoke suite from the production dashboard in a local browser. Results were 41/42, 1/1, and 5/5. The full run reproduced the known Room 404/500 defect.
- [x] Verified Explorer response redaction, history and linked defect persistence after a backend restart, theme persistence, mobile navigation, and JSON, CSV, HTML and Allure downloads. [Dashboard guide and observations](docs/DASHBOARD.md)
- [x] Received approval before beginning Phase 7.

## Phase 7 outcomes

- [x] Added a pinned test container and a Compose override that starts a fresh private target without host-published ports. Verified cleanup after both a passing and failing run.
- [x] Added a GitHub Actions matrix for smoke and regression, always-uploaded evidence, and a static portfolio build artifact. Validated the workflow with actionlint. The workspace has no Git remote for a hosted run.
- [x] Ran the isolated CI commands locally. Smoke passed 5/5 and regression passed 41/42 with the known absent-room failure. Verified JUnit, structured results, raw Allure output, and rendered HTML for both suites.
- [x] Exported three real completed runs and one linked defect into a read-only static snapshot. Verified all nine public portfolio routes under a subpath, with no backend requests, and confirmed the normal dashboard still ran a live smoke suite. [CI and portfolio guide](docs/CI_AND_PORTFOLIO.md)
- [x] Received approval before beginning Phase 8.

## Phase 8 outcomes

- [x] Finalized the [portfolio README](README.md) and [architecture and extension guide](ARCHITECTURE.md) with setup, real results, screenshots, and known limits.
- [x] Captured five screenshots from the live and static builds, preserved a sanitized result record, and refreshed the recorded portfolio from the final verified executions.
- [x] Replayed all 26 Postman checks, reran 42 cases from the live dashboard and in isolated Docker, and checked both passing smoke runs. Every full run reproduced the known Room 404/500 mismatch.
- [x] Verified the final clean builds, workflow lint, restart persistence, fixture cleanup, selected local-only safeguards, report formats, and backend-free portfolio. [Final verification](docs/VERIFICATION.md)
- [x] Prepared [resume bullets, a LinkedIn draft, interview answers, and a demonstration video plan](docs/CAREER_MATERIALS.md).

The eight-phase local implementation is complete. Hosted GitHub Actions runs and publishing remain unverified until the project is connected to a GitHub repository.

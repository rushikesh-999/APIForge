# APIForge architecture and extension guide

APIForge tests the pinned Restful Booker Platform installation through HTTP. The automation owns the test definitions, assertions, and evidence. The FastAPI and React layers make approved checks accessible without changing what Pytest tests.

| Layer | Location | Responsibility |
| --- | --- | --- |
| Shared automation | [`automation/core/`](automation/core/) | Request transport, timeouts, response checks, and JSON Schema validation |
| Target-specific automation | [`automation/targets/restful_booker/`](automation/targets/restful_booker/) | Service URLs, clients, fixtures, schemas, catalog metadata, and test behavior |
| Execution and storage | [`test_runner/`](test_runner/) | Approved test selection, run state, SQLite history, defect records, and report downloads |
| Live dashboard | [`dashboard/`](dashboard/) | Real run requests, result polling, restricted API exploration, and visual evidence |
| CI and recorded portfolio | [CI and portfolio guide](docs/CI_AND_PORTFOLIO.md) | Disposable test projects and a separate static build from selected runs |

## How a run becomes a report

1. React sends a suite name or case ID to FastAPI. The runner looks up that ID in its collected catalog. The catalog comes from the approved Pytest modules.
2. The runner records a queued execution in SQLite, then starts Pytest in a child process with a time budget. The same case can also run directly from the terminal.
3. The test uses a small service client. For example, `booker.rooms.get(room_id)` passes the method and path to the shared HTTP transport. Pytest compares the actual response with the contract.
4. The [Pytest bridge](test_runner/pytest_bridge.py) collects structured outcomes and sanitized HTTP observations. The runner saves the case rows and final summary together. React polls by execution ID and shows the stored results.
5. The report exporter reads those same results. The separate portfolio exporter takes explicitly selected completed runs and produces a static snapshot. A portfolio viewer can inspect the snapshot without starting tests or contacting the target.

The runner uses separate states for a **completed execution with a failed assertion**, a **runner or environment error**, and a **manually confirmed defect**. This distinction is visible with the known absent-room case, where the test completes and records the upstream HTTP 500 against its HTTP 404 expectation.

## Design decisions

| Decision | Reason and trade-off |
| --- | --- |
| Use two approved target profiles | Local development uses loopback, while CI uses service aliases on a private Compose network. A supported target runs from a known profile with explicit addresses. |
| Create and clean up individual fixture records | Tests can run on their own and re-use the sandbox. Cleanup follows the IDs the fixtures actually created. A hard timeout can interrupt cleanup, so isolated CI discards the whole disposable project. |
| Keep the runner single-worker with SQLite | A local portfolio app can preserve history with one file and serialize writes and starts. Multiple users and parallel run scheduling would require a different deployment design. |
| Use structured Pytest output | The dashboard receives actual case outcomes, durations, and HTTP evidence. JSON, CSV, HTML, and Allure can represent the same run. |
| Treat deployment as a static recording | The portfolio can be hosted by a static service. Live execution and Explorer calls stay in the local setup. |

## Add a new application under test

1. Choose an authorized, isolated instance. Document its version, endpoints, credentials configuration, and reset strategy. Check the happy path in Postman before writing tests.
2. Add `automation/targets/<target_name>/` with configuration, service clients, API schemas, and fixtures. Import the reusable HTTP and assertion code from `automation/core/`.
3. Put the cases under that target's `tests/` directory. Use the existing marker names where they fit, create unique fixture data, and clean up through the service APIs. Run that directory directly with `python -m pytest automation/targets/<target_name>/tests`.
4. If the dashboard should execute the new target, deliberately extend the runner's approved modules and environment selection. Add a target health check, review which operations can go into the Explorer, and verify that an unsupported case or target is rejected before enabling it.
5. Add an isolated CI profile and capture real reports before publishing a recording for the new target.

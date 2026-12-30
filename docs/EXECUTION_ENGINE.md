# Phase 5 execution engine

The FastAPI service gives APIForge a way to start the existing Pytest suite over HTTP. It imports the approved test catalog at startup, runs one selection at a time, and stores execution history in a separate SQLite database. The service can reopen the same history after a restart. [FastAPI lifespan documentation](https://fastapi.tiangolo.com/advanced/events/)

## Run locally

Start the Docker target first using the [target guide](../target_app/README.md). From the APIForge root in PowerShell 7:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:APIFORGE_RBP_USERNAME = Read-Host 'Local Restful Booker username'
$env:APIFORGE_RBP_PASSWORD = Read-Host 'Local Restful Booker password' -MaskInput
.\.venv\Scripts\python.exe -m uvicorn test_runner.main:app --host 127.0.0.1 --port 8000 --workers 1 --no-proxy-headers --no-access-log
```

Open [the interactive API docs](http://127.0.0.1:8000/docs). Check `GET /api/target/health`, then use `POST /api/runs` with the following body to start smoke tests:

```json
{"kind":"suite","id":"smoke","environment":"local"}
```

The server replies `202 Accepted` with the execution ID. Use that ID in `GET /api/runs/{run_id}` to check status and read the results. A `Location` response header points to the same URL. Use `kind: "case"` and an exact ID returned by `/api/cases` to run one case, including a specific parameter set. Use `Ctrl+C` in the Uvicorn terminal when finished. New starts use a timed child process and the credentials supplied privately to the server.

| Endpoint | Returns or accepts |
| --- | --- |
| `GET /api/health` | The APIForge server's local status |
| `GET /api/target/health` | Results of six service health probes and two room API probes |
| `GET /api/suites` | All, smoke, regression, integration, and module-specific suites |
| `GET /api/cases` | Case IDs, readable names, module, Pytest markers, and credential requirements |
| `POST /api/runs` | One approved suite or case and the local environment |
| `GET /api/runs?limit=30&offset=0` | Recent runs and counts, with pagination |
| `GET /api/runs/{run_id}` | Execution state, timestamps, duration, case results, failures, and report links |
| `GET /api/runs/{run_id}/logs` | Sanitized execution and HTTP diagnostic lines |
| `GET /api/runs/{run_id}/reports/{format}` | Downloadable JSON, CSV, HTML, or Allure result ZIP after the run finishes |

## How the runner works

1. **Choose a selection.** The request names an entry from the catalog. The worker builds its Pytest command from those known IDs. The server only permits the `local` environment, one active execution, and three starts per rolling 15 seconds. An active run triggers `409`. Reaching the start limit triggers `429` with `Retry-After`.
2. **Check prerequisites and run.** Once the execution is queued, it moves to `running`. The worker checks required credentials and probes the local Docker services. It launches Pytest with a default 120-second execution limit. The trusted server process can configure the limit with `APIFORGE_RUN_TIMEOUT_SECONDS`.
3. **Record outcomes.** The [Pytest bridge](../test_runner/pytest_bridge.py) writes one structured record per completed test. The worker stores the results and summary together in SQLite. A run is `completed` when Pytest returned its full set of results, including assertion failures. A run is `failed` when the runner cannot complete it, for example because of unavailable prerequisites or a timeout. Captured categories distinguish assertion, network, automation, environment, interrupted, timeout, and skipped outcomes. An assertion failure does not file a defect.
4. **Review evidence.** Reports use the same stored results as the API. Logs contain method, path, HTTP status, timing and controlled failure details. The worker discards raw Pytest output and removes its temporary result directory. The [Phase 4 guide](ADVANCED_AUTOMATION.md) covers the standalone Allure workflow.

The default history directory is `runner-data/`. `APIFORGE_RUNNER_DATA_DIR` can select a separate writable directory at server startup. The runner takes an exclusive lock for each history directory while it is active. Use one server per Docker sandbox. Binding to Windows loopback and keeping the local-only middleware enabled are part of the local execution setup. A hard timeout can interrupt a test before fixture cleanup. Inspect the sandbox before retrying a timed-out state-changing run.

## Observed Windows verification

The final API verification ran on December 30, 2026 at 01:22 IST against the running local Restful Booker Platform 2.2. FastAPI 0.162.5 and Uvicorn 0.54.0 ran under Python 3.10.8. The target returned eight healthy probes, and the catalog returned 42 cases and 11 suites.

| Live check | Actual result |
| --- | --- |
| All cases | Completed in 5.41 s. 41 passed, one failed, zero skipped. The missing room still returned HTTP 500 instead of HTTP 404. |
| Smoke suite | Completed in 1.64 s. 5 passed. |
| Individual room minimum-price case | Completed in 1.38 s. The chosen parameterized case passed. |
| Missing credentials | Failed during preflight as `environment_error` with zero cases started. |
| Short timeout | Failed as `timeout` with a 0.01-second verification limit and zero completed cases. |
| Concurrent start and rate limit | An overlapping start returned 409. A fourth start in the admission window returned 429 with `Retry-After`. |
| Request validation | Unknown selection returned 404, a different environment or extra arguments returned 422, non-JSON returned 415, and a foreign browser origin returned 403. |
| Restart and reports | The same execution and case results remained available after restarting Uvicorn. JSON, CSV and HTML downloads and sanitized logs matched the stored results. |

The verification snapshot contains five runs and 48 test rows in `runner-data/phase5-check-jhmfud62/history.sqlite3`. The report downloads from the full run are in the same directory as `verification-report.json`, `verification-report.csv`, and `verification-report.html`. This run history uses a separate verification directory so the default history starts clean.

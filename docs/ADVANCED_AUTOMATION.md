# Phase 4 API automation and reporting

Phase 4 adds 24 checks to the 18 existing checks for Restful Booker Platform 2.2. The tests run against the isolated local Docker instance. The report combines actual Pytest outcomes, sanitized HTTP observations, and test durations.

| Area | What the tests check |
| --- | --- |
| Data-driven boundaries | Three tests each run with four parameter sets. Room price uses `0`, `1`, `999`, and `1000`. Booking first-name length uses `2`, `3`, `18`, and `19`. Message subject length uses `4`, `5`, `100`, and `101`. These exercise the edges in the pinned Room, Booking, and Message models. |
| JSON Schema | Six reusable schemas describe room lists, booking summaries, unavailable-room lists, room reports, message counts, and validation errors. Checks cover required fields, types, nested structures, and date formats. Tests that check nested booking or report entries create a reservation so those checks actually inspect an entry. |
| API chaining | A guest booking uses the room ID created during setup. The returned booking ID is then used to read and cancel the reservation. The Room and Report services must show availability and calendar changes before and after cancellation. Other scenarios confirm a conflicting reservation leaves the first one intact, and an enquiry can be read, marked read, and removed. |
| API-level persistence and cleanup | Tests read saved state back through the APIs and check the state after cancellation or deletion. Fixtures track IDs returned by successful creates, clean up only those records, and revoke their own sessions. The default target keeps H2 embedded with TCP access disabled, so these are API-level persistence checks. |
| Response time | Four read endpoints have a configurable single-request budget of `2000` ms by default. `APIFORGE_MAX_RESPONSE_MS` sets a different budget. Pytest prints count, average and maximum per method and route, and the same statistics are attached to Allure. These are sequential local checks. |
| Allure | The report groups the cases by suite and shows failed assertions, elapsed time, and named workflow steps. HTTP attachments contain method, path, status and elapsed milliseconds only. |

## Run and generate a report

Follow the [Windows target setup](../target_app/README.md) and the [Phase 3 setup](AUTOMATION.md#run-locally-in-powershell-7) to start Docker and set the local credentials. In PowerShell, from the repository root:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

$run = Get-Date -Format 'yyyyMMdd-HHmmss'
$results = "allure-results/phase4-$run"
$report = "allure-report/phase4-$run"
.\.venv\Scripts\python.exe -m pytest -q --tb=short --alluredir $results --allure-no-capture
$testExit = $LASTEXITCODE
npx.cmd --yes allure@3.34.1 generate $results --config allurerc.mjs --output $report
```

Pytest writes machine-readable results to `$results`. Allure 3, running on Node 22.18 or newer, turns those results into an HTML report. Run the generation command even when `$testExit` is `1` to preserve failure evidence. The run-specific paths keep results from different runs separate. Open `index.html` under `$report` directly in a browser. [Allure Pytest integration](https://allurereport.org/docs/pytest/) · [Allure 3 report generation](https://allurereport.org/docs/v3/generate-report/)

Use `-m smoke` for five quick checks, `-m regression` for the full suite, or `-m boundary`, `-m schema`, `-m integration`, and `-m timing` to focus on an area. `-m negative` selects rejection and missing-resource cases. The [Phase 2 execution record](MANUAL_EXECUTION.md#confirmed-functional-mismatch) tracks the known missing-room status mismatch.

## Observed results

Recorded December 30, 2026 at 01:05 IST on Windows against local Restful Booker Platform 2.2. The health preflight passed 8/8. Python 3.10.8, Pytest 8.4.2, Allure Pytest 2.17.0 and Allure CLI 3.34.1 were used.

| Group | Passed | Failed |
| --- | ---: | ---: |
| Phase 3 baseline cases | 17 | 1 |
| Data-driven boundary cases | 12 | 0 |
| Dedicated schema cases | 5 | 0 |
| Integration workflows | 3 | 0 |
| Response-time cases | 4 | 0 |
| **Full suite** | **41** | **1** |
| Smoke selection, run separately | 5 | 0 |

The full suite ran 42 cases in 5.21 seconds with zero skips and exited with code 1. The only failure was `GET /room/2147483647`: expected HTTP 404, observed HTTP 500 (`RBP-ROOM-001`). The smoke selection passed in 0.34 seconds and exited with code 0. The four response-time checks measured 6.87 ms for Room list, 9.48 ms for Booking summary, 44.06 ms for the room report, and 9.17 ms for Message count, all below the 2,000 ms budget. Allure includes 42 case-level HTTP attachments and an aggregate across 190 responses with an overall average of 16.44 ms, including fixture traffic and requests that returned expected errors.

The before-and-after snapshot matched for room IDs, message IDs and per-room booking summary counts. The workflow tests separately verified booking cancellation and message removal via subsequent API reads. The standalone report was generated under `allure-report/phase4-20261230-010540-standalone/index.html`. Its structured summary confirmed 41 passes and one failure. Generated results and reports are local build artifacts.

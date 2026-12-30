# Phase 3 API automation

Phase 3 turns selected [manual checks](TEST_CASES.md) into repeatable Pytest tests and adds room and booking lifecycle coverage. Restful Booker Platform 2.2 runs in the local Docker sandbox. See [Phase 4](ADVANCED_AUTOMATION.md) for the expanded suite and latest results.

## How it works

| Component | What it does |
| --- | --- |
| [Pinned Python requirements](../requirements.txt) and [Pytest configuration](../pytest.ini) | Install Pytest and Requests into a virtual environment and define where tests live and how test categories are selected. A virtual environment keeps these packages local to APIForge. |
| [Reusable HTTP client](../automation/core/http.py) and [status assertion](../automation/core/assertions.py) | Send requests with a timeout and give a clear failure if the API returns a different status. Logs record the method, path, response status and elapsed time. Credential values, cookies, bodies and query strings stay out of these logs. |
| [Target configuration](../automation/targets/restful_booker/config.py) and [API clients](../automation/targets/restful_booker/clients.py) | Keep Restful Booker ports and operations together. For example, `booker.bookings.summary(id)` sends the GET request with the right query parameter. Another application can add its own clients and reuse the HTTP layer. |
| [Fixtures](../automation/targets/restful_booker/conftest.py) | Set up each test's HTTP session and close it afterward. Tests that need administrator access request a login fixture. Requests keeps the session cookie on that session, so the Booking service can receive it on a later call. Temporary records are cleaned up from the IDs returned by the API. |
| [Auth tests](../automation/targets/restful_booker/tests/test_auth.py), [room tests](../automation/targets/restful_booker/tests/test_rooms.py), [booking tests](../automation/targets/restful_booker/tests/test_bookings.py) | Send real requests and compare responses with the target contract. For example, the booking lifecycle creates a reservation for a temporary room, reads it, updates it, cancels it and verifies that the booking no longer appears in that room's booking list. |

The fixture first creates its own uniquely named room for booking lifecycle tests. After each test, booking cleanup runs before room cleanup and the login session is revoked last. Read-only checks can use the seeded rooms. The target configuration uses the three approved loopback service addresses. It ignores system proxy settings and the shared HTTP client disables redirects. `APIFORGE_HTTP_TIMEOUT` optionally sets the Requests connect/read timeout in seconds, with a default of `5`.

## Run locally in PowerShell 7

Start the target as described in the [Windows setup guide](../target_app/README.md), then run these commands from the APIForge root. A Windows terminal can reach the ports published by Docker Desktop.

```powershell
python scripts/check_target.py
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

$env:APIFORGE_RBP_USERNAME = Read-Host 'Local Restful Booker username'
$env:APIFORGE_RBP_PASSWORD = Read-Host 'Local Restful Booker password' -MaskInput

.\.venv\Scripts\python.exe -m pytest -vv --tb=short
.\.venv\Scripts\python.exe -m pytest -q -m smoke

Remove-Item Env:APIFORGE_RBP_USERNAME,Env:APIFORGE_RBP_PASSWORD
```

Use the private sandbox login from the pinned upstream setup. `Read-Host -MaskInput` keeps the password off the terminal display. The environment variables are needed by the tests that log in. Command-line arguments can also select a module such as `automation/targets/restful_booker/tests/test_auth.py`, or a marker such as `-m negative`. `--collect-only` lists available tests. Add `-o log_cli=true` to see sanitized HTTP logs during execution. [Pytest fixtures guide](https://docs.pytest.org/en/stable/how-to/fixtures.html) · [Requests session guide](https://requests.readthedocs.io/en/latest/user/advanced/#session-objects)

## Observed results

Executed directly on the Windows host on December 30, 2026 at 00:44 IST with Python 3.10.8, Pytest 8.4.2 and Requests 2.34.2. The target preflight passed **8/8** checks and `pip check` found no broken requirements.

| Selection | Passed | Failed | Skipped | Notes |
| --- | ---: | ---: | ---: | --- |
| Authentication | 4 | 0 | 0 | Valid session, invalid login, missing password and logout |
| Rooms | 5 | 1 | 0 | Absent room returned HTTP 500. The contract expects HTTP 404. |
| Bookings | 8 | 0 | 0 | Protected and public reads, rejected inputs, missing booking and full lifecycle |
| **Full run** | **17** | **1** | **0** | 18 collected, 4.59 s, exit code 1 |
| Smoke selection, run separately | 5 | 0 | 0 | 13 deselected, 0.55 s, exit code 0 |

The failing assertion was `GET /room/2147483647 returned HTTP 500. Expected HTTP 404.` It reproduces [RBP-ROOM-001](MANUAL_EXECUTION.md#confirmed-functional-mismatch). The same three room IDs were present before and after the full run, and the booking lifecycle check confirmed cancellation through a follow-up list request. The test retained the 404 expectation so a future upstream fix will be visible.

Selected Phase 2 checks covered here include the four login/validation/logout observations, absent and seeded room reads, protected booking reads, public summaries and required availability dates. The full-suite failure is tracked against the upstream sandbox. Phase 4 will expand coverage after approval.

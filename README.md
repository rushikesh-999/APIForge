# APIForge — REST API Automation & Quality Engineering Platform

**Test. Validate. Automate. Deliver Quality.**

Manual API checks are useful for discovery and difficult to repeat consistently. APIForge turns those checks into a reusable **42-case Pytest suite** and connects the suite to a **nine-page dashboard**. Its goals are to make API behavior repeatable to test, keep execution evidence traceable, and give reviewers a safe way to explore recorded results.

![APIForge live dashboard overview with the final verified regression results](docs/screenshots/live-overview.png)

[Live test runner](docs/screenshots/live-runner-failure.png) · [API Explorer](docs/screenshots/live-explorer.png) · [Reports and analytics](docs/screenshots/live-reports.png) · [Recorded portfolio](docs/screenshots/portfolio-overview.png)

## Verified results

| Verification | Observed outcome |
| --- | --- |
| Live dashboard full suite | 41 passed, 1 failed, 0 skipped |
| Live dashboard smoke suite | 5 passed |
| Individual room-price boundary case | 1 passed |
| Isolated Docker smoke and regression | 5 passed in smoke. 41 passed and 1 failed in regression. |
| Postman collection replayed with Newman | 25 passed, 1 failed |
| Read-only portfolio | Nine routes verified in a browser with zero API requests |

The full suite consistently reproduces **RBP-ROOM-001**. An absent room returns HTTP 500 against the expected HTTP 404. The assertion remains in the suite and its report evidence is linked to a confirmed defect. [Final verification](docs/VERIFICATION.md) · [Recorded result sample](docs/evidence/phase8-results.json) · [Defect record](docs/MANUAL_EXECUTION.md#confirmed-functional-mismatch)

## What the project tests

- **Authentication and authorization** — login, cookie handling, logout, and approval checks for protected operations.
- **Rooms and bookings** — reads, creation, updates, cancellation, availability checks, conflicts, boundary inputs, and a reservation that changes the report calendar.
- **Messaging and response contracts** — message boundaries and lifecycle, six JSON Schemas, and four single-request response-time checks.
- **Evidence and cleanup** — parameterized cases, disposable fixture records, structured results, and independent checks that the sandbox returns to its seeded state.

APIForge tests **Restful Booker Platform 2.2**, the bed-and-breakfast training application maintained by Mark Winteringham and contributors. The Docker services are pinned to upstream Linux amd64 image manifests. The separately checked-out upstream source is ignored by Git and remains under its GPL-3.0 license. [Pinned upstream source](https://github.com/mwinteringham/restful-booker-platform/tree/60865403c827cb880187c71d7ad03c951e8d4f2c) · [Official application setup](target_app/README.md)

The manual testing strategy starts in Postman to establish the API contract. Pytest then automates the checks through shared Requests clients and service-specific fixtures. The dashboard supports live execution, a restricted API Explorer, a searchable catalog, execution history, a defect tracker, report downloads, API documentation, and environment settings. [Test strategy](docs/TEST_STRATEGY.md) · [API inventory](docs/API_INVENTORY.md) · [26 manual cases](docs/TEST_CASES.md) · [Postman collection](postman/APIForge.postman_collection.json) · [Postman environment](postman/APIForge-Local.postman_environment.json)

## Architecture

```mermaid
flowchart LR
    UI[React and TypeScript dashboard] --> API[FastAPI execution engine]
    API --> PT[Pytest approved cases]
    PT --> Core[Shared HTTP and schema checks]
    Core --> RBP[Restful Booker Platform APIs]
    PT --> Evidence[Structured test outcomes and HTTP evidence]
    Evidence --> API
    API --> DB[(SQLite run history and defects)]
    API --> Reports[JSON, CSV, HTML and Allure]
    DB --> Export[Selected recorded snapshot]
    Export --> Portfolio[Static read-only portfolio]
```

| Layer | Tools and code |
| --- | --- |
| Automation | Python, Pytest, Requests and JSON Schema in [`automation/`](automation/) |
| Execution | FastAPI, Uvicorn and SQLite in [`test_runner/`](test_runner/) |
| Dashboard | React, TypeScript, Vite, Tailwind CSS, Lucide and Recharts in [`dashboard/`](dashboard/) |
| CI and reporting | Docker Compose, GitHub Actions, JUnit, and Allure |

[Architecture, design decisions and how to add another target](ARCHITECTURE.md)

## Run the live project locally

Use Windows PowerShell 7, Python 3.10+, Node 22.18+, Git, and Docker Desktop with Linux amd64 containers. In the APIForge root, start the pinned target and check readiness.

```powershell
docker compose pull
docker compose up -d --pull never
python scripts/check_target.py
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Enter the local sandbox login privately when prompted. The pinned upstream checkout documents the fixture account. Start FastAPI in this terminal. [Target setup and fixture account reference](target_app/README.md)

```powershell
$env:APIFORGE_RBP_USERNAME = Read-Host 'Local sandbox username'
$env:APIFORGE_RBP_PASSWORD = Read-Host 'Local sandbox password' -MaskInput
.\.venv\Scripts\python.exe -m uvicorn test_runner.main:app --host 127.0.0.1 --port 8000 --workers 1 --no-proxy-headers --no-access-log
```

In a second terminal, install the dashboard packages and start Vite.

```powershell
npm.cmd --prefix dashboard ci
npm.cmd --prefix dashboard run dev
```

Open [APIForge](http://127.0.0.1:5173/) and select **Test Runner → Smoke → Run tests**. Use **Execution History** to open the same result again, and **Reports & Analytics** to download evidence. [Dashboard user guide](docs/DASHBOARD.md) · [FastAPI execution guide](docs/EXECUTION_ENGINE.md)

## Run from the terminal or in CI

With the sandbox credentials set in your terminal, run the appropriate Pytest marker.

```powershell
.\.venv\Scripts\python.exe -m pytest -m smoke -q
.\.venv\Scripts\python.exe -m pytest -m regression -q --tb=short
```

To use a fresh Docker project, run `python scripts/run_isolated_ci.py smoke --artifacts ci-artifacts/my-smoke`. Use `regression` and a separate output directory for the complete suite. The [GitHub Actions workflow](.github/workflows/quality.yml) uses the same entry point and configures artifact upload even when a test fails. It also builds the static portfolio. [CI artifact and report instructions](docs/CI_AND_PORTFOLIO.md#github-actions) · [Generate an Allure report locally](docs/ADVANCED_AUTOMATION.md#run-and-generate-a-report)

## Open the recorded portfolio

[Read-only portfolio on GitHub Pages](https://rushikesh-999.github.io/APIForge/) · [Hosted tests and report downloads](https://github.com/rushikesh-999/APIForge/actions/workflows/quality.yml)

```powershell
npm.cmd --prefix dashboard ci
npm.cmd --prefix dashboard run build:portfolio
npm.cmd --prefix dashboard run preview:portfolio
```

Open [the local preview](http://127.0.0.1:4173/). For hosting, deploy the contents of `dashboard/dist-portfolio/` to a static site host. Recorded executions are labeled with their capture time. The public build uses the checked-in sanitized snapshot and requires no backend or test credentials. [Deployment and snapshot refresh guide](docs/CI_AND_PORTFOLIO.md#preview-and-host-the-portfolio)

## Current limits and next improvements

- The regression suite reports one known upstream failure and exits with code 1. Timing checks are single requests on a local sandbox and do not measure load performance.
- Target persistence is verified through API operations. SQLite stores APIForge execution history and defects.
- Possible follow-ups include a second approved target and automated runner API contract tests.

[Project milestones](PROJECT_PLAN.md) · [Final verification and report evidence](docs/VERIFICATION.md) · [Resume bullets, LinkedIn draft, interview answers and demo plan](docs/CAREER_MATERIALS.md)

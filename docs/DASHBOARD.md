# Phase 6 dashboard

The dashboard is a React and TypeScript application styled with Tailwind CSS, with Lucide icons and Recharts based on actual backend results. Browser requests go to FastAPI through Vite's local API proxy. FastAPI runs Pytest, checks the local target, and stores execution history and manually recorded defects in SQLite.

## Start it locally

1. Start Restful Booker Platform with `docker compose up -d --pull never` from the APIForge root. See the [target setup](../target_app/README.md) for the first image pull.
2. Start FastAPI on `127.0.0.1:8000` in the first terminal. Follow the [execution engine guide](EXECUTION_ENGINE.md) to supply the local test account privately to that process.
3. Run these commands in a second terminal from the APIForge root:

   ```powershell
   npm.cmd --prefix dashboard ci
   npm.cmd --prefix dashboard run dev
   ```

4. Open [APIForge](http://127.0.0.1:5173/) and use **Test Runner → Smoke → Run tests**. The request obtains an execution ID. The page refreshes that execution until results are available. Open **Execution History** to revisit the same record.

To verify the production bundle, run `npm.cmd --prefix dashboard run build`. `npm.cmd --prefix dashboard run preview` serves the built files and the same local API proxy on port 5173. Use one Vite server at a time on that port. [Vite server proxy documentation](https://vite.dev/config/server-options.html#server-proxy) · [Tailwind Vite integration](https://tailwindcss.com/docs/installation/using-vite)

## What each page does

| Page | What to try |
| --- | --- |
| Overview | Check target health, available cases, latest outcome and timings, suite trends, module counts and recent failures. A fresh database shows empty states. |
| API Explorer | Select an approved endpoint and send a request. Inspect the HTTP status, response time, byte count, JSON and allowed response headers. Protected reads and session validation use a temporary backend-managed session. |
| Test Cases | Search the real catalog, filter by module or marker, sort rows, expand a case to see its expected behavior and open its latest result. |
| Test Runner | Select a suite or exact parameterized case, start Pytest, and inspect its status, individual results, assertions, HTTP exchanges and sanitized logs. |
| Execution History | Page through persisted results and open one execution to inspect its details. |
| Defect Tracker | Record a verified issue manually. Link it from a failed result or enter the related case and execution ID. Update the defect's status as it progresses. |
| Reports & Analytics | Select an execution, review trends, outcomes, module results, endpoint timings and recent failure counts. Download JSON, CSV, HTML or Allure results. |
| API Documentation | See the approved Explorer operations, upstream controller routes and links to the pinned repository and maintainer's Postman documentation. |
| Settings | Review the local target, mode, rate and timeout settings, live health probes, and switch between light and dark themes. |

An Allure ZIP contains the selected run's real case outcomes and sanitized HTTP observations in Allure's result format. Extract it and point the [Allure generator](ADVANCED_AUTOMATION.md#run-and-generate-a-report) at the extracted directory to render an HTML report. The front end uses the latest result per case for the catalog and the most recent 20 completed runs for frequent failures. It reads run totals from persisted Pytest output. [Allure result format](https://allurereport.org/docs/how-it-works-test-result-file/)

The Explorer only accepts predefined destinations and approved inputs. It strips private fields and sensitive response headers from the display. Backend environment variables control the response-time budget and timeouts. The browser stores only the selected theme locally. Execution and defect records are held in the configured backend data directory.

## Observed verification

Verified the production build in a local Edge browser on December 30, 2026 at 01:49 IST against Restful Booker Platform 2.2. All nine pages loaded. The first-use Overview displayed an empty history before the browser started any runs.

| Selection launched from the dashboard | Actual result |
| --- | --- |
| All 42 approved cases | 41 passed, 1 failed. The known absent-room check expected HTTP 404 and received HTTP 500. |
| Individual minimum-price case | 1 passed. The exact approved parameterized case ran. |
| Smoke suite | 5 passed. |

The Explorer returned HTTP 200 for the room list, managed-session validation, and protected booking list. Guest names were redacted, and an unknown endpoint was rejected. The verified room defect was saved from its failed case and remained **Confirmed** after FastAPI restarted. The desktop and 390-pixel mobile layouts, navigation, theme persistence, result details, logs, charts and four report downloads were checked in the browser. The downloaded Allure results rendered to an HTML report with 41 passes and one failure.

The verification database is separate from the default history. Generated screenshots, report downloads, and the rendered Allure report are in the local artifact directory `runner-data/phase6-check-1pKORJ/`.

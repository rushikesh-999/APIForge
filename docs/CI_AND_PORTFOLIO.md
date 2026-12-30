# Phase 7 CI and read-only portfolio

APIForge runs two isolated checks in GitHub Actions and builds a separate static dashboard for portfolio viewers. The normal local dashboard still uses FastAPI and live Pytest executions. The portfolio uses a checked-in snapshot refreshed during the [final verification](VERIFICATION.md) and can be hosted as static files.

## Run the CI setup on your computer

Use Docker Desktop with Linux amd64 containers and current Docker Compose. Work from the APIForge root. The local Phase 1 sandbox can stay running.

```powershell
python scripts/run_isolated_ci.py smoke --artifacts ci-artifacts/my-smoke
python scripts/run_isolated_ci.py regression --artifacts ci-artifacts/my-regression
```

Choose fresh output directories for each run. The script gives each suite a new project name, removes the published ports inherited from the local Compose file, and starts a private Docker network. It builds a pinned Python test container, waits for the eight target probes, and lets Pytest connect only to the named services. It reads the pinned upstream training fixture login into memory and supplies it to the test container without printing the values. At the end it removes the containers and network belonging to that CI project. [Compose project names](https://docs.docker.com/compose/how-tos/project-name/) · [Compose merge rules](https://docs.docker.com/reference/compose-file/merge/#reset-value)

Each suite directory records `ci-status.json`, target health and Compose state. A test run also writes `junit.xml`, structured case results in `results.jsonl`, and the raw `allure-results/` directory. To render a report locally from those actual results:

```powershell
npx.cmd --yes allure@3.34.1 generate ci-artifacts/my-regression/allure-results --config allurerc.mjs --output ci-artifacts/my-regression/allure-report
```

Open `allure-report/index.html` within the suite directory. The regression command returns a failing exit code while the upstream missing-room bug remains. The assertion still expects HTTP 404. [Known room defect](MANUAL_EXECUTION.md#confirmed-functional-mismatch)

## GitHub Actions

The [quality workflow](../.github/workflows/quality.yml) starts on pushes, pull requests, and manual dispatches. An Ubuntu matrix runs `smoke` and `regression` independently, so a failure in one job does not cancel the other. A third job builds the live dashboard and static portfolio. It uploads the latter as `apiforge-portfolio-site`. [Hosted workflow runs](https://github.com/rushikesh-999/APIForge/actions/workflows/quality.yml)

In GitHub's **Actions** tab, open a workflow run and use **Artifacts** to download `apiforge-smoke-evidence` or `apiforge-regression-evidence`. The report rendering and artifact upload steps run after failed tests as well as passing ones, and artifacts are retained for 14 days. The workflow pins the official Actions by commit and uses read-only repository permissions. [GitHub Actions artifacts](https://github.com/actions/upload-artifact)

## Preview and host the portfolio

From the APIForge root, install the dashboard packages and build the portfolio:

```powershell
npm.cmd --prefix dashboard ci
npm.cmd --prefix dashboard run build:portfolio
npm.cmd --prefix dashboard run preview:portfolio
```

Open [the portfolio preview](http://127.0.0.1:4173/). It displays the capture time, recorded executions, analytics, a linked verified defect, and downloadable recorded JSON. The runner and Explorer explain their read-only state, and defect editing controls are hidden. The portfolio build reads its bundled snapshot and does not send requests to FastAPI or the target. No backend process, sandbox service, or credential is needed to host it.

The [Pages workflow](../.github/workflows/pages.yml) publishes `dashboard/dist-portfolio/` on pushes to `main`. In repository settings, the Pages publishing source is **GitHub Actions**. The bundle uses relative asset paths and hash-based navigation for repository subpaths and bookmarked pages. Keep the live FastAPI service bound to the local machine. [Open the hosted portfolio](https://rushikesh-999.github.io/APIForge/) · [GitHub Pages custom workflows](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages)

To refresh the snapshot, use the local history database and explicitly select completed runs. For example, from this workspace:

```powershell
.\.venv\Scripts\python.exe -m scripts.export_portfolio runner-data/phase8-final-ca5KN2/history.sqlite3 --run 0fe7c949-f759-42f9-8fdd-ac375df50d0a --run dbef2218-1cfe-4398-abeb-b8f5fc3eca4d --run 93b0b4d0-6b8f-4252-b806-9f1e82630962 --defect 7716eb63-2bdf-4b78-b4d8-9c2cb6d08c34
```

The script opens SQLite read-only and exports selected outcomes, approved metadata and sanitized HTTP evidence. The optional defect export keeps the saved status and links and uses the approved expected behavior and observed HTTP codes for its public description. Review the resulting snapshot before hosting it. The current recording contains three Phase 8 runs, 48 test results, and one linked defect.

## Observed Phase 7 verification

| Check | Local result |
| --- | --- |
| Docker smoke | 5 passed, 37 deselected, exit code 0. All eight private target probes passed. |
| Docker regression | 41 passed, one failed, exit code 1. All eight probes passed. The only failure was the absent room returning HTTP 500 instead of HTTP 404. |
| Isolation and cleanup | Both temporary projects had zero published ports. Their containers and networks were removed; the regular local sandbox stayed running. |
| Reports | JUnit, structured Pytest results, and rendered Allure agreed on the two suites' counts. |
| GitHub workflow | Passed actionlint 1.7.12 during local verification. [Hosted workflow history](https://github.com/rushikesh-999/APIForge/actions/workflows/quality.yml) |
| Static portfolio | All nine routes, an execution bookmark refreshed under a hosted-style subpath, read-only controls, and a recorded JSON download worked in Edge with zero API requests. |
| Live dashboard | The local **Run tests** button still ran smoke against FastAPI and returned 5 passes. |

The local verification reports are in `ci-artifacts/phase7-verify-smoke/` and `ci-artifacts/phase7-verify-regression/`. The static site was built into `dashboard/dist-portfolio/`. A recorded-view screenshot and JSON download from browser verification are in `ci-artifacts/phase7-browser-vp9uvM/`.

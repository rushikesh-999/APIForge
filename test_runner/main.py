"""Local FastAPI entry point for approved APIForge executions."""

import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, Literal
from uuid import UUID

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, ConfigDict, StringConstraints
from starlette.middleware.trustedhost import TrustedHostMiddleware

from automation.core.config import positive_number
from test_runner.defects import router as defects_router
from test_runner.engine import ROOT, Engine, target_health
from test_runner.explorer import router as explorer_router
from test_runner.reports import allure_archive, log_lines, render_report
from test_runner.storage import RATE_LIMIT, RATE_WINDOW_SECONDS, History, RateLimited, RunBusy, exclusive_runner

_LOCAL_HOSTS = ("127.0.0.1", "localhost")
_REPORT_FORMATS = ("json", "csv", "html", "allure")


class RunRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    kind: Literal["suite", "case"]
    id: Annotated[str, StringConstraints(min_length=1, max_length=300)]
    environment: Literal["local"] = "local"


@asynccontextmanager
async def lifespan(app):
    data_dir = Path(os.environ.get("APIFORGE_RUNNER_DATA_DIR", ROOT / "runner-data")).expanduser().resolve()
    with exclusive_runner(data_dir):
        history = History(data_dir)
        history.initialize()
        engine = Engine(history)
        app.state.engine = engine
        try:
            yield
        finally:
            engine.close()


app = FastAPI(title="APIForge Execution Engine", version="0.1.0", lifespan=lifespan)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=list(_LOCAL_HOSTS), www_redirect=False)
app.include_router(explorer_router)
app.include_router(defects_router)


@app.middleware("http")
async def local_requests(request, call_next):
    if request.client is None or request.client.host not in (*_LOCAL_HOSTS, "::1"):
        return JSONResponse({"detail": "The execution engine is local-only."}, status_code=403)
    if request.method in ("POST", "PATCH"):
        origin = request.headers.get("origin")
        if origin is not None and origin != f"http://{request.headers.get('host', '')}":
            return JSONResponse({"detail": "Cross-origin execution requests are disabled."}, status_code=403)
        content_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
        if content_type != "application/json":
            return JSONResponse({"detail": "Send an application/json request."}, status_code=415)
    return await call_next(request)


@app.exception_handler(RequestValidationError)
async def invalid_input(request, error):
    return JSONResponse({"detail": "The request does not match the supported input."}, status_code=422)


@app.get("/api/health")
def health():
    return {"status": "up", "mode": "local"}


@app.get("/api/target/health")
def check_sandbox():
    return target_health()


@app.get("/api/settings")
def settings(request: Request):
    return {"target": "Restful Booker Platform 2.2", "environment": "local", "mode": "live",
            "request_timeout_seconds": positive_number("APIFORGE_HTTP_TIMEOUT", 5),
            "response_budget_ms": positive_number("APIFORGE_MAX_RESPONSE_MS", 2000),
            "run_timeout_seconds": request.app.state.engine.timeout,
            "run_rate_limit": RATE_LIMIT, "run_rate_window_seconds": RATE_WINDOW_SECONDS}


@app.get("/api/suites")
def suites(request: Request):
    return list(request.app.state.engine.suites.values())


@app.get("/api/cases")
def cases(request: Request):
    return list(request.app.state.engine.cases.values())


@app.get("/api/cases/latest")
def latest_case_results(request: Request):
    return request.app.state.engine.history.latest_cases()


@app.get("/api/analytics/failures")
def recent_failures(request: Request, limit: Annotated[int, Query(ge=1, le=50)] = 20):
    return request.app.state.engine.history.recurring_failures(limit)


@app.post("/api/runs", status_code=202)
def start_run(selection: RunRequest, request: Request, response: Response):
    try:
        run = request.app.state.engine.submit(selection.kind, selection.id)
    except KeyError:
        raise HTTPException(404, "Unknown approved test selection.") from None
    except RunBusy:
        raise HTTPException(409, "An execution is already queued or running.") from None
    except RateLimited as error:
        raise HTTPException(429, "Too many starts. Try again later.",
                            headers={"Retry-After": str(error.retry_after)}) from None
    response.headers["Location"] = f"/api/runs/{run['id']}"
    return run


@app.get("/api/runs")
def history(request: Request, limit: Annotated[int, Query(ge=1, le=100)] = 30,
            offset: Annotated[int, Query(ge=0)] = 0):
    return request.app.state.engine.history.list(limit, offset)


def _run(request, run_id):
    run = request.app.state.engine.history.get(str(run_id))
    if run is None:
        raise HTTPException(404, "Execution not found.")
    return run


@app.get("/api/runs/{run_id}")
def run_detail(run_id: UUID, request: Request):
    run = _run(request, run_id)
    formats = _REPORT_FORMATS if run["results"] else ("json", "csv", "html")
    run["reports"] = {
        name: f"/api/runs/{run['id']}/reports/{name}" for name in formats
    } if run["finished_at"] else {}
    return run


@app.get("/api/runs/{run_id}/logs")
def run_logs(run_id: UUID, request: Request):
    return {"lines": log_lines(_run(request, run_id))}


@app.get("/api/runs/{run_id}/reports/{format_name}")
def report(run_id: UUID, format_name: Literal["json", "csv", "html", "allure"], request: Request):
    run = _run(request, run_id)
    if not run["finished_at"]:
        raise HTTPException(409, "Reports are available after the run finishes.")
    if format_name == "allure":
        if not run["results"]:
            raise HTTPException(409, "This execution has no case results to export to Allure.")
        content, media_type = allure_archive(run), "application/zip"
        extension = "allure.zip"
    else:
        content, media_type = render_report(run, format_name)
        extension = format_name
    return Response(content, media_type=media_type, headers={
        "Content-Disposition": f'attachment; filename="apiforge-{run_id}.{extension}"',
        "Content-Security-Policy": "default-src 'none'",
        "X-Content-Type-Options": "nosniff",
    })

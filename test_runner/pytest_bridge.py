"""Write approved test metadata and sanitized test results as structured JSON."""

import json
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

import pytest
from requests.exceptions import ConnectionError, Timeout

from automation.core.assertions import HttpStatusMismatch
from automation.pytest_support import CASE_HTTP_OBSERVATIONS

_PHASES = pytest.StashKey[list[dict]]()


def pytest_addoption(parser):
    group = parser.getgroup("apiforge")
    group.addoption("--apiforge-catalog", metavar="FILE")
    group.addoption("--apiforge-results", metavar="FILE")


def _metadata(item):
    return {
        "id": item.nodeid,
        "name": item.name.removeprefix("test_").replace("_", " "),
        "module": Path(item.path).stem.removeprefix("test_"),
        "categories": sorted({mark.name for mark in item.iter_markers()} - {"parametrize"}),
        "requires_credentials": "credentials" in item.fixturenames,
    }


def pytest_collection_finish(session):
    if path := session.config.getoption("--apiforge-catalog"):
        Path(path).write_text(json.dumps([_metadata(item) for item in session.items]), encoding="utf-8")


def _issue(report, call):
    exception = call.excinfo.value
    if isinstance(exception, HttpStatusMismatch):
        return {
            "category": "assertion_failure" if report.when == "call" else "automation_error",
            "phase": report.when,
            "reason": str(exception),
            "expected": exception.expected,
            "actual": exception.actual,
        }
    if isinstance(exception, (ConnectionError, Timeout)):
        category = "network_error"
    elif report.when == "call" and isinstance(exception, (AssertionError, pytest.fail.Exception)):
        category = "assertion_failure"
    else:
        category = "automation_error"
    return {"category": category, "phase": report.when, "reason": f"{type(exception).__name__} during {report.when}."}


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    path = item.config.getoption("--apiforge-results")
    if not path:
        return

    phase = {"report": report, "issue": _issue(report, call) if report.failed and call.excinfo else None}
    phases = item.stash.setdefault(_PHASES, [])
    phases.append(phase)
    if report.when != "teardown":
        return

    issues = [entry["issue"] for entry in phases if entry["issue"] is not None]
    if (any(entry["report"].failed and entry["report"].when != "call" for entry in phases)
            or any(issue["category"] != "assertion_failure" for issue in issues)):
        status = "error"
    elif any(entry["report"].failed for entry in phases):
        status = "failed"
    elif any(entry["report"].skipped for entry in phases):
        status = "skipped"
    else:
        status = "passed"

    primary = next(iter(issues), {})
    row = {
        **_metadata(item),
        "status": status,
        "started_at": datetime.fromtimestamp(phases[0]["report"].start, timezone.utc).isoformat(),
        "duration_ms": round(sum(entry["report"].duration for entry in phases) * 1000, 2),
        "error_category": primary.get("category", "skipped" if status == "skipped" else None),
        "expected": primary.get("expected"),
        "actual": primary.get("actual"),
        "issues": issues,
        "http": [asdict(item) for item in item.stash.get(CASE_HTTP_OBSERVATIONS, [])],
    }
    with Path(path).open("a", encoding="utf-8") as output:
        output.write(json.dumps(row) + "\n")

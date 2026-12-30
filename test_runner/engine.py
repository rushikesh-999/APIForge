"""Allowlisted execution of the local Restful Booker Pytest suite."""

import json
import logging
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic

from automation.core.config import positive_number
from automation.targets.restful_booker.case_metadata import describe_case
from scripts.check_target import probe_target

ROOT = Path(__file__).resolve().parents[1]
TARGET_TESTS = "automation/targets/restful_booker/tests"
MODULES = {
    name: f"{TARGET_TESTS}/test_{name}.py"
    for name in ("auth", "rooms", "bookings", "boundaries", "schemas", "integration", "response_times")
}
MARKER_SUITES = {"smoke": "Smoke", "regression": "Regression", "integration": "Integration"}
CREDENTIAL_VARIABLES = ("APIFORGE_RBP_USERNAME", "APIFORGE_RBP_PASSWORD")
CHILD_ENVIRONMENT = (*CREDENTIAL_VARIABLES, "APIFORGE_HTTP_TIMEOUT", "APIFORGE_MAX_RESPONSE_MS",
                     "SYSTEMROOT", "WINDIR", "PATH", "TEMP", "TMP", "TMPDIR")
PYTEST = (sys.executable, "-m", "pytest", "-p", "test_runner.pytest_bridge", "-q", "--tb=no")
logger = logging.getLogger(__name__)


def _pytest(arguments, timeout):
    environment = {key: os.environ[key] for key in CHILD_ENVIRONMENT if key in os.environ}
    environment.update(PYTEST_DISABLE_PLUGIN_AUTOLOAD="1", PYTHONUTF8="1")
    return subprocess.run(
        [*PYTEST, *arguments], cwd=ROOT, env=environment, timeout=timeout,
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        shell=False, check=False,
    ).returncode


def _catalog():
    with TemporaryDirectory(prefix="apiforge-catalog-") as temporary:
        path = Path(temporary) / "catalog.json"
        if _pytest(["--collect-only", "--apiforge-catalog", str(path), *MODULES.values()], 30) != 0:
            raise RuntimeError("Pytest could not collect the approved test modules.")
        cases = json.loads(path.read_text(encoding="utf-8"))
    if not cases or any(case["id"].split("::", 1)[0] != MODULES.get(case["module"]) for case in cases):
        raise RuntimeError("The test catalog contains an unapproved module or is empty.")
    return {case["id"]: describe_case(case) for case in cases}


def _read_results(path, allowed_ids, interrupted=False):
    if not path.exists():
        return []
    results = {}
    for line in path.read_text(encoding="utf-8").splitlines(keepends=True):
        if interrupted and not line.endswith("\n"):
            break
        result = json.loads(line)
        case_id = result["id"]
        if case_id not in allowed_ids or case_id in results:
            raise ValueError("Unexpected test in structured results.")
        results[case_id] = result
    return list(results.values())


def target_health():
    checks = probe_target(timeout=2, environment="local")
    return {
        "environment": "local",
        "target": "Restful Booker Platform 2.2",
        "healthy": all(check["healthy"] for check in checks),
        "checks": checks,
    }


class Engine:
    def __init__(self, history):
        self.history = history
        self.timeout = positive_number("APIFORGE_RUN_TIMEOUT_SECONDS", 120)
        self.cases = _catalog()
        self.suites = {}
        self._add_suite("all", "All approved cases", list(self.cases))
        for marker, name in MARKER_SUITES.items():
            self._add_suite(marker, name, [case["id"] for case in self.cases.values() if marker in case["categories"]])
        for module in MODULES:
            self._add_suite(f"module:{module}", module.replace("_", " ").title(),
                            [case["id"] for case in self.cases.values() if case["module"] == module])
        self.worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix="apiforge-runner")

    def _add_suite(self, suite_id, name, case_ids):
        if not case_ids:
            raise RuntimeError(f"Suite {suite_id} contains no approved tests.")
        self.suites[suite_id] = {"id": suite_id, "name": name, "case_ids": case_ids, "total": len(case_ids)}

    def close(self):
        self.worker.shutdown(wait=True)

    def submit(self, kind, selection_id):
        if kind == "case":
            case_ids = [self.cases[selection_id]["id"]]
        else:
            case_ids = self.suites[selection_id]["case_ids"]
        run = self.history.admit(kind, selection_id, len(case_ids))
        try:
            self.worker.submit(self._execute, run["id"], case_ids)
        except RuntimeError:
            self.history.finish(run["id"], [], 0, error_category="automation_error",
                                error_message="The execution worker is unavailable.")
            return self.history.get(run["id"])
        return run

    def _execute(self, run_id, case_ids):
        clock_started = monotonic()
        rows = []
        exit_code = None
        category = message = None
        try:
            self.history.start(run_id)
            if (any(self.cases[case_id]["requires_credentials"] for case_id in case_ids)
                    and not all(os.environ.get(key) for key in CREDENTIAL_VARIABLES)):
                category = "environment_error"
                message = "Set the local sandbox credentials on the server before running this selection."
            elif not target_health()["healthy"]:
                category = "environment_error"
                message = "The local sandbox failed its health checks."
            else:
                with TemporaryDirectory(prefix="apiforge-run-") as temporary:
                    path = Path(temporary) / "results.jsonl"
                    try:
                        exit_code = _pytest(["--apiforge-results", str(path), *case_ids], self.timeout)
                    except subprocess.TimeoutExpired:
                        category = "timeout"
                        message = "Pytest exceeded the execution time limit. Check for leftover fixture data."
                    rows = _read_results(path, set(case_ids), interrupted=category == "timeout")
                    if category is None and (exit_code not in (0, 1) or len(rows) != len(case_ids)):
                        category = "automation_error"
                        message = "Pytest did not finish with a complete structured result set."
        except Exception as error:
            logger.error("Execution %s encountered %s", run_id, type(error).__name__)
            category = "automation_error"
            message = "The worker could not start Pytest or process the structured results."
        self.history.finish(run_id, rows, round((monotonic() - clock_started) * 1000), exit_code, category, message)

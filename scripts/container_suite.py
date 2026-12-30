"""Run an approved suite after the private Compose sandbox is ready."""

import argparse
import json
import os
from pathlib import Path
from time import monotonic, sleep

import pytest

from scripts.check_target import probe_target, target_environment

ARTIFACTS = Path("/artifacts")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("suite", choices=("smoke", "regression"))
    args = parser.parse_args()
    if target_environment() != "compose":
        parser.error("The container suite requires the private Compose target.")
    if not all(os.environ.get(key) for key in ("APIFORGE_RBP_USERNAME", "APIFORGE_RBP_PASSWORD")):
        parser.error("The sandbox fixture credentials are required.")

    deadline = monotonic() + 120
    while True:
        checks = probe_target(timeout=3)
        ready = all(check["healthy"] for check in checks)
        if ready or monotonic() >= deadline:
            break
        sleep(2)

    (ARTIFACTS / "target-health.json").write_text(json.dumps(checks, indent=2), encoding="utf-8")
    print(f"Private target readiness: {sum(check['healthy'] for check in checks)}/{len(checks)}", flush=True)
    if not ready:
        return 2

    return pytest.main([
        "-q", "--tb=short", "-m", args.suite,
        "-p", "allure_pytest.plugin", "-p", "test_runner.pytest_bridge",
        "--junitxml", str(ARTIFACTS / "junit.xml"), "-o", "junit_logging=no",
        "--alluredir", str(ARTIFACTS / "allure-results"), "--allure-no-capture",
        "--apiforge-results", str(ARTIFACTS / "results.jsonl"),
    ])


if __name__ == "__main__":
    raise SystemExit(main())

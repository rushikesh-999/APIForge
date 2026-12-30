"""Shared Pytest HTTP reporting hooks for any APIForge target."""

import json
import re
from collections import defaultdict
from dataclasses import asdict
from statistics import mean

import allure
import pytest

from automation.core.http import HttpObservation
from automation.pytest_support import CASE_HTTP_OBSERVATIONS

_OBSERVATIONS = pytest.StashKey[list[HttpObservation]]()


def _endpoint_stats(observations):
    grouped = defaultdict(list)
    for observation in observations:
        path = re.sub(r"/\d+(?=/|$)", "/{id}", observation.path)
        grouped[observation.method, path].append(observation.elapsed_ms)

    return [
        {
            "method": method,
            "endpoint": path,
            "requests": len(samples),
            "average_ms": round(mean(samples), 2),
            "maximum_ms": round(max(samples), 2),
        }
        for (method, path), samples in sorted(grouped.items())
    ]


@pytest.fixture(scope="session")
def http_observations(pytestconfig):
    observations: list[HttpObservation] = []
    pytestconfig.stash[_OBSERVATIONS] = observations
    yield observations

    allure.attach(
        json.dumps(_endpoint_stats(observations), indent=2),
        "Endpoint timings for this run",
        allure.attachment_type.JSON,
    )


@pytest.fixture
def observe_http(http_observations, request):
    case_observations: list[HttpObservation] = []
    request.node.stash[CASE_HTTP_OBSERVATIONS] = case_observations

    def record(observation: HttpObservation) -> None:
        case_observations.append(observation)
        http_observations.append(observation)

    yield record

    if case_observations:
        allure.attach(
            json.dumps([asdict(item) for item in case_observations], indent=2),
            "HTTP request and response metadata",
            allure.attachment_type.JSON,
        )


def pytest_terminal_summary(terminalreporter, config):
    if observations := config.stash.get(_OBSERVATIONS, []):
        terminalreporter.write_sep("=", "HTTP endpoint timings (ms)")
        terminalreporter.write_line(
            f"{len(observations)} responses, overall average "
            f"{mean(item.elapsed_ms for item in observations):.2f} ms"
        )
        for row in _endpoint_stats(observations):
            terminalreporter.write_line(
                f"{row['method']} {row['endpoint']}: {row['requests']} requests, "
                f"average {row['average_ms']:.2f}, max {row['maximum_ms']:.2f}"
            )

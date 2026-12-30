"""Metadata shared by the Pytest fixtures and structured result plugin."""

import pytest

from automation.core.http import HttpObservation

CASE_HTTP_OBSERVATIONS = pytest.StashKey[list[HttpObservation]]()

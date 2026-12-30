"""Shared Requests transport for API test clients."""

import logging
from collections.abc import Callable
from dataclasses import dataclass
from urllib.parse import urlsplit

from requests import Response, Session

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class HttpObservation:
    method: str
    path: str
    status: int
    elapsed_ms: float


class HttpClient:
    def __init__(
        self, session: Session, base_url: str, timeout: float,
        observe: Callable[[HttpObservation], None] | None = None,
    ):
        self.session = session
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.observe = observe

    def request(
        self,
        method: str,
        path: str,
        *,
        params: dict | None = None,
        json_body: dict | None = None,
    ) -> Response:
        url = f"{self.base_url}/{path.lstrip('/')}"
        response = self.session.request(
            method,
            url,
            params=params,
            json=json_body,
            timeout=self.timeout,
            allow_redirects=False,
        )
        observation = HttpObservation(
            method,
            urlsplit(response.url).path,
            response.status_code,
            response.elapsed.total_seconds() * 1000,
        )
        logger.info(
            "%s %s -> %s (%.0f ms)",
            observation.method, observation.path, observation.status, observation.elapsed_ms,
        )
        if self.observe is not None:
            self.observe(observation)
        return response

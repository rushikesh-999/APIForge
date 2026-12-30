"""Response checks that can be reused across targets."""

from urllib.parse import urlsplit

from requests import Response


class HttpStatusMismatch(AssertionError):
    def __init__(self, response: Response, expected: tuple[int, ...]):
        self.method = response.request.method
        self.path = urlsplit(response.url).path
        self.expected = "HTTP " + " or ".join(str(code) for code in expected)
        self.actual = f"HTTP {response.status_code}"
        super().__init__(f"{self.method} {self.path} returned {self.actual}. Expected {self.expected}.")


def assert_status(response: Response, *expected: int) -> None:
    if response.status_code not in expected:
        raise HttpStatusMismatch(response, expected)

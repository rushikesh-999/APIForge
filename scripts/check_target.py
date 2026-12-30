"""Check the pinned local target with read-only HTTP requests."""

import json
import os
from concurrent.futures import ThreadPoolExecutor
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, ProxyHandler, build_opener


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, new_url):
        return None


SERVICES = {
    "booking": 3000,
    "room": 3001,
    "branding": 3002,
    "auth": 3004,
    "report": 3005,
    "message": 3006,
}


def target_environment():
    environment = os.environ.get("APIFORGE_TARGET_ENV", "local")
    if environment not in {"local", "compose"}:
        raise ValueError("APIFORGE_TARGET_ENV must be local or compose.")
    return environment


def service_origin(service, environment):
    if environment == "local":
        return f"http://127.0.0.1:{8080 if service == 'assets' else SERVICES[service]}"
    if environment == "compose":
        return f"http://{service}.apiforge.test:{80 if service == 'assets' else SERVICES[service]}"
    raise ValueError("Unsupported target environment.")


def _probe(check, timeout):
    url, field = check
    # Use the local connection directly, even on machines with a proxy configured.
    http = build_opener(ProxyHandler({}), NoRedirect())
    status = None
    reason = None
    try:
        with http.open(url, timeout=timeout) as response:
            status = response.status
            content_type = response.headers.get_content_type()
            body = json.loads(response.read(1024 * 1024 + 1))
        value = body.get(field) if isinstance(body, dict) else None
        if status != 200:
            reason = "Expected HTTP 200."
        elif field == "status" and value != "UP":
            reason = "Expected Actuator status UP."
        elif field == "rooms" and (
            content_type != "application/json" or not isinstance(value, list) or not value
        ):
            reason = "Expected a non-empty JSON rooms array."
    except HTTPError as error:
        status = error.code
        error.close()
        reason = "Expected HTTP 200."
    except OSError:
        reason = "Local service could not be reached."
    except ValueError:
        reason = "Response did not contain valid JSON."

    return {"url": url, "status_code": status, "healthy": reason is None, "reason": reason}


def probe_target(timeout=5, environment=None):
    environment = target_environment() if environment is None else environment
    checks = [
        (f"{service_origin(service, environment)}/{service}/actuator/health", "status")
        for service in SERVICES
    ]
    checks.extend([
        (f"{service_origin('room', environment)}/room/", "rooms"),
        (f"{service_origin('assets', environment)}/api/room", "rooms"),
    ])

    with ThreadPoolExecutor(max_workers=len(checks)) as pool:
        return list(pool.map(_probe, checks, [timeout] * len(checks)))


def main():
    checks = probe_target()
    passed = sum(check["healthy"] for check in checks)
    for check in checks:
        if check["healthy"]:
            print(f"PASS {check['url']}")
        else:
            print(f"FAIL {check['url']} ({check['reason']})")
    print(f"{passed}/{len(checks)} checks passed")
    return int(passed != len(checks))


if __name__ == "__main__":
    raise SystemExit(main())

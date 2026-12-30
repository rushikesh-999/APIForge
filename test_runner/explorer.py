"""Bounded, read-only HTTP explorer for the isolated Restful Booker target."""

import json
import os
from collections import deque
from dataclasses import asdict, dataclass
from datetime import date
from threading import BoundedSemaphore, Lock
from time import monotonic
from typing import Literal

import requests
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from test_runner.engine import CREDENTIAL_VARIABLES

router = APIRouter(prefix="/api/explorer", tags=["Explorer"])
_MAX_BODY = 128 * 1024
_TIMEOUT = 5
_SLOTS = BoundedSemaphore(2)
_LOCK = Lock()
_RECENT: deque[float] = deque()
_TOKEN_TEMPLATE = "{{sandbox_session}}"
_PUBLIC_HEADERS = {"content-type", "date", "cache-control", "vary", "content-length"}
_PRIVATE_FIELDS = {"password", "token", "authorization", "cookie", "setcookie", "email", "phone",
                   "firstname", "lastname", "contact", "address"}


@dataclass(frozen=True)
class Endpoint:
    id: str
    name: str
    port: int
    path: str
    method: str = "GET"
    authentication: str = "none"
    params: tuple[str, ...] = ()
    example: str = ""


ENDPOINTS = {endpoint.id: endpoint for endpoint in (
    Endpoint("rooms", "List rooms", 3001, "/room/", params=("checkin", "checkout"), example='{"rooms": [...]}'),
    Endpoint("room", "Room details", 3001, "/room/{roomid}", params=("roomid",), example='{"roomid": 1, "roomName": "101"}'),
    Endpoint("availability", "Unavailable rooms", 3000, "/booking/unavailable", params=("checkin", "checkout"), example='[{"roomid": 1}]'),
    Endpoint("summary", "Booking summary", 3000, "/booking/summary", params=("roomid",), example='{"bookings": [...]}'),
    Endpoint("bookings", "Protected bookings", 3000, "/booking/", authentication="sandbox", params=("roomid",), example='{"bookings": [...]}'),
    Endpoint("branding", "Property branding", 3002, "/branding/", example='{"name": "..."}'),
    Endpoint("messages", "Message count", 3006, "/message/count", example='{"count": 1}'),
    Endpoint("report", "Room calendar", 3005, "/report/room/{roomid}", params=("roomid",), example='{"report": [...]}'),
    Endpoint("validate", "Validate sandbox session", 3004, "/auth/validate", method="POST", authentication="sandbox", example="HTTP 200 with an empty body"),
)}


class ExploreRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    endpoint: str = Field(max_length=30)
    method: Literal["GET", "POST"]
    authentication: Literal["none", "sandbox"] = "none"
    params: dict[str, str] = Field(default_factory=dict, max_length=3)
    accept: Literal["application/json", "*/*"] = "application/json"
    body: dict[str, str] | None = Field(default=None, max_length=1)


@router.get("/endpoints")
def endpoints():
    return [asdict(endpoint) for endpoint in ENDPOINTS.values()]


def _parameters(selection, endpoint):
    params = dict(selection.params)
    if params.keys() - set(endpoint.params) or any(len(value) > 32 for value in params.values()):
        raise HTTPException(422, "Use only the listed parameters.")
    if "roomid" in params and (not params["roomid"].isascii() or not params["roomid"].isdigit()
                               or not 0 < int(params["roomid"]) <= 2_147_483_647):
        raise HTTPException(422, "Room ID must be a positive integer.")
    for key in ("checkin", "checkout"):
        if key in params:
            try:
                if date.fromisoformat(params[key]).isoformat() != params[key]:
                    raise ValueError
            except ValueError:
                raise HTTPException(422, "Dates must use YYYY-MM-DD.") from None
    if "{roomid}" in endpoint.path:
        if "roomid" not in params:
            raise HTTPException(422, "Room ID is required for this path.")
        return endpoint.path.format(roomid=int(params.pop("roomid"))), params
    return endpoint.path, params


def _admit():
    now = monotonic()
    with _LOCK:
        while _RECENT and _RECENT[0] <= now - 10:
            _RECENT.popleft()
        if len(_RECENT) >= 12:
            raise HTTPException(429, "Explorer limit reached. Try again in a few seconds.")
        if not _SLOTS.acquire(blocking=False):
            raise HTTPException(429, "The explorer is handling other requests. Try again shortly.")
        _RECENT.append(now)


def _scrub(body, private_values):
    if isinstance(body, dict):
        return {key: "[redacted]" if key.lower().replace("-", "").replace("_", "") in _PRIVATE_FIELDS
                else _scrub(value, private_values) for key, value in body.items()}
    if isinstance(body, list):
        return [_scrub(value, private_values) for value in body]
    if isinstance(body, str):
        for value in private_values:
            if value:
                body = body.replace(value, "[redacted]")
    return body


@router.post("/requests")
def send_request(selection: ExploreRequest):
    endpoint = ENDPOINTS.get(selection.endpoint)
    if endpoint is None or endpoint.method != selection.method:
        raise HTTPException(404, "Choose an approved endpoint and method.")
    if selection.authentication != endpoint.authentication:
        raise HTTPException(422, "Use the authentication mode listed for this endpoint.")
    if endpoint.id == "validate":
        if selection.body != {"token": _TOKEN_TEMPLATE}:
            raise HTTPException(422, "Use the sandbox session placeholder in the JSON body.")
    elif selection.body is not None:
        raise HTTPException(422, "This endpoint does not accept a body in the explorer.")
    path, params = _parameters(selection, endpoint)

    _admit()
    try:
        with requests.Session() as session:
            session.trust_env = False
            token = None
            private_values = []
            try:
                if endpoint.authentication == "sandbox":
                    username, password = (os.environ.get(key) for key in CREDENTIAL_VARIABLES)
                    if not username or not password:
                        raise HTTPException(503, "Set the local sandbox credentials on the backend first.")
                    private_values = [password]
                    login = session.post("http://127.0.0.1:3004/auth/login",
                                         json={"username": username, "password": password},
                                         timeout=_TIMEOUT, allow_redirects=False)
                    token = login.cookies.get("token")
                    if login.status_code != 200 or not token:
                        raise HTTPException(502, "The target did not issue a sandbox session.")
                    private_values.append(token)
                with session.request(
                    endpoint.method, f"http://127.0.0.1:{endpoint.port}{path}", params=params,
                    headers={"Accept": selection.accept}, json={"token": token} if selection.body else None,
                    timeout=_TIMEOUT, allow_redirects=False, stream=True,
                ) as response:
                    content = bytearray()
                    for chunk in response.iter_content(8192):
                        content.extend(chunk)
                        if len(content) > _MAX_BODY:
                            raise HTTPException(502, "The response exceeded the explorer size limit.")
                    body = None
                    note = None
                    if content:
                        try:
                            body = _scrub(json.loads(content), private_values)
                            json.dumps(body, allow_nan=False)
                        except (ValueError, RecursionError):
                            body = None
                            note = "The target returned a body that is not displayable JSON."
                    return {"status": response.status_code, "elapsed_ms": round(response.elapsed.total_seconds() * 1000, 2),
                            "size_bytes": len(content), "headers": {key.lower(): _scrub(value, private_values)
                            for key, value in response.headers.items() if key.lower() in _PUBLIC_HEADERS},
                            "body": body, "note": note}
            finally:
                if token:
                    logout = session.post("http://127.0.0.1:3004/auth/logout", json={"token": token},
                                          timeout=_TIMEOUT, allow_redirects=False)
                    if logout.status_code not in (200, 404):
                        raise HTTPException(502, "The sandbox session could not be closed.")
    except requests.RequestException:
        raise HTTPException(502, "The local target could not complete the explorer request.") from None
    finally:
        _SLOTS.release()

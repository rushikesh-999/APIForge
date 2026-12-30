"""Per-test sessions and disposable Restful Booker data."""

import os
from contextlib import ExitStack
from datetime import date, timedelta
from pathlib import Path
from uuid import uuid4

import pytest
from requests import Session

from automation.core.assertions import assert_status
from automation.core.schemas import assert_json_schema
from automation.targets.restful_booker.config import BookerApi


@pytest.fixture
def make_booker(observe_http):
    with ExitStack() as sessions:
        def open_session():
            session = sessions.enter_context(Session())
            # The sandbox should be reached directly, even on machines with a proxy.
            session.trust_env = False
            return BookerApi.configured(session, observe_http)

        yield open_session


@pytest.fixture
def booker(make_booker):
    return make_booker()


@pytest.fixture
def check_schema():
    directory = Path(__file__).parent / "schemas"

    def check(response, name):
        return assert_json_schema(response, directory / f"{name}.json")

    return check


@pytest.fixture
def credentials():
    username = os.getenv("APIFORGE_RBP_USERNAME")
    password = os.getenv("APIFORGE_RBP_PASSWORD")
    if not username or not password:
        pytest.fail("Set APIFORGE_RBP_USERNAME and APIFORGE_RBP_PASSWORD for the local sandbox.")
    return {"username": username, "password": password}


@pytest.fixture
def session_token(booker, credentials):
    response = booker.auth.login(credentials)
    assert_status(response, 200)
    token = response.cookies.get("token")
    assert bool(token), "Successful login must issue a session cookie"
    try:
        booker.share_sandbox_session(token)
        yield token
    finally:
        # Auth tests can explicitly revoke this session before teardown.
        assert_status(booker.auth.logout(token), 200, 404)


@pytest.fixture
def seeded_room_id(booker):
    response = booker.rooms.list()
    assert_status(response, 200)
    rooms = response.json()["rooms"]
    seeded_rooms = [room for room in rooms if not room["roomName"].startswith("APIForge-")]
    assert seeded_rooms, "The local target must have at least one seeded room"
    return seeded_rooms[0]["roomid"]


@pytest.fixture
def room_payload():
    return {
        "roomName": f"APIForge-{uuid4().hex[:12]}",
        "type": "Double",
        "accessible": False,
        "image": "/images/room1.jpg",
        "description": "Temporary APIForge automation room.",
        "features": ["WiFi"],
        "roomPrice": 125,
    }


@pytest.fixture
def created_room(booker, session_token, room_payload):
    response = booker.rooms.create(room_payload)
    assert_status(response, 201)
    room = response.json()
    room_id = room["roomid"]
    try:
        assert room["roomName"] == room_payload["roomName"]
        yield room
    finally:
        assert_status(booker.rooms.delete(room_id), 202, 404)


@pytest.fixture
def reservation_dates():
    checkin = date.today() + timedelta(days=30)
    return {
        "checkin": checkin.isoformat(),
        "checkout": (checkin + timedelta(days=2)).isoformat(),
    }


@pytest.fixture
def booking_payload(created_room, reservation_dates):
    return {
        "roomid": created_room["roomid"],
        "firstname": "Forge",
        "lastname": "Example",
        "depositpaid": False,
        "bookingdates": reservation_dates,
    }


@pytest.fixture
def submit_booking(booker, make_booker, created_room):
    guest = make_booker()

    def remove_booking(booking_id):
        assert_status(booker.bookings.delete(booking_id), 202, 404)

    with ExitStack() as cleanup:
        def submit(payload):
            response = guest.bookings.create(payload)
            if response.status_code == 201:
                cleanup.callback(remove_booking, response.json()["bookingid"])
            return response

        yield submit


@pytest.fixture
def created_booking(submit_booking, booking_payload):
    response = submit_booking(booking_payload)
    assert_status(response, 201)
    booking = response.json()
    assert booking["booking"]["roomid"] == booking_payload["roomid"]
    return booking["bookingid"]


@pytest.fixture
def message_payload():
    return {
        "name": "APIForge Example",
        "email": "qa@example.invalid",
        "phone": "01234567890",
        "subject": "APIForge enquiry",
        "description": f"Synthetic local test message {uuid4().hex}",
    }


@pytest.fixture
def submit_message(booker, make_booker, session_token):
    guest = make_booker()

    def remove_message(message_id):
        assert_status(booker.messages.delete(message_id), 202, 404)

    with ExitStack() as cleanup:
        def submit(payload):
            response = guest.messages.send(payload)
            if response.status_code == 201:
                cleanup.callback(remove_message, response.json()["messageid"])
            return response

        yield submit

import pytest

from automation.core.assertions import assert_status

pytestmark = [pytest.mark.regression, pytest.mark.functional]


@pytest.mark.smoke
def test_list_rooms_returns_json_with_room_ids(booker):
    response = booker.rooms.list()

    assert_status(response, 200)
    assert response.headers["Content-Type"].split(";")[0] == "application/json"
    rooms = response.json()["rooms"]
    assert isinstance(rooms, list) and rooms
    assert all(type(room["roomid"]) is int and room["roomid"] > 0 for room in rooms)


@pytest.mark.smoke
def test_get_seeded_room_returns_requested_id(booker, seeded_room_id):
    response = booker.rooms.get(seeded_room_id)

    assert_status(response, 200)
    assert response.json()["roomid"] == seeded_room_id


@pytest.mark.negative
def test_absent_room_returns_not_found(booker):
    # RBP-ROOM-001: the pinned release currently responds with 500.
    assert_status(booker.rooms.get(2_147_483_647), 404)


@pytest.mark.authentication
@pytest.mark.negative
def test_room_update_requires_a_session(make_booker, created_room, room_payload):
    # The room is ours, but this second HTTP session carries no login cookie.
    guest = make_booker()
    assert_status(guest.rooms.update(created_room["roomid"], room_payload), 403)


@pytest.mark.negative
def test_room_update_rejects_missing_name(booker, created_room, room_payload):
    del room_payload["roomName"]
    response = booker.rooms.update(created_room["roomid"], room_payload)

    assert_status(response, 400)
    assert response.json()["fieldErrors"]


def test_create_update_and_remove_a_temporary_room(booker, created_room, room_payload):
    room_id = created_room["roomid"]
    current = booker.rooms.get(room_id)
    assert_status(current, 200)
    assert current.json()["roomName"] == room_payload["roomName"]

    new_price = room_payload["roomPrice"] + 10
    updated = booker.rooms.update(room_id, {**room_payload, "roomPrice": new_price})
    assert_status(updated, 202)

    current = booker.rooms.get(room_id)
    assert_status(current, 200)
    assert current.json()["roomPrice"] == new_price

    assert_status(booker.rooms.delete(room_id), 202)
    remaining = booker.rooms.list()
    assert_status(remaining, 200)
    assert room_id not in {room["roomid"] for room in remaining.json()["rooms"]}

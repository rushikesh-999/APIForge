import allure
import pytest

from automation.core.assertions import assert_status

pytestmark = [pytest.mark.regression, pytest.mark.integration]


def test_reservation_changes_room_availability_and_calendar(booker, booking_payload, submit_booking):
    room_id = booking_payload["roomid"]
    dates = booking_payload["bookingdates"]

    with allure.step("Check the new room is available and its calendar is empty"):
        available = booker.rooms.list(dates)
        calendar = booker.reports.room(room_id)
        assert_status(available, 200)
        assert_status(calendar, 200)
        assert room_id in {room["roomid"] for room in available.json()["rooms"]}
        assert calendar.json()["report"] == []

    with allure.step("Book the room as a guest and retrieve the booking as an administrator"):
        created = submit_booking(booking_payload)
        assert_status(created, 201)
        booking_id = created.json()["bookingid"]
        saved = booker.bookings.get(booking_id)
        assert_status(saved, 200)
        assert saved.json()["roomid"] == room_id
        assert saved.json()["bookingdates"] == dates

    with allure.step("Check that room availability and the calendar reflect the reservation"):
        available = booker.rooms.list(dates)
        calendar = booker.reports.room(room_id)
        assert_status(available, 200)
        assert_status(calendar, 200)
        assert room_id not in {room["roomid"] for room in available.json()["rooms"]}
        assert calendar.json()["report"] == [
            {"start": dates["checkin"], "end": dates["checkout"], "title": "Unavailable"}
        ]

    with allure.step("Cancel the reservation and confirm the room becomes available again"):
        assert_status(booker.bookings.delete(booking_id), 202)
        available = booker.rooms.list(dates)
        calendar = booker.reports.room(room_id)
        assert_status(available, 200)
        assert_status(calendar, 200)
        assert room_id in {room["roomid"] for room in available.json()["rooms"]}
        assert calendar.json()["report"] == []


@pytest.mark.negative
def test_conflicting_guest_reservation_preserves_the_original(
    booker, created_booking, booking_payload, submit_booking,
):
    conflicting = submit_booking({**booking_payload, "firstname": "Second"})
    assert_status(conflicting, 409)

    bookings = booker.bookings.list(booking_payload["roomid"])
    assert_status(bookings, 200)
    assert [booking["bookingid"] for booking in bookings.json()["bookings"]] == [created_booking]


def test_guest_enquiry_can_be_read_and_removed(booker, submit_message, message_payload):
    with allure.step("Send a guest enquiry and retrieve the saved record"):
        created = submit_message(message_payload)
        assert_status(created, 201)
        message_id = created.json()["messageid"]
        saved = booker.messages.get(message_id)
        assert_status(saved, 200)
        assert saved.json()["description"] == message_payload["description"]

    with allure.step("Mark the test enquiry as read and check the list state"):
        assert_status(booker.messages.mark_read(message_id), 202)
        listing = booker.messages.list()
        assert_status(listing, 200)
        entry = next(item for item in listing.json()["messages"] if item["id"] == message_id)
        assert entry["read"] is True

    with allure.step("Remove the test enquiry and confirm it is absent from the list"):
        assert_status(booker.messages.delete(message_id), 202)
        listing = booker.messages.list()
        assert_status(listing, 200)
        assert message_id not in {item["id"] for item in listing.json()["messages"]}

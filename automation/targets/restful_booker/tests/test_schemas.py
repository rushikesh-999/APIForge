import pytest

from automation.core.assertions import assert_status

pytestmark = [pytest.mark.regression, pytest.mark.schema]


def test_rooms_schema_checks_each_seeded_room(booker, check_schema):
    response = booker.rooms.list()
    assert_status(response, 200)
    assert check_schema(response, "rooms")["rooms"]


def test_booking_summary_schema_checks_nested_dates(booker, check_schema, created_booking, booking_payload):
    response = booker.bookings.summary(booking_payload["roomid"])
    assert_status(response, 200)
    summary = check_schema(response, "booking_summary")
    assert [entry["bookingDates"] for entry in summary["bookings"]] == [booking_payload["bookingdates"]]


def test_availability_schema_checks_unavailable_room_ids(booker, check_schema, created_booking, booking_payload):
    response = booker.bookings.unavailable(booking_payload["bookingdates"])
    assert_status(response, 200)
    rooms = check_schema(response, "unavailable_rooms")
    assert booking_payload["roomid"] in {room["roomid"] for room in rooms}


def test_room_report_schema_checks_calendar_entry_dates(booker, check_schema, created_booking, booking_payload):
    response = booker.reports.room(booking_payload["roomid"])
    assert_status(response, 200)
    assert check_schema(response, "room_report")["report"]


def test_message_count_schema_checks_a_nonnegative_integer(booker, check_schema):
    response = booker.messages.count()
    assert_status(response, 200)
    check_schema(response, "message_count")

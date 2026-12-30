from datetime import date, timedelta

import pytest

from automation.core.assertions import assert_status

pytestmark = [pytest.mark.regression, pytest.mark.functional]


@pytest.mark.smoke
@pytest.mark.authentication
def test_booking_list_accepts_the_session_cookie(booker, session_token, seeded_room_id):
    response = booker.bookings.list(seeded_room_id)

    assert_status(response, 200)
    bookings = response.json()["bookings"]
    assert isinstance(bookings, list)
    assert all(booking["roomid"] == seeded_room_id for booking in bookings)


@pytest.mark.authentication
@pytest.mark.negative
def test_booking_list_requires_a_session(booker):
    assert_status(booker.bookings.list(), 403)


@pytest.mark.smoke
def test_public_booking_summary_returns_a_list(booker, seeded_room_id):
    response = booker.bookings.summary(seeded_room_id)

    assert_status(response, 200)
    assert isinstance(response.json()["bookings"], list)


@pytest.mark.negative
def test_unavailability_requires_both_dates(booker):
    checkin = date.today() + timedelta(days=30)
    assert_status(booker.bookings.unavailable({"checkin": checkin.isoformat()}), 400)


@pytest.mark.negative
def test_booking_rejects_blank_first_name(booker, created_booking, booking_payload):
    response = booker.bookings.update(created_booking, {**booking_payload, "firstname": ""})

    assert_status(response, 400)
    assert "Firstname should not be blank" in response.json()["fieldErrors"]


@pytest.mark.negative
def test_booking_rejects_checkout_before_checkin(booker, created_booking, booking_payload):
    dates = booking_payload["bookingdates"]
    reverse_dates = {"checkin": dates["checkout"], "checkout": dates["checkin"]}
    response = booker.bookings.update(created_booking, {**booking_payload, "bookingdates": reverse_dates})

    assert_status(response, 409)


@pytest.mark.negative
def test_absent_booking_returns_not_found(booker, session_token):
    assert_status(booker.bookings.get(2_147_483_647), 404)


def test_create_update_and_cancel_a_temporary_booking(booker, created_booking, booking_payload):
    original = booker.bookings.get(created_booking)
    assert_status(original, 200)
    assert original.json()["bookingid"] == created_booking
    assert original.json()["bookingdates"] == booking_payload["bookingdates"]

    dates = booking_payload["bookingdates"]
    # Shift both dates so the update does not overlap the original reservation.
    new_dates = {
        field: (date.fromisoformat(value) + timedelta(days=7)).isoformat()
        for field, value in dates.items()
    }
    updated_payload = {**booking_payload, "depositpaid": True, "bookingdates": new_dates}
    assert_status(booker.bookings.update(created_booking, updated_payload), 200)

    updated = booker.bookings.get(created_booking)
    assert_status(updated, 200)
    assert updated.json()["bookingdates"] == new_dates
    assert updated.json()["depositpaid"] is True

    assert_status(booker.bookings.delete(created_booking), 202)
    remaining = booker.bookings.list(booking_payload["roomid"])
    assert_status(remaining, 200)
    assert created_booking not in {booking["bookingid"] for booking in remaining.json()["bookings"]}

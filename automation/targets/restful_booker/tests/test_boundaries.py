import pytest

from automation.core.assertions import assert_status

pytestmark = [pytest.mark.regression, pytest.mark.functional, pytest.mark.boundary]


@pytest.mark.parametrize(
    ("price", "expected_status"),
    [
        pytest.param(0, 400, id="below-minimum", marks=pytest.mark.negative),
        pytest.param(1, 202, id="minimum"),
        pytest.param(999, 202, id="maximum"),
        pytest.param(1000, 400, id="above-maximum", marks=pytest.mark.negative),
    ],
)
def test_room_price_limits(booker, created_room, room_payload, check_schema, price, expected_status):
    room_id = created_room["roomid"]
    response = booker.rooms.update(room_id, {**room_payload, "roomPrice": price})
    assert_status(response, expected_status)
    if expected_status == 400:
        check_schema(response, "validation_error")

    stored = booker.rooms.get(room_id)
    assert_status(stored, 200)
    expected_price = price if expected_status == 202 else room_payload["roomPrice"]
    assert stored.json()["roomPrice"] == expected_price


@pytest.mark.parametrize(
    ("length", "expected_status"),
    [
        pytest.param(2, 400, id="below-minimum", marks=pytest.mark.negative),
        pytest.param(3, 201, id="minimum"),
        pytest.param(18, 201, id="maximum"),
        pytest.param(19, 400, id="above-maximum", marks=pytest.mark.negative),
    ],
)
def test_booking_first_name_length(submit_booking, booking_payload, check_schema, length, expected_status):
    first_name = "B" * length
    response = submit_booking({**booking_payload, "firstname": first_name})
    assert_status(response, expected_status)

    if expected_status == 400:
        check_schema(response, "validation_error")
    else:
        assert response.json()["booking"]["firstname"] == first_name


@pytest.mark.parametrize(
    ("length", "expected_status"),
    [
        pytest.param(4, 400, id="below-minimum", marks=pytest.mark.negative),
        pytest.param(5, 201, id="minimum"),
        pytest.param(100, 201, id="maximum"),
        pytest.param(101, 400, id="above-maximum", marks=pytest.mark.negative),
    ],
)
def test_message_subject_length(submit_message, message_payload, check_schema, length, expected_status):
    subject = "S" * length
    response = submit_message({**message_payload, "subject": subject})
    assert_status(response, expected_status)

    if expected_status == 400:
        error = check_schema(response, "validation_error")
        assert "Subject must be between 5 and 100 characters." in error["fieldErrors"]
    else:
        assert response.json()["subject"] == subject

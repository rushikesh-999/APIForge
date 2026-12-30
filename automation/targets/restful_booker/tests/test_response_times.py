import pytest

from automation.core.assertions import assert_status
from automation.core.config import positive_number

pytestmark = [pytest.mark.regression, pytest.mark.timing]


@pytest.mark.parametrize(
    "send_request",
    [
        pytest.param(lambda api, _: api.rooms.list(), id="room-list"),
        pytest.param(lambda api, room_id: api.bookings.summary(room_id), id="booking-summary"),
        pytest.param(lambda api, room_id: api.reports.room(room_id), id="room-report"),
        pytest.param(lambda api, _: api.messages.count(), id="message-count"),
    ],
)
def test_local_endpoint_stays_within_budget(booker, seeded_room_id, send_request):
    limit_ms = positive_number("APIFORGE_MAX_RESPONSE_MS", 2000)
    response = send_request(booker, seeded_room_id)
    assert_status(response, 200)

    elapsed_ms = response.elapsed.total_seconds() * 1000
    assert elapsed_ms <= limit_ms, f"Response took {elapsed_ms:.1f} ms, above the {limit_ms:g} ms budget"

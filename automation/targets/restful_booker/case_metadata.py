"""Expected behavior displayed for the approved Restful Booker test catalog."""

EXPECTED = {
    "valid_login_issues_a_working_session": "Valid credentials issue a session cookie that validates with HTTP 200.",
    "invalid_login_does_not_issue_a_session": "Invalid credentials return HTTP 403 and no session cookie.",
    "login_requires_a_password": "Omitting the password returns HTTP 403.",
    "logout_revokes_the_session": "Logout returns HTTP 200 and the revoked session validates with HTTP 403.",
    "booking_list_accepts_the_session_cookie": "The protected list returns HTTP 200 and only bookings for the requested room.",
    "booking_list_requires_a_session": "The protected booking list returns HTTP 403 without a session.",
    "public_booking_summary_returns_a_list": "The public summary returns HTTP 200 and a bookings array.",
    "unavailability_requires_both_dates": "Omitting checkout returns HTTP 400.",
    "booking_rejects_blank_first_name": "Updating a booking with a blank first name returns HTTP 400 and a field error.",
    "booking_rejects_checkout_before_checkin": "Updating a booking with a reversed date range returns HTTP 409.",
    "absent_booking_returns_not_found": "A missing booking returns HTTP 404 with a valid session.",
    "create_update_and_cancel_a_temporary_booking": "A new booking can be read, updated, cancelled, and removed from the room's booking list.",
    "room_price_limits": "Prices 1 and 999 are saved. Prices 0 and 1000 return HTTP 400 and leave the stored price unchanged.",
    "booking_first_name_length": "Lengths 3 and 18 create a booking. Lengths 2 and 19 return HTTP 400.",
    "message_subject_length": "Lengths 5 and 100 create an enquiry. Lengths 4 and 101 return HTTP 400 with a subject error.",
    "reservation_changes_room_availability_and_calendar": "The reservation removes the room from availability and creates a calendar entry. Cancellation reverses both changes.",
    "conflicting_guest_reservation_preserves_the_original": "An overlapping booking returns HTTP 409 and the original reservation remains.",
    "guest_enquiry_can_be_read_and_removed": "A guest enquiry can be read, marked read, and removed from the message list.",
    "local_endpoint_stays_within_budget": "The endpoint returns HTTP 200 within the configured response-time budget.",
    "list_rooms_returns_json_with_room_ids": "Room list returns HTTP 200 and JSON with positive numeric room IDs.",
    "get_seeded_room_returns_requested_id": "Room details return HTTP 200 and the requested room ID.",
    "absent_room_returns_not_found": "Looking up an absent room returns HTTP 404.",
    "room_update_requires_a_session": "Updating a room without a session returns HTTP 403.",
    "room_update_rejects_missing_name": "Updating a room without a name returns HTTP 400 and field errors.",
    "create_update_and_remove_a_temporary_room": "A new room can be read, updated and removed from inventory.",
    "rooms_schema_checks_each_seeded_room": "The populated room list conforms to the JSON Schema.",
    "booking_summary_schema_checks_nested_dates": "The booking summary conforms to the schema and contains the reserved dates.",
    "availability_schema_checks_unavailable_room_ids": "Unavailable room IDs conform to the schema and include the reserved room.",
    "room_report_schema_checks_calendar_entry_dates": "The room calendar contains a valid date range for the booking.",
    "message_count_schema_checks_a_nonnegative_integer": "The message count response contains a nonnegative integer.",
}


def describe_case(case):
    function = case["id"].split("::")[-1].split("[", 1)[0].removeprefix("test_")
    important = {"smoke", "integration", "authentication"}
    return {**case, "expected_behavior": EXPECTED.get(function),
            "priority": "High" if important.intersection(case["categories"]) else "Medium"}

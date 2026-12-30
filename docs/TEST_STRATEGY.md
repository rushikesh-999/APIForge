# APIForge test strategy and Phase 2 plan

## Goal and scope

Use HTTP requests against the dedicated local Restful Booker Platform 2.2 sandbox to check that key APIs can be reached, expected public reads work, invalid input is rejected and a legitimate session permits a protected read. Compare responses with the upstream controllers, data models and documentation. These observations will inform the later Pytest assertions.

| Testing area | Phase 2 approach | Follow-up coverage |
| --- | --- | --- |
| Smoke | Check six service health routes and room access through both HTTP interfaces | Select a short repeatable Pytest smoke suite |
| Functional | Read room details, availability, booking summaries, a room report, branding and the message count | Add CRUD and integration workflows with isolated fixtures |
| Negative and boundary | Check an absent numeric room ID, a missing date query parameter, invalid credentials, rejected message bodies and the subject just below its minimum length | Test more documented limits, data types and date conflicts |
| Authentication | Compare a protected booking read before and after login, then validate and revoke only the generated session | Extend supported auth scenarios with dedicated fixtures |
| Persistence | Inspect only the API responses needed for these cases | Add API-level persistence checks and evaluate read-only H2 access in Phase 4 |

## Execution plan

1. Confirm the seven containers are running and the target is bound to loopback. Run `python scripts/check_target.py` as a precondition.
2. Import the [collection](../postman/APIForge.postman_collection.json) and [local environment](../postman/APIForge-Local.postman_environment.json) into Postman. The collection contains requests. The environment supplies their local address and private input values.
3. Select the local environment. Fill the local-only credential values privately using the pinned upstream setup instructions. Start with an empty cookie jar for `127.0.0.1` in a dedicated Postman context. The protected booking request without a session must run before valid login.
4. Run requests in collection order or send them one by one following the [manual cases](TEST_CASES.md). `P2-ROOM-01` captures a seeded room ID. Login captures the issued session temporarily, and Postman's cookie jar sends it to the protected read. Logout removes the test session from the target.
5. Compare the status code and relevant response fields with the expected outcome. Record selected facts such as a list count or the presence of a header. Session values, credentials and raw response dumps are excluded from the evidence.

Use synthetic input and the local target only. The rejected message requests are deliberately malformed or fail documented field validation. Phase 2 creates and revokes a test session. Successful record creation, updates and deletions belong to later workflow coverage. The collection should have a completed outcome per case, with actual results recorded even when a check fails.

## Traceability

| Source-backed behavior | Manual cases (prefix `P2-`) | Source |
| --- | --- | --- |
| Spring services expose health and the site proxies room reads | H-*, ROOM-01, ROOM-04 | Service configuration and Assets room route |
| Public room details return a room or 404 for an absent ID | ROOM-02, ROOM-03 | Room controller and service |
| Booking availability takes two required dates, and summaries power the room report | AVAIL-01/02, BOOK-01, REP-01 | Booking and Report controllers/services |
| A valid login issues a cookie and logout revokes the session | AUTH-01–05, BOOK-02/03 | Auth controller/service and Booking service |
| Branding returns the property's name and Message reports a count | BRAND-01, MSG-01 | Branding and Message controllers/models |
| Message input requires fields and enforces subject length | MSG-02–04 | Message model and validation handler |

See the [API inventory](API_INVENTORY.md) for operation details and the [execution record](MANUAL_EXECUTION.md) for final outcomes. [Pinned upstream source](https://github.com/mwinteringham/restful-booker-platform/tree/60865403c827cb880187c71d7ad03c951e8d4f2c)

## Smoke and regression checklists

- **Smoke** — service health, direct and proxied room reads, booking summary, and valid session access with logout.
- **Phase 2 regression baseline** — all cases in the collection, including required fields, subject length, malformed JSON, absent room and session rejection.
- **Failure triage** — check local container state for connection errors. Verify inputs and the expected behavior for assertion failures. Record reproducible mismatches for investigation before filing a confirmed defect.
- **Later exit gate** — expand coverage only after reviewing this baseline and obtaining approval for Phase 3.

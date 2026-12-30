# Phase 2 execution record

| Field | Value |
| --- | --- |
| Execution | Local Windows run, December 30, 2026, around 00:32 IST |
| Target | Restful Booker Platform 2.2, commit `60865403c827cb880187c71d7ad03c951e8d4f2c` |
| Runner | Postman collection v2.1 executed locally through Newman 6.2.2 |
| Preflight | Seven containers up and 8/8 Phase 1 health and room checks passed |
| Result | **26 requests, 26 checks, 25 passed, 1 failed, 0 skipped** |
| Evidence | Per-request actual status and selected response facts in [manual test cases](TEST_CASES.md) |
| Cleanup | Generated session logged out with HTTP 200. Subsequent validation returned HTTP 403. |

The desktop app was unavailable in the checked Windows locations. Newman ran the same collection that can be imported into Postman Desktop. The runner loaded the upstream sandbox login into memory for execution. The tracked environment leaves both credential values blank. The run captured status codes, counts and selected response facts without retaining raw request bodies, cookie values or credentials. The failure produced a nonzero Newman exit status. [Postman's Newman documentation](https://learning.postman.com/docs/reference/newman-cli/command-line-integration-with-newman/)

## Confirmed functional mismatch

**RBP-ROOM-001 — Absent room returns 500 instead of 404.** The pinned Room service returns 404 when no room is found. The collection's `P2-ROOM-03` check expected 404 and received 500. An independent read-only host retest confirmed 500 for absent IDs `999999` and `2147483647`. The same service returned 200 for existing room `1`. The Room container logged an H2 `No data is available` exception during the absent-room requests. The collection preserves the expected 404. [Pinned Room service](https://github.com/mwinteringham/restful-booker-platform/blob/60865403c827cb880187c71d7ad03c951e8d4f2c/room/src/main/java/com/automationintesting/service/RoomService.java)

| Defect field | Value |
| --- | --- |
| Scope | Room detail lookup on the isolated 2.2 image |
| Status | Reproduced locally |
| Severity / priority | Medium / Medium |
| Reproduction | Use `P2-ROOM-03` from the local collection after confirming Room health is `UP` |
| Expected | HTTP 404 for a numeric ID with no matching room |
| Actual | HTTP 500, with an H2 no-data error in the service log |

## Repeat the checks in Postman Desktop

1. Import both [the collection](../postman/APIForge.postman_collection.json) and [the environment](../postman/APIForge-Local.postman_environment.json). Select **APIForge — Local sandbox**.
2. Enter local sandbox login values privately in the environment. Use the credentials documented in the pinned upstream checkout. Start with a clean `127.0.0.1` cookie jar in the test context.
3. Select **Run collection** in collection order. To work manually, use **Send** on each case in order and inspect the status, response and **Test Results** tab.
4. Finish the logout and revoked-session requests. Clear temporary local cookie state when done. Keep credentials blank in any environment export shared with others.

For later reports, record the case ID, environment/version, steps and data, expected and actual behavior, reproducibility, sanitized evidence, severity, priority and status. Record network failures or runner errors separately from application defects.

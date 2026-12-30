# Phase 2 manual API test cases

## Shared preconditions and steps

Start the [local target](../target_app/README.md), import the [Postman collection](../postman/APIForge.postman_collection.json) and [local environment](../postman/APIForge-Local.postman_environment.json), and select the environment. Start without a session cookie on `127.0.0.1` in the testing context. Set the authorized sandbox credentials as private local values before running the login folder. For each row, open the request named by its ID, check the described input, select **Send**, then compare the HTTP status and relevant response field with the expected outcome. Use the preceding case where a dependency is listed. The [execution record](MANUAL_EXECUTION.md) describes the observed run.

All cases have an importable Postman request and a response check. The [Phase 3 guide](AUTOMATION.md) records which portions now have Pytest coverage. Priorities indicate impact on the testing goals. A pass means the response matched the expected behavior, including the expected rejection in negative cases.

| Case ID | Module and title | Priority | Request, data and dependencies | Expected result | Actual result | Execution status |
| --- | --- | --- | --- | --- | --- | --- |
| P2-H-BOOKING | Booking health | High | `GET :3000/booking/actuator/health` | 200 and status `UP` | 200, `UP` | Pass |
| P2-H-ROOM | Room health | High | `GET :3001/room/actuator/health` | 200 and status `UP` | 200, `UP` | Pass |
| P2-H-BRANDING | Branding health | Medium | `GET :3002/branding/actuator/health` | 200 and status `UP` | 200, `UP` | Pass |
| P2-H-AUTH | Auth health | High | `GET :3004/auth/actuator/health` | 200 and status `UP` | 200, `UP` | Pass |
| P2-H-REPORT | Report health | Medium | `GET :3005/report/actuator/health` | 200 and status `UP` | 200, `UP` | Pass |
| P2-H-MESSAGE | Message health | Medium | `GET :3006/message/actuator/health` | 200 and status `UP` | 200, `UP` | Pass |
| P2-ROOM-01 | List seeded rooms | High | `GET :3001/room/`. Run first in Public reads. Capture the first returned room ID. | 200 and a non-empty JSON `rooms` list containing numeric IDs | 200, JSON, 3 rooms. Selected ID 1. | Pass |
| P2-ROOM-02 | Read the selected room | High | `GET :3001/room/{{seedRoomId}}` after ROOM-01 | 200 with the selected ID | 200, `roomid` 1 | Pass |
| P2-ROOM-03 | Look up an absent room | Medium | `GET :3001/room/2147483647` on the seeded sandbox | 404 | 500, JSON error response | Fail |
| P2-ROOM-04 | Read rooms through the site proxy | High | `GET :8080/api/room` after ROOM-01 | 200 and JSON rooms include the selected ID | 200, 3 rooms including ID 1 | Pass |
| P2-AVAIL-01 | Check availability data | High | `GET :3000/booking/unavailable?checkin=2030-06-10&checkout=2030-06-12` | 200 with a JSON array | 200, empty array for those dates | Pass |
| P2-AVAIL-02 | Omit checkout date | Medium | Same route with `checkin=2030-06-10` only | 400 | 400, JSON error response | Pass |
| P2-BOOK-01 | Read public booking summary | High | `GET :3000/booking/summary?roomid={{seedRoomId}}` after ROOM-01 | 200 with `bookings` array | 200, 1 summary entry | Pass |
| P2-REP-01 | Read selected room calendar | Medium | `GET :3005/report/room/{{seedRoomId}}` after ROOM-01 | 200 with `report` array | 200, 1 report entry | Pass |
| P2-BRAND-01 | Read property branding | Medium | `GET :3002/branding/` | 200 with a non-empty `name` | 200, property name present | Pass |
| P2-MSG-01 | Read the message count | Medium | `GET :3006/message/count` | 200 with a nonnegative integer | 200, count 1 | Pass |
| P2-MSG-02 | Reject missing message fields | High | `POST :3006/message/` as JSON `{}` | 400 with non-empty `fieldErrors` | 400, 10 field validation messages | Pass |
| P2-MSG-03 | Reject a subject one character below the minimum | Medium | Same POST. Use the collection fixture with four-character subject `Test` and complete remaining fields. | 400 and subject length validation message | 400, 1 field error for the 5–100 character subject rule | Pass |
| P2-MSG-04 | Reject malformed JSON | Medium | Same POST with raw body `{"subject":` | 400 | 400, JSON error response | Pass |
| P2-AUTH-01 | Reject invalid credentials | High | `POST :3004/auth/login` with the dummy invalid credentials in the request | 403 without a `Set-Cookie` header | 403, no cookie issued | Pass |
| P2-BOOK-02 | Reject a protected booking read without a session | High | `GET :3000/booking/` before AUTH-02, with a clean cookie jar | 403 | 403 | Pass |
| P2-AUTH-02 | Issue a session with valid sandbox credentials | High | `POST :3004/auth/login` with private `authUsername` and `authPassword` variables | 200 and a `token` cookie | 200, token cookie issued | Pass |
| P2-AUTH-03 | Validate the issued session | High | `POST :3004/auth/validate` with JSON `token` from AUTH-02 | 200 | 200 | Pass |
| P2-BOOK-03 | Read bookings with the issued cookie | High | `GET :3000/booking/?roomid={{seedRoomId}}` after ROOM-01 and AUTH-02. Keep the same cookie jar. | 200 with `bookings` array | 200, 1 booking | Pass |
| P2-AUTH-04 | End the generated session | High | `POST :3004/auth/logout` with JSON `token` from AUTH-02 | 200 | 200 | Pass |
| P2-AUTH-05 | Reject the revoked session | High | Repeat the validate request with that same token after AUTH-04. The collection then clears its temporary token variable. | 403 | 403 | Pass |

Port-only URLs above are shorthand for `http://127.0.0.1:<port>`. The room ID and counts are observations from this seeded run. The collection tolerates different counts where the contract only requires a list.

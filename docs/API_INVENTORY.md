# Restful Booker Platform 2.2 API inventory

The inventory uses local Spring service URLs from the pinned release. Paths ending in `/` retain the controller's trailing slash. Case IDs link an operation to observed evidence in the [manual execution record](MANUAL_EXECUTION.md). A dash indicates source review without a Phase 2 request for that operation. Expected responses in the table come from the pinned controllers and services. See the execution record for the actual outcomes. [Pinned upstream source](https://github.com/mwinteringham/restful-booker-platform/tree/60865403c827cb880187c71d7ad03c951e8d4f2c) · [Maintainer's Postman documentation](https://www.postman.com/automation-in-testing/restful-booker-collections/documentation/ci13ds3/restful-booker-platform)

All ports are on `http://127.0.0.1`. `Cookie` means the service expects a session cookie named `token`. `Body token` means the endpoint expects a JSON field named `token`. Enter local credentials privately and use the session issued by your own login.

| Module / host port | Method and path | Authentication and input | Expected response | Phase 2 case |
| --- | --- | --- | --- | --- |
| Auth / 3004 | `POST /auth/login` | JSON `username` and `password` | 200 with `Set-Cookie` for valid credentials, 403 for invalid credentials | AUTH-01, AUTH-02 |
| Auth / 3004 | `POST /auth/validate` | Body token | 200 for a valid session, 403 for an invalid session | AUTH-03, AUTH-05 |
| Auth / 3004 | `POST /auth/logout` | Body token | 200 when the session is removed, 404 when it is absent | AUTH-04 |
| Room / 3001 | `GET /room/` | Public. Optional `checkin` and `checkout` used together | 200 with `rooms` | ROOM-01 |
| Room / 3001 | `GET /room/{id}` | Public. Numeric room ID | 200 with room details or 404 | ROOM-02, ROOM-03 |
| Room / 3001 | `POST /room/` | Cookie and room JSON | 201 with created room | — |
| Room / 3001 | `PUT /room/{id}` | Cookie, numeric room ID and room JSON | 202 with updated room | — |
| Room / 3001 | `DELETE /room/{id}` | Cookie and numeric room ID | 202 for a deleted room | — |
| Booking / 3000 | `GET /booking/` | Cookie. Optional `roomid` | 200 with `bookings` or 403 without a session | BOOK-02, BOOK-03 |
| Booking / 3000 | `POST /booking/` | Public. Booking JSON | 201 with created booking, 409 for a date conflict | — |
| Booking / 3000 | `GET /booking/{id}` | Cookie and numeric booking ID | 200 with booking details or 404 | — |
| Booking / 3000 | `PUT /booking/{id}` | Cookie, numeric booking ID and booking JSON | 200 with the updated booking or 409 for conflict | — |
| Booking / 3000 | `DELETE /booking/{id}` | Cookie and numeric booking ID | 202 on deletion | — |
| Booking / 3000 | `GET /booking/unavailable` | Public. Required `checkin` and `checkout` in `YYYY-MM-DD` | 200 with a JSON array, 400 for a missing required parameter | AVAIL-01, AVAIL-02 |
| Booking / 3000 | `GET /booking/summary` | Public. Required `roomid` | 200 with `bookings` containing summary data | BOOK-01 |
| Message / 3006 | `GET /message/` | Direct controller has no cookie parameter | 200 with `messages` | — |
| Message / 3006 | `GET /message/count` | Public on the direct service | 200 with integer `count` | MSG-01 |
| Message / 3006 | `GET /message/{id}` | Direct controller has no cookie parameter. Numeric message ID | 200 with a message or 404 | — |
| Message / 3006 | `POST /message/` | Public. Message JSON | 201 for a valid message, 400 for a rejected request | MSG-02–04 cover rejection |
| Message / 3006 | `PUT /message/{id}/read` | Cookie and numeric message ID | 202 when marked read | — |
| Message / 3006 | `DELETE /message/{id}` | Cookie and numeric message ID | 202 on deletion | — |
| Branding / 3002 | `GET /branding/` | Public | 200 with property branding including `name` | BRAND-01 |
| Branding / 3002 | `PUT /branding/` | Cookie and branding JSON | 202 with updated branding | — |
| Report / 3005 | `GET /report/room/{id}` | Public. Numeric room ID | 200 with `report` entries | REP-01 |
| Report / 3005 | `GET /report/` | Cookie. Aggregates room and booking data | 200 with `report` entries | — |
| Assets / 8080 | `GET /api/room` | Public. Proxies to Room | 200 with `rooms` | ROOM-04 |
| All six Spring services | `GET /{service}/actuator/health` | Public on the dedicated loopback sandbox | 200 with `status` set to `UP` | H-BOOKING through H-MESSAGE |

Use the short case ID above with prefix `P2-`. Apart from the room proxy, Phase 2 uses direct service URLs. The site's proxy routes are a separate HTTP interface and may apply different rules or return different payloads. The inventory covers business controllers and health checks. Service-local Swagger UI follows `/{service}/swagger-ui/index.html` where available.

## Examples and validation rules

- List rooms with `GET http://127.0.0.1:3001/room/`. The response is an object containing a `rooms` array. Each room has a numeric `roomid`, which can be used in other calls.
- Request `GET http://127.0.0.1:3000/booking/unavailable?checkin=2030-06-10&checkout=2030-06-12`. Removing `checkout` exercises required query validation.
- Send `POST http://127.0.0.1:3004/auth/login` with `Content-Type: application/json` and `{ "username": "{{authUsername}}", "password": "{{authPassword}}" }`. Postman uses the response cookie on subsequent requests to the same host. Validate and logout accept `{ "token": "{{sessionToken}}" }` in the JSON body.
- Message subject length is 5–100 characters and description length is 20–2,000 in the pinned model. Phase 2 exercises a four-character subject. Room prices are 1–999, and room types are `Single`, `Double`, `Twin`, `Family` or `Suite` in the source. Those room validation boundaries need runtime coverage in later phases.

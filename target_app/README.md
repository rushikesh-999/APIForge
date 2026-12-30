# Restful Booker Platform setup on Windows

Restful Booker Platform (RBP) is an application under test (AUT) for learning how web services work together. Its Spring Boot services handle bookings, rooms, account sessions, messages, branding, and calendar reports. The Assets container runs the upstream Next.js site and proxies requests such as `/api/room` to the Room service. APIForge's Python tests will send HTTP requests to the local services. The dashboard and test runner will be separate APIForge components. [Upstream release 2.2](https://github.com/mwinteringham/restful-booker-platform/releases/tag/2.2)

## Dependencies and version

The container setup uses Docker Desktop's Linux engine and Docker Compose on Windows x64. Compose starts the seven services together and gives each service a name the others can use on a private project network. Git is needed to retrieve the optional source checkout, and Python is needed for the health script. APIForge uses maintainer-published images for release `2.2`, pinned by Linux amd64 manifest digest. The source checkout is pinned to `60865403c827cb880187c71d7ad03c951e8d4f2c`. [Pinned source and publishing workflows](https://github.com/mwinteringham/restful-booker-platform/tree/60865403c827cb880187c71d7ad03c951e8d4f2c)

The upstream native Windows build uses `build_locally.cmd`. The pinned README lists JDK 26+, Maven 3.9.14, Node 24.14.1 and npm 11.11.0. Upstream's service Dockerfiles also expect prebuilt Java JARs when building from scratch. The published images package those runtimes and build outputs, so the Compose path avoids installing the native build toolchain. [Pinned upstream README](https://github.com/mwinteringham/restful-booker-platform/blob/60865403c827cb880187c71d7ad03c951e8d4f2c/README.md) · [Booking Dockerfile](https://github.com/mwinteringham/restful-booker-platform/blob/60865403c827cb880187c71d7ad03c951e8d4f2c/booking/Dockerfile)

## Services and read-only probes

All addresses below use `http://127.0.0.1` plus the listed host port. A Spring Actuator health endpoint reports whether its service is running. The two room list calls also exercise normal application routing and seeded data.

| Service | Host port | Read-only check | Purpose |
| --- | ---: | --- | --- |
| Booking | 3000 | `/booking/actuator/health` | Reservations and booked dates |
| Room | 3001 | `/room/actuator/health`, `/room/` | Room inventory and availability filters |
| Branding | 3002 | `/branding/actuator/health` | Property and contact details |
| Auth | 3004 | `/auth/actuator/health` | Login and session validation |
| Report | 3005 | `/report/actuator/health` | Calendar reports across bookings and rooms |
| Message | 3006 | `/message/actuator/health` | Guest enquiries and message management |
| Assets | 8080 | `/api/room` | Site and browser-facing API proxy |

Source inspection identified direct `POST /auth/login` on port 3004. A successful login sets a `token` cookie, which protected endpoints such as room creation use for authorization. Booking has `/booking/unavailable` and `/booking/summary`, and Report has `/report/room/{id}`. These routes and the authentication flow still need runtime confirmation during manual testing. Swagger UI is defined per Spring service at `/<service>/swagger-ui/index.html`. [Maintainer's Postman API documentation](https://www.postman.com/automation-in-testing/restful-booker-collections/documentation/ci13ds3/restful-booker-platform) · [Pinned booking service documentation](https://github.com/mwinteringham/restful-booker-platform/blob/60865403c827cb880187c71d7ad03c951e8d4f2c/booking/README.md)

## Start and verify

Run from the APIForge directory in PowerShell. If Docker Desktop is stopped, open it from Start and wait for `docker version` to show both Client and Server. The first pull requires a substantial download. The seven registry sizes total about 1.1 GiB compressed before shared layers are counted once.

```powershell
docker version
docker compose config --quiet
docker compose pull
docker compose up -d --pull never
docker compose ps
python scripts/check_target.py
```

`config --quiet` validates the Compose file. `pull` downloads the pinned images. `up -d --pull never` starts them in the background from those local images. `ps` shows container state. A running container may still be starting its web service. Give it a moment and rerun the health script if necessary. The script uses Python's standard library and exits successfully when all six health endpoints return `UP` and both room routes return HTTP 200 with seeded room data. Open `http://127.0.0.1:8080/` to inspect the upstream site.

The first Windows run passed all eight checks, and the site's root returned HTTP 200. See the [Phase 1 verification record](../PROJECT_PLAN.md#verification-and-phase-gate).

If a service keeps failing, use `docker compose ps -a` and `docker compose logs --tail 50 rbp-room` (substitute the failing service name). If startup reports an occupied port, identify its owner before changing the port or stopping a process. If the Docker engine itself fails to start, check the error displayed in Docker Desktop first. [Docker Desktop Windows requirements](https://docs.docker.com/desktop/setup/install/windows-install/)

## Isolation, data, and attribution

The Compose file publishes only on `127.0.0.1`, so the service ports are intended for this Windows machine. It uses its own `apiforge-rbp` Compose project and has no host data mounts. Use the dedicated local instance for all APIForge requests. The upstream public demo is outside the execution environment.

Auth, Room, Booking, Branding and Message use separate, embedded in-memory H2 databases. For example, Booking initializes and seeds its database at startup and has an optional `dbServer` switch for external connections. Phase 1 leaves that switch off and publishes only HTTP ports. Stopping or restarting these services can reset in-memory records. Future test runs will use unique fixtures and clean up the records they create. Database access and read-only verification will be reassessed later. APIForge's planned SQLite execution database is separate. [Pinned Booking database implementation](https://github.com/mwinteringham/restful-booker-platform/blob/60865403c827cb880187c71d7ad03c951e8d4f2c/booking/src/main/java/com/automationintesting/db/BookingDB.java)

Restful Booker Platform is maintained by Mark Winteringham and upstream contributors under GPL-3.0. APIForge references the upstream images and keeps the optional source checkout outside tracked APIForge files. Preserve the upstream license and notices and follow its source-distribution terms if redistributing the target. For the optional checkout on another machine, run `git clone --depth 1 --branch 2.2 https://github.com/mwinteringham/restful-booker-platform.git target_app/upstream` and confirm the commit with `git -C target_app/upstream rev-parse HEAD`. [Upstream license](https://github.com/mwinteringham/restful-booker-platform/blob/60865403c827cb880187c71d7ad03c951e8d4f2c/LICENSE)

# APIForge career and demo materials

## Resume project entry

**APIForge | REST API Automation & Quality Engineering Platform**  
*Python, Pytest, Requests, JSON Schema, Allure, FastAPI, SQLite, React, TypeScript, Docker Compose, GitHub Actions*

- Built a reusable REST API test framework with 42 automated cases covering authentication, room and booking lifecycles, validation boundaries, schema checks, and service-to-service workflows.
- Built a nine-page dashboard and FastAPI runner that executes approved Pytest selections, persists results and linked defects in SQLite, and exports sanitized JSON, CSV, HTML, and Allure evidence.
- Verified smoke and regression in isolated Docker projects and configured GitHub Actions to retain reports after failures. Documented an upstream Room API defect with an HTTP 404 expectation and a reproducible HTTP 500 response.

**Short version for a single project line**

Built a 42-case REST API automation suite with Pytest, a FastAPI execution engine, a React dashboard, and isolated Docker smoke and regression runs with Allure reporting.

## LinkedIn draft

I built **APIForge**, a REST API testing project that starts with Postman investigation and ends with a dashboard that runs real Pytest cases. It covers 42 scenarios against an isolated Restful Booker Platform sandbox, including authentication, booking workflows, input validation, and JSON response contracts.

The full verification run found a reproducible upstream issue. Looking up a missing room returned HTTP 500 where the API should return HTTP 404. I kept the assertion, linked the defect to the actual result, and made the failure visible in the report. The smoke suite passed all five checks.

The project also includes Docker-based test isolation, workflow configuration for GitHub Actions, and a read-only portfolio build using recorded results.

## Interview questions and answers

**What problem does APIForge solve?**  
It makes API testing repeatable. A reviewer can inspect the same test definitions, run approved selections, and see the exact evidence behind a pass or failure.

**Why start with Postman?**  
It gives me a quick way to understand the contract and check actual behavior. Once I understand the request and expected response, I can turn that investigation into a reusable Pytest case.

**What makes the test framework reusable?**  
The shared transport handles HTTP, timing, and validation. Restful Booker-specific clients know the routes and business rules. Another target can reuse the transport with its own clients and fixtures.

**What does a fixture do here?**  
A fixture sets up data or a session before a test. It can create a temporary room, hand its ID to the test, and delete that exact room afterward. That keeps independent tests from relying on each other.

**What is the difference between a schema check and an integration check?**  
A schema check verifies the shape and types in a response. An integration check verifies that services behave correctly together. For example, the booking workflow checks that booking a room changes both availability and the report calendar.

**How do you explain 41 passes and one failure?**  
The suite ran all 42 cases. One test exposed a verified product mismatch. The room lookup returned HTTP 500 for an absent room, and the documented behavior is HTTP 404. The test keeps that expectation and the report records the evidence.

**How is a failing test different from a failed execution?**  
A test assertion can fail during a completed execution. A runner timeout or unavailable environment can prevent an execution from completing. APIForge records those separately, and a person confirms defects after reviewing evidence.

**How do you keep credentials and execution choices controlled?**  
The live server is bound to loopback. It maps a suite or case ID to a known Pytest selection. It receives sandbox credentials in its own environment and returns only sanitized results and HTTP metadata. The static portfolio has no execution controls or backend calls.

**What did Docker and GitHub Actions add?**  
The smoke and regression commands each get their own disposable network and target services. The workflow uses those same commands and is configured to keep evidence after test failures. I ran the commands locally and linted the workflow.

**How would you add a second target?**  
I would verify its API contract, write its own clients and cleanup fixtures, and reuse the transport. I would add that target to the runner's approved catalog and CI profiles only after reviewing the environment and endpoints. [Extension guide](../ARCHITECTURE.md#add-a-new-application-under-test)

## Three-minute demo video plan

| Time | Show | Say |
| --- | --- | --- |
| 0:00–0:25 | README and dashboard Overview | Introduce the pinned sandbox, 42 tests, and the path from Pytest to dashboard evidence. |
| 0:25–0:55 | API Explorer with **List rooms** | Send a real GET request and point out the status, elapsed time, and JSON shape. |
| 0:55–1:30 | Test Runner and **Smoke** | Start the suite in live mode, wait for completion, and show its five passing cases. |
| 1:30–2:15 | Full execution and the linked Room defect | Expand the failure, compare expected 404 with actual 500, and show the supporting record. |
| 2:15–2:45 | Allure and the read-only portfolio | Open the recorded report and use its capture time to explain which evidence came from a previous run. |
| 2:45–3:00 | Architecture and extension guide | Explain what is reusable and how another target would get its own clients and fixtures. |

Start the local dashboard before recording and enter credentials off-camera. Run the full suite once beforehand so its result is available in Execution History. If the recording uses the static build, label the view as recorded and use the screenshots to show the live run flow. [Dashboard setup](DASHBOARD.md) · [Portfolio preview](CI_AND_PORTFOLIO.md)

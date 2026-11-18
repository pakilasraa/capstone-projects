# Roadmap and checklist

Source: Five Software Development Capstone Project Briefs (`docs/capstone-projects-finals.pdf`).

Project 5 is built first. Project 1 starts only after Project 5 is functional, integrated, and tested. The two systems do not share a database, backend, or Flutter app.

Status key: `[x]` done, `[~]` started, `[ ]` not started.

## Comparison

| | Project 5 — Document requests | Project 1 — Facility maintenance |
| --- | --- | --- |
| PDF pages | 6–7, plus common rules on 8–9 | 2–3, plus common rules on 8–9 |
| Roles | Student, records personnel, administrator | Requester (student, faculty, or personnel), maintenance administrator, technician |
| Main workflow | Submitted → Under Verification → For Processing → Ready for Release → Released | Submitted → Under Review → Assigned → In Progress → Completed → Closed |
| Branch | Reject a deficient request during verification | Requester may edit while the request is still pending; requester acknowledges resolution |
| Files | Supporting documents on the request | Before photos from the requester and after photos from the technician |
| Mobile users | Students, and authorized staff on assigned requests | Requesters and technicians. Administrators work in Django. |
| Reports | Pending queues, volume, completion, turnaround | Workload, unresolved cases, completion time |
| Harder parts | Unique request numbers, file checks, role rules, release record | Same, plus assignment workload, two photo stages, and the acknowledge-to-close step |
| Out of scope | Generating or editing official academic records | — |

Project 5 is first because the path is one request moving through office steps. Project 1 adds locations, priorities, technician assignment, and before/after photos.

## Folder structure

The workspace root is the capstone folder.

```
project-1-maintenance/
  backend/
  flutter_app/
project-5-document-request/
  .venv/
  backend/
  flutter_app/
docs/
  capstone-projects-finals.pdf
```

Project 5 backend apps:

| App | Responsibility |
| --- | --- |
| `accounts` | Users, roles, student profiles, login tokens |
| `catalog` | Document types, requirements, guidelines |
| `docrequests` | Requests, attachments, staff assignment, status history, release |
| `notifications` | In-app messages for status changes and release availability |

Project 1 backend apps, when that project starts:

| App | Responsibility |
| --- | --- |
| `accounts` | Requester, maintenance administrator, technician |
| `facilities` | Categories, buildings, rooms |
| `servicerequests` | Requests, photos, assignment, work notes, status history |
| `notifications` | Status and assignment messages |

How the pieces talk:

1. Flutter sends HTTPS or local HTTP requests to Django REST Framework.
2. DRF checks the token and the user's role, then validates the body.
3. Django writes rows to PostgreSQL and returns JSON.
4. Staff also use Django template pages for the office dashboard. Those pages use the same database and the same rules as the API.

## Project 5 models

| Model | App | Main fields | Relationships |
| --- | --- | --- | --- |
| User | accounts | username, password hash, name, email, role | — |
| StudentProfile | accounts | student number, program, year level, contact number | one-to-one User |
| DocumentType | catalog | code, name, description, guidelines, active flag | — |
| DocumentRequirement | catalog | description, mandatory flag, sort order | many-to-one DocumentType |
| DocumentRequest | docrequests | request number, copies, purpose, status, rejection reason, submitted time, assigned staff | many-to-one User (student), many-to-one DocumentType, many-to-one User (assignee) |
| RequestAttachment | docrequests | file, original name, uploaded time | many-to-one DocumentRequest |
| WorkflowEvent | docrequests | actor, from status, to status, action, notes, time | many-to-one DocumentRequest |
| ReleaseRecord | docrequests | release date, recipient, delivery method, notes | one-to-one DocumentRequest, many-to-one User (released by) |
| Notification | notifications | title, message, read flag, type, time | many-to-one User, optional many-to-one DocumentRequest |

Allowed status changes, checked on the server:

- Submitted → Under Verification
- Under Verification → For Processing, or Rejected
- For Processing → Ready for Release
- Ready for Release → Released, and a release record is required
- Rejected stops the request. The student submits a new request if they still need the document.

Students create and view their own requests. Records personnel act on requests assigned to them. Administrators assign staff, manage the catalog, and see reports.

Request numbers look like `DR-2026-00001`. They are created inside a database transaction so two students cannot receive the same number.

## Project 1 models

| Model | App | Main fields | Relationships |
| --- | --- | --- | --- |
| User | accounts | username, password hash, name, email, role | — |
| MaintenanceCategory | facilities | name, description, active flag | — |
| Building | facilities | name, code | — |
| Room | facilities | name or number | many-to-one Building |
| ServiceRequest | servicerequests | description, priority, status, submitted time | many-to-one User (requester), category, building, room |
| RequestPhoto | servicerequests | image, stage (before or after) | many-to-one ServiceRequest |
| WorkUpdate | servicerequests | notes, time | many-to-one ServiceRequest, many-to-one User (technician) |
| WorkflowEvent | servicerequests | actor, from status, to status, notes, time | many-to-one ServiceRequest |
| Notification | notifications | title, message, read flag, time | many-to-one User |

Allowed status changes:

- Submitted → Under Review
- Under Review → Assigned, with a technician and a priority
- Assigned → In Progress
- In Progress → Completed, with completion notes
- Completed → Closed when the requester acknowledges the work

A requester can edit a request only while it is still Submitted.

## Development order

1. Finish Project 5 phases below.
2. Demonstrate one request from Flutter, through the API, into PostgreSQL, through the Django office screens, and back to Flutter.
3. Repeat the same phase order for Project 1.

## Project 5 phases

### Phase 1 — Requirements

- [x] Read the brief, pages 6–9
- [x] List roles: student, records personnel, administrator
- [x] List modules from the feature table on pages 6–7
- [ ] Write the short SRS, use cases, and wireframes (submission package, page 8)

### Phase 2 — Architecture

- [x] Separate backend and Flutter app
- [x] Choose the four Django apps
- [x] Choose token authentication and server-side role checks
- [ ] Draw the architecture diagram for the manuscript

### Phase 3 — Database

- [x] List tables, keys, and relationships
- [x] Implement the remaining models
- [x] Create and apply migrations on PostgreSQL
- [x] Draw the ERD and write the data dictionary (`docs/project-5-data-dictionary.md`)

### Phase 4 — Django API

- [x] Project, PostgreSQL settings, custom user, Swagger shell
- [x] Install PostgreSQL and migrate
- [x] Registration and token login
- [x] Role permissions on catalog and request endpoints. Students see only their own requests. Records staff see only assigned requests.
- [x] Catalog endpoints
- [x] Request create, list, detail, attachment upload
- [x] Unique request numbers are returned by the request API
- [x] Verification, rejection, assignment, processing, release
- [x] Notifications for the signed-in user, including mark as read
- [ ] Report endpoints
- [x] API tests for valid input, invalid input, and forbidden roles

### Phase 5 — Web administration

- [x] Staff login page
- [x] Queues and request processing screens
- [x] Catalog and user management for administrators
- [x] Dashboard: pending, volume, completion, turnaround
- [x] Audit history page
- [x] Responsive Bootstrap layout

### Phase 6 — Flutter

- [x] Android project shell and app label
- [x] Token storage
- [x] Student sign-in
- [x] Catalog and guidelines
- [x] Submit request and attachments
- [x] Status tracking, history, notifications, release instructions
- [x] Staff screens for assigned requests
- [x] Loading, empty, validation, and error states

### Phase 7 — Integration and testing

- [x] CRUD against PostgreSQL
- [x] Auth and role tests
- [x] Every status change, including rejection
- [x] Flutter to API with a real saved request
- [x] Fix defects found by those tests

### Phase 8 — Deployment and documentation

- [ ] README kept current
- [ ] Install guide and user manual
- [ ] API documentation with sample requests
- [ ] Release APK pointed at the deployed backend
- [ ] Feature checklist matched to pages 7–9
- [ ] Live demonstration: Flutter → API → PostgreSQL → Django web → Flutter

## Project 1 phases

Do not start these until Project 5's phase 7 is complete.

- [ ] Phase 1 — Requirements from pages 2–3 and 8–9
- [ ] Phase 2 — Separate Django apps and Flutter app
- [ ] Phase 3 — Facilities, requests, photos, history
- [ ] Phase 4 — API, assignment, workflow, notifications, reports, tests
- [ ] Phase 5 — Administrator dashboard in Django
- [ ] Phase 6 — Requester and technician Flutter flows
- [ ] Phase 7 — Integration tests
- [ ] Phase 8 — APK, deployment, documentation, demonstration

## How to prove a requirement is done

| PDF check | Evidence |
| --- | --- |
| Authentication and roles (p. 7, p. 8) | A student token cannot open staff actions. A staff token cannot release an unassigned request. Tests show 401 and 403. |
| Catalog and profile (p. 7) | A student profile row and at least three document types exist in PostgreSQL and appear in Flutter. |
| Create request and request number (p. 6–7) | A new row has a unique `DR-YYYY-#####` number and a timestamp. |
| Attachment validation (p. 7) | An allowed file is saved. An oversized or disallowed file returns 400 and is not stored. |
| Workflow and rejection (p. 6) | Skipping a status returns 400. Rejection stores the reason and stops the request. |
| Staff assignment and history (p. 6–7) | Assignment and every status change create a history row with actor and time. |
| Notifications and release (p. 6–7) | The student sees a notification. Release stores date, recipient, and delivery method. |
| Dashboard (p. 7) | The web dashboard counts pending work, volume, completed requests, and turnaround from the database. |
| Flutter workflows (p. 7–8) | Student and staff screens show API data. Create and update calls change PostgreSQL. |
| API docs and tests (p. 8) | `/api/docs/` loads. Automated tests cover success, failure, and permissions. |
| Deployment (p. 8–9) | A phone or emulator running the release APK completes one request that staff then process on the deployed site. |

## Most difficult pieces

1. Status changes must be enforced in one server function, used by both the API and the web pages.
2. Request numbers must stay unique when two students submit at the same time.
3. File uploads need type and size checks, and the phone must send multipart data with the token.
4. Staff may update only assigned requests. Administrators may update any request.
5. Turnaround time must use stored timestamps, not values typed into the report.
6. The phone must keep the token in secure storage and send the user to sign-in again when the token is rejected.

## Setup progress on this machine

- [x] Python 3.14, Git, and Flutter 3.38 are installed
- [x] Project 5 virtual environment and packages installed
- [x] Django project and four apps created
- [x] Custom user model written, before any migration
- [x] `python manage.py check` reported no issues
- [x] `accounts/migrations/0001_initial.py` created
- [x] `flutter analyze` reported no issues
- [x] PostgreSQL 17 is installed, running, and `psql` is on the user PATH
- [x] Database `docrequest_db` and user `docrequest_user` created
- [x] Migrations applied, including `accounts.0001_initial`
- [x] `http://127.0.0.1:8000/api/health/` returned `{"status": "ok", "service": "Student Document Request API"}`
- [ ] Flutter shell has not been run on a device yet

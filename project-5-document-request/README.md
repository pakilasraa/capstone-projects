# Project 5 — Student Document Request

Students submit requests for academic documents. Records staff verify, process, and record the release. The system tracks requests. It does not create or change official academic records.

## What is set up

- Python virtual environment in `.venv`
- Django project in `backend/` with apps `accounts`, `catalog`, `docrequests`, and `notifications`
- Custom user with roles: student, records personnel, administrator
- PostgreSQL settings read from `backend/.env`
- API documentation route reserved at `/api/docs/`
- Records office website and Flutter Android app in `flutter_app/`

The API, the office website, and the mobile screens are in place.

Architecture diagrams: `../docs/project-5-architecture.md`  
Deployment package: `deploy/README.md`  
Request reports API: `GET /api/reports/requests/`  
APK build script: `scripts/build-apk.ps1`

## Requirements

- Windows PowerShell
- Python 3.14 (already used for `.venv`)
- Flutter 3.38 (already used to create the app)
- PostgreSQL 17, installed and running as the `postgresql-x64-17` service.

## 1. Install PostgreSQL

1. Install [PostgreSQL 17 for Windows](https://www.postgresql.org/download/windows/) or run:

```powershell
winget install --id PostgreSQL.PostgreSQL.17 -e
```

2. During setup, set a password for the `postgres` superuser and remember it.
3. Add PostgreSQL's `bin` folder to your PATH, then open a new PowerShell window. The usual path is:

`C:\Program Files\PostgreSQL\17\bin`

4. Create the application database. Replace the password with one you choose:

```powershell
psql -U postgres -h localhost
```

```sql
CREATE USER docrequest_user WITH PASSWORD 'choose-a-strong-password';
CREATE DATABASE docrequest_db OWNER docrequest_user;
\q
```

5. Open `backend/.env` and set `POSTGRES_PASSWORD` to that same password.

## 2. Run the backend

From `project-5-document-request`:

```powershell
.\.venv\Scripts\Activate.ps1
cd backend
python manage.py check
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

If PowerShell blocks the activate script, run this once, then try again:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

Expected results after PostgreSQL is installed and migrated:

- `python manage.py check` prints `System check identified no issues`.
- `python manage.py runserver` serves `http://127.0.0.1:8000/`.
- `http://127.0.0.1:8000/api/health/` returns `{"status": "ok", "service": "Student Document Request API"}`.
- `http://127.0.0.1:8000/api/docs/` opens Swagger.
- `http://127.0.0.1:8000/admin/` opens the Django admin login.

`createsuperuser` creates an administrator account. The password you type is stored as a hash. It is not written in the source code.

### Load demo data (for the end-to-end demonstration)

```powershell
python manage.py seed_demo            # about 120 requests across 7 document types
python manage.py seed_demo --reset    # rebuild the seeded requests
```

Creates 2 administrators, 3 records staff, 30 students, extra catalog entries, and requests in every status with attachments, history, release records, and notifications. Password for every seeded account is `Request-pass-123` (for example `admin.demo`, `records.maria`, `juan.delacruz`).

## 3. Run the Flutter app

Start the Django server first, then from `project-5-document-request/flutter_app`:

```powershell
flutter analyze
flutter test
flutter run -d chrome
```

`flutter run` by itself looks for an Android phone or emulator. This computer does not have one, and Windows desktop builds need Visual Studio with the C++ workload. Chrome can run the same screens while you wait for a phone. Use `flutter run -d chrome`, and leave the server address at `http://127.0.0.1:8000`.

On the sign-in screen, the server address is how the phone finds Django:

- Android emulator: `http://10.0.2.2:8000`
- A phone on the same Wi-Fi: `http://<this-computer-ip>:8000`

For a physical phone, add that computer IP to `DJANGO_ALLOWED_HOSTS` in `backend/.env`, restart Django with `python manage.py runserver 0.0.0.0:8000`, and keep the phone and the computer on the same network.

Students can create an account in the app. Records staff sign in with an account an administrator created on the office website. Demo password for `ana.cruz`, `records`, and `office` is `Request-pass-123`. Students see their own requests. Records staff see only requests assigned to them and can move those one step at a time.

## What was tested

- `python manage.py test` — 54 tests passed on PostgreSQL. They cover registration, role limits, catalog changes, file checks, rejection, and a full release.
- A live request, `DR-2026-00004`, was submitted through the API, assigned to `records`, released, and then shown on the office website with the same release instruction.
- `python manage.py makemigrations accounts` — wrote `accounts/migrations/0001_initial.py`. Django also warned that port 5432 did not accept a connection.
- `flutter analyze` — no issues.
- `python manage.py migrate` — applied the accounts and Django system tables to `docrequest_db`.
- `http://127.0.0.1:8000/api/health/` — returns `{"status": "ok", "service": "Student Document Request API"}`.
- `http://127.0.0.1:8000/api/docs/` and `http://127.0.0.1:8000/admin/login/` — both open.

## Sign-in API

Students register themselves. The API always saves them as students, even if the request body contains another role. Staff and administrator accounts are created in the Django admin.

| Method | Path | Auth |
| --- | --- | --- |
| POST | `/api/auth/register/` | Public |
| POST | `/api/auth/login/` | Public |
| POST | `/api/auth/logout/` | Token |
| GET | `/api/auth/me/` | Token |

Send the token as `Authorization: Token <key>`.

## Catalog and requests

| Method | Path | Who |
| --- | --- | --- |
| GET | `/api/catalog/document-types/` | Signed-in user. Students see active types only. |
| POST | `/api/catalog/document-types/` | Administrator |
| POST | `/api/requests/` | Student |
| GET | `/api/requests/` | Student sees their own. Records staff see assigned requests. Administrator sees all. |
| GET | `/api/requests/<id>/` | Same visibility as the list |
| POST | `/api/requests/<id>/attachments/` | The student who owns the request, while it is submitted or under verification |

Send files as multipart form data with the field name `file`. Allowed files are PDF, Word, JPEG, and PNG, up to 5 MB.

The catalog starts with Certificate of Enrollment (`COE`), Certificate of Grades (`COG`), and Transcript of Records (`TOR`).

## Workflow

An administrator assigns a request. The assigned records staff member, or an administrator, then moves it one step at a time.

| Method | Path | Who |
| --- | --- | --- |
| GET | `/api/auth/staff/` | Administrator. Lists people who can receive an assignment. |
| POST | `/api/requests/<id>/assign/` | Administrator. Body: `{"assignee": <user id>}` |
| POST | `/api/requests/<id>/status/` | Assigned records staff or an administrator. Body: `{"status": "<next status>", "notes": ""}` |
| POST | `/api/requests/<id>/release/` | Assigned records staff or an administrator, only when the request is ready for release. |
| GET | `/api/notifications/` | The signed-in user's own messages |
| POST | `/api/notifications/<id>/read/` | Marks one of those messages as read |

Allowed status values, in order: `under_verification`, `for_processing`, `ready_for_release`. From under verification, staff may instead send `rejected` with a reason in `notes`. A rejected request stops. Release body fields are `recipient_name`, `delivery_method` (`pickup` or `authorized_representative`), and optional `instructions`.

## Current limit

The `postgres` superuser password is set on the local machine only and is not stored in this repository. The Django application uses a separate database user. Its password stays in `backend/.env`, which is git-ignored.

Open the records office at http://127.0.0.1:8000/ and sign in as `office` or `records`. Students are turned away from this website and use the Flutter app instead.

The app saves the sign-in token on the phone. No Android emulator or phone was connected on this computer, so the screens have been tested with widget tests and a live API test, not by tapping through them on a device. A release APK is not built yet.

# Project 3 — Student Internship and On-the-Job Training Monitoring System

Full-stack capstone: **Django + DRF + PostgreSQL-ready backend**, **Django web portal**, and **Flutter Android app**.

## What's included

- Role-based users: Administrator, Coordinator, Intern, Company Supervisor
- Partner organizations, sites, placements, and supervisor assignment
- Intern attendance with GPS capture, hour calculation, and supervisor validation
- Daily accomplishments with file attachments and review workflow
- Validated hours / remaining hours progress
- Supervisor evaluations
- Coordinator web dashboard and reports (progress, missing weekday submissions, attendance/evaluation summaries)
- JWT-secured REST APIs + OpenAPI/Swagger at `/api/docs/`
- Seeded demo data and automated API/portal tests

## Quick start (backend)

```powershell
cd "c:\Users\HP\Documents\MOBILE APPDEV\project-3-internship-ojt\backend"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py runserver 0.0.0.0:8000
```

Open:

- Web portal: http://127.0.0.1:8000/
- Django admin: http://127.0.0.1:8000/admin/
- API docs: http://127.0.0.1:8000/api/docs/

### Demo accounts

| Role | Username | Password |
|------|----------|----------|
| Admin | admin | Admin@12345 |
| Coordinator | coordinator | Coord@12345 |
| Supervisor | supervisor | Super@12345 |
| Intern | intern | Intern@12345 |

### Bulk demo data

`python manage.py seed_demo` also creates 10 partner organizations, 10 supervisors (`sup.<lastname>`), 30 interns (`<firstname>.<lastname>`), placements in every status, about 900 attendance records, 700 accomplishments, evaluations, and notifications. Password for the generated accounts is `Demo@12345`. Use `--interns 0` to seed only the four accounts above.

### Supervisor team roster

For the new three-team demo, run `python manage.py seed_roster` instead of `seed_demo`. On a fresh database this creates 3 supervisors, 30 interns (10 per supervisor), and their placements and sample submissions. Supervisor logins are `supervisor`, `supervisor2`, and `supervisor3` with password `Super@12345`; intern logins are `intern`, `intern02` through `intern30` with password `Intern@12345`. Re-running this command does not duplicate the roster. Neither command clears existing data; running both combines their demo records.

### Account creation

Coordinators and administrators create intern/supervisor accounts in the web portal's **Accounts** page, then assign them through **Placements**. The Flutter app supports sign-in with those credentials; mobile self-registration is disabled. The `/api/auth/register/` endpoint also requires a coordinator/admin login.

## PostgreSQL (faculty / final demo)

Docker Desktop must be running from the project root:

```powershell
cd "c:\Users\HP\Documents\MOBILE APPDEV\project-3-internship-ojt"
docker compose up -d
```

Then in `backend/.env`:

```
USE_POSTGRES=True
POSTGRES_DB=ojt_monitor
POSTGRES_USER=ojt_user
POSTGRES_PASSWORD=ojt_pass
POSTGRES_HOST=127.0.0.1
POSTGRES_PORT=5432
```

Re-run migrate/seed. Default development DB is SQLite when `USE_POSTGRES` is false.

## Flutter mobile

See [`mobile/README.md`](mobile/README.md).

```powershell
cd mobile
flutter pub get
flutter run --dart-define=API_BASE_URL=http://10.0.2.2:8000/api
```

Release APK:

```powershell
.\scripts\build-apk.ps1 -ApiBaseUrl "http://10.0.2.2:8000/api"
```

## Tests

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python manage.py test
```

## Documentation

- [`docs/project-3-demo-checklist.md`](docs/project-3-demo-checklist.md) — demo walkthrough
- [`docs/project-3-architecture.md`](docs/project-3-architecture.md) — system diagram / layers
- [`docs/ERD.md`](docs/ERD.md) — data model
- [`docs/API.md`](docs/API.md) — endpoint summary
- Live OpenAPI: `/api/docs/`

## Mandatory end-to-end demo path

1. Intern signs in on Flutter → Time in (GPS) → Time out → Submit accomplishment
2. Record persists via DRF into the database
3. Supervisor/coordinator reviews attendance/accomplishment in Flutter or Django web portal
4. Intern Progress tab shows updated validated hours
5. Coordinator opens Reports for completion + missing submissions

# Project 3 — Completion & demo checklist

Student Internship / OJT Monitoring (Django + DRF + Flutter + PostgreSQL).

## Before demo day

- [ ] PostgreSQL via `docker compose up -d` (or local Postgres); `backend/.env` with `USE_POSTGRES=True`.
- [ ] Backend venv: `cd backend` → `python -m venv .venv` → activate → `pip install -r requirements.txt`.
- [ ] `python manage.py migrate` then `python manage.py seed_demo`.
- [ ] `python manage.py runserver 0.0.0.0:8000` (reachable from phone/emulator).
- [ ] Release APK: `.\scripts\build-apk.ps1 -ApiBaseUrl "http://YOUR_LAN_IP:8000/api"`.
- [ ] Install `mobile/build/app/outputs/flutter-apk/app-release.apk`.
- [ ] Chrome portal: `http://127.0.0.1:8000/` (coordinator account).

### Demo accounts (seed)

| Role | Username | Password |
|------|----------|----------|
| Admin | admin | Admin@12345 |
| Coordinator | coordinator | Coord@12345 |
| Supervisor | supervisor | Super@12345 |
| Intern | intern | Intern@12345 |

## Feature walkthrough (faculty)

### Intern (Flutter)

1. Sign in as intern.
2. Time in (allow location) → Time out.
3. Submit accomplishment with optional PDF/JPG/PNG/DOC attachment.
4. Open Progress tab for validated / remaining hours.
5. Open Notifications after supervisor reviews.

### Supervisor (Flutter)

1. Sign in as supervisor.
2. Approve/reject pending attendance and accomplishments.
3. Submit evaluation scores (1–5) on Progress tab.

### Coordinator (Django web)

1. Sign in at `/` as coordinator.
2. Add organization + site under Organizations.
3. Confirm placement list / create placement if needed.
4. Review attendance & accomplishment queues (or rely on supervisor mobile review).
5. Open **Reports**: completion summary + **Missing submissions (weekdays)**.

### Reports API (optional live check)

- `GET /api/reports/progress/`
- `GET /api/reports/missing-submissions/`
- `GET /api/reports/attendance/`
- `GET /api/reports/evaluations/`
- Swagger: `/api/docs/`

## Automated checks

```powershell
cd project-3-internship-ojt\backend
.\.venv\Scripts\Activate.ps1
python manage.py test
cd ..\mobile
flutter analyze
flutter test
```

## Packaging notes

- Docker compose under project root is optional for Chrome demos; PostgreSQL is required for the final integrated demo.
- Emulator API host: `10.0.2.2`; physical device: laptop LAN IP.
- Coordinators/admins are blocked on the mobile app and directed to the web portal.
- Architecture: `docs/project-3-architecture.md`. ERD: `docs/ERD.md`.

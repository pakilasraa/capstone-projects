# Project 5 — Completion & demo checklist

Student Document Request System (Django + DRF + Flutter + PostgreSQL).

## Before demo day

- [ ] PostgreSQL running; `.env` filled (never commit secrets).
- [ ] Backend: `python manage.py migrate` then `python manage.py seed_demo` (or create admin/staff/student accounts).
- [ ] Backend reachable from the phone/emulator (`API_BASE_URL` / `--dart-define`).
- [ ] Release APK built: `.\scripts\build-apk.ps1 -ApiBaseUrl "http://YOUR_LAN_IP:8000"`.
- [ ] Install `flutter_app/build/app/outputs/flutter-apk/app-release.apk` on the demo Android device.
- [ ] Chrome office portal open: `http://127.0.0.1:8000/office/` (admin + records accounts).

## Feature walkthrough (faculty)

### Student (Flutter)

1. Register / sign in as student.
2. Create a document request; upload required attachments (PDF/JPG/PNG/DOC).
3. Watch status updates and in-app notifications after staff moves the request.
4. After release, open release details / pickup instructions.

### Administrator (Flutter or office web)

1. Sign in as administrator.
2. Open a submitted request → **Assign** to records personnel.
3. Confirm assignee sees the request and an assignment notification.

### Records personnel (Flutter or office web)

1. Sign in as assigned staff.
2. Advance status one step at a time: submitted → under verification → for processing → ready for release.
3. Attempt release **without** required attachments → blocked until uploads are complete.
4. Reject with a reason (student sees rejection).
5. Complete a happy path and **release** (recipient + delivery method).

### Reports

1. Office dashboard charts use live DB counts (no mock series).
2. `GET /api/reports/requests/` returns volume / turnaround / chart data for staff.

## Automated checks

```powershell
cd project-5-document-request\backend
.\.venv\Scripts\python.exe manage.py test
cd ..\flutter_app
flutter analyze
flutter test
```

## Packaging notes

- Docker compose under `deploy/` is optional (local Postgres + runserver is enough for Chrome demos).
- APK must point at a reachable host (emulator: `10.0.2.2`; physical device: laptop LAN IP).
- Architecture / API notes: `docs/project-5-architecture.md`.

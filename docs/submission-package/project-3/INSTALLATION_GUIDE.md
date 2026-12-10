# Project 3 — Installation Guide

Student Internship and On-the-Job Training Monitoring System.

## Requirements

- Windows 10/11
- Python 3.12+
- Flutter 3.38+
- PostgreSQL recommended for final demo (SQLite allowed for local Chrome smoke tests)
- Optional: Docker Desktop

## 1. Backend

```powershell
cd "c:\Users\HP\Documents\MOBILE APPDEV\project-3-internship-ojt\backend"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
python manage.py migrate
python manage.py seed_demo
python manage.py runserver 0.0.0.0:8100
```

Open:

- Coordinator portal: http://127.0.0.1:8100/
- API docs: http://127.0.0.1:8100/api/docs/

### PostgreSQL mode (final demo)

```powershell
cd ..
docker compose up -d
```

In `backend/.env`:

```
USE_POSTGRES=True
POSTGRES_DB=ojt_monitor
POSTGRES_USER=ojt_user
POSTGRES_PASSWORD=ojt_pass
POSTGRES_HOST=127.0.0.1
POSTGRES_PORT=5432
```

Then migrate and seed again.

## 2. Mobile app

Install:

`releases/project-3-ojt-monitor-release.apk`

Or run from source:

```powershell
cd mobile
flutter pub get
flutter run --dart-define=API_BASE_URL=http://10.0.2.2:8100/api
```

Note: Project 3 API base URL includes `/api`.

## 3. Seeded demo accounts

| Role | Username | Password |
| --- | --- | --- |
| Admin | `admin` | `Admin@12345` |
| Coordinator | `coordinator` | `Coord@12345` |
| Supervisor | `supervisor` | `Super@12345` |
| Intern | `intern` | `Intern@12345` |

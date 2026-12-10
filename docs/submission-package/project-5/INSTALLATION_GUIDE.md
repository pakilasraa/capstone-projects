# Project 5 — Installation Guide

Student Document Request, Processing, and Release Management System.

## Requirements

- Windows 10/11
- Python 3.12+ (3.14 used in development)
- PostgreSQL 16/17
- Flutter 3.38+ (for rebuild / Chrome demo)
- Optional: Docker Desktop

## 1. Backend (PostgreSQL + Django)

```powershell
cd "c:\Users\HP\Documents\MOBILE APPDEV\project-5-document-request"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt
copy backend\.env.example backend\.env
```

Edit `backend\.env`: set `POSTGRES_PASSWORD`, `DJANGO_SECRET_KEY`, and `DJANGO_ALLOWED_HOSTS`.

Create the database (once):

```sql
CREATE USER docrequest_user WITH PASSWORD 'your-password';
CREATE DATABASE docrequest_db OWNER docrequest_user;
```

```powershell
cd backend
python manage.py migrate
python manage.py seed_demo
python manage.py runserver 0.0.0.0:8000
```

Open:

- Office web: http://127.0.0.1:8000/
- API docs: http://127.0.0.1:8000/api/docs/
- Health: http://127.0.0.1:8000/api/health/

### Docker alternative

```powershell
copy backend\.env.example backend\.env
docker compose -f deploy\docker-compose.yml up --build
```

## 2. Mobile app

Install the submission APK:

`releases/project-5-document-request-release.apk`

Or run from source:

```powershell
cd flutter_app
flutter pub get
flutter run --dart-define=API_BASE_URL=http://10.0.2.2:8000
```

- Android emulator: `http://10.0.2.2:8000`
- Physical phone (same Wi-Fi): `http://YOUR_LAN_IP:8000`
- ngrok: `https://YOUR_SUBDOMAIN.ngrok-free.app` (add host to `DJANGO_ALLOWED_HOSTS`)

## 3. Seeded demo accounts

Password for all seeded users: `Request-pass-123`

| Role | Username |
| --- | --- |
| Administrator | `admin.demo` |
| Records personnel | `records.maria` |
| Student | `ana.cruz` |

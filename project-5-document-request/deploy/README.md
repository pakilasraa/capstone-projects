# Project 5 deployment package

## 1. Backend with Docker Compose

From `project-5-document-request/`:

```powershell
copy backend\.env.example backend\.env
# Edit backend\.env passwords and DJANGO_SECRET_KEY
docker compose -f deploy\docker-compose.yml up --build
```

Services:

- `db` — PostgreSQL 16
- `web` — Django (`migrate`, `runserver` on port 8000)

Office site: http://127.0.0.1:8000/  
API docs: http://127.0.0.1:8000/api/docs/

## 2. Flutter release APK

```powershell
cd flutter_app
flutter pub get
flutter build apk --release --dart-define=API_BASE_URL=http://10.0.2.2:8000
```

APK output:

`flutter_app/build/app/outputs/flutter-apk/app-release.apk`

For a physical phone, replace the API base URL with your PC LAN IP.

## 3. Local demo without Docker

Use the project README: create PostgreSQL, activate `.venv`, run `python manage.py runserver`, then `flutter run -d chrome` or a device.

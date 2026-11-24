# Project 3 deployment package

## Full stack (Postgres + Django)

From `project-3-internship-ojt/`:

```powershell
docker compose up --build
```

- API / coordinator portal: http://127.0.0.1:8000/
- API docs: http://127.0.0.1:8000/api/docs/

Seed demo users (optional, after containers are up):

```powershell
docker compose exec web python manage.py seed_demo
```

## Flutter release APK

```powershell
cd mobile
flutter pub get
flutter build apk --release --dart-define=API_BASE_URL=http://10.0.2.2:8000/api
```

APK: `mobile/build/app/outputs/flutter-apk/app-release.apk`

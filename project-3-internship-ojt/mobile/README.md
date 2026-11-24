# OJT Monitor — Flutter App

## Prerequisites

1. Install [Flutter](https://docs.flutter.dev/get-started/install/windows)
2. Backend running at `http://127.0.0.1:8000`

## First-time platform scaffolding

If `android/` is missing, generate platform folders while keeping this `lib/`:

```bash
flutter create --project-name ojt_monitor .
flutter pub get
```

## Configure API base URL

Defaults: Chrome/desktop → `http://127.0.0.1:8000/api`; Android emulator → `http://10.0.2.2:8000/api`

For a physical device, pass your PC LAN IP:

```bash
flutter run --dart-define=API_BASE_URL=http://192.168.1.10:8000/api
```

## Android permissions

Ensure `android/app/src/main/AndroidManifest.xml` includes:

```xml
<uses-permission android:name="android.permission.INTERNET"/>
<uses-permission android:name="android.permission.ACCESS_COARSE_LOCATION"/>
<uses-permission android:name="android.permission.ACCESS_FINE_LOCATION"/>
```

Also set `android:usesCleartextTraffic="true"` on `<application>` for local HTTP development.

## Demo accounts

| Role | Username | Password |
|------|----------|----------|
| Intern | intern | Intern@12345 |
| Supervisor | supervisor | Super@12345 |

## Build release APK

```bash
flutter build apk --release --dart-define=API_BASE_URL=https://your-server/api
```

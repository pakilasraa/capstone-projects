# Project 3 — Test results

Captured locally while finishing the Project 3 demo package.

## Backend

```
cd project-3-internship-ojt\backend
.\.venv\Scripts\python.exe manage.py test
```

Result: **17 tests OK** (accounts, internships, webportal).

Coverage includes login/me/register, attendance time-in/out + approve/reject hours, duplicate time-in, evaluation bounds, accomplishment attach validation, progress/missing/attendance/evaluation reports, and coordinator portal reports/org site create.

## Flutter

```
cd project-3-internship-ojt\mobile
flutter analyze
flutter test
```

Result: widget test **passed**. Analyze reported only informational lint notes (deprecated `value`, async `BuildContext` usage) — no errors.

## Release APK

Built via `.\scripts\build-apk.ps1` after aligning Android Gradle Plugin with the working Project 5 toolchain (AGP 8.11.1 / Gradle 8.14).

Output: `mobile/build/app/outputs/flutter-apk/app-release.apk`

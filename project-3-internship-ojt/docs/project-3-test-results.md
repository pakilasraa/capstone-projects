# Project 3 — Test results

Rechecked locally on 2026-12-12 after integrating the Project 3 account-provisioning changes.

## Backend

```
cd project-3-internship-ojt\backend
.\.venv\Scripts\python.exe manage.py test
```

Result: **26 tests OK** (accounts, internships, webportal), using an isolated SQLite test database.

Coverage includes coordinator-only account creation, rejection of public registration, sign-in for provisioned intern/supervisor accounts, portal-created account sign-in, attendance/review/progress/report workflows, and both demo seed commands. The roster test verifies 10 interns per supervisor and no duplicate records on repeat runs. Existing application data was not migrated or reseeded.

## Flutter

```
cd project-3-internship-ojt\mobile
flutter analyze
flutter test
```

Result: **13 widget tests passed**, including coordinator account guidance at 320 px and 390 px widths alongside the existing responsive dashboard tests. Analyze reports five informational findings in `config.dart` and `attendance_screen.dart`; there are no errors or warnings, but the default analyzer command exits with code 1 for these findings.

## Release APK

Built via `.\scripts\build-apk.ps1` after aligning Android Gradle Plugin with the working Project 5 toolchain (AGP 8.11.1 / Gradle 8.14).

Output: `mobile/build/app/outputs/flutter-apk/app-release.apk`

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

Built successfully with `flutter build apk --release --no-pub --dart-define=API_BASE_URL=https://unadjustably-unwadable-nikia.ngrok-free.dev/api`.

Version: **1.0.1+2**, package `com.example.ojt_monitor`, size **50,615,513 bytes**. The build includes the existing Project 3 ngrok header, trusted-origin configuration, and navigation layout adjustments. The 13 Flutter tests also passed in the merged main working tree with those adjustments.

Output: `mobile/build/app/outputs/flutter-apk/app-release.apk`, copied to `releases/project-3-ojt-monitor-release.apk`. APK metadata, archive integrity, embedded API target, coordinator guidance, and the release-copy SHA-256 were checked. The APK was not installed or tested on a physical phone during this run.

SHA-256: `f3915b3c85e5eb7883fee67b142e6a8711fbd6809ec3b9a7875dd3e67e07e5a4`

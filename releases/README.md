# Release APKs

Installable Android release builds for faculty demonstration.

| File | Project | Default API target used at build time |
| --- | --- | --- |
| `project-3-ojt-monitor-release.apk` | Internship / OJT Monitor | `http://10.0.2.2:8000/api` (Android emulator) |
| `project-5-document-request-release.apk` | Document Request | `http://10.0.2.2:8000` (Android emulator) |

## Rebuild for a physical phone or ngrok

Project 3:

```powershell
cd project-3-internship-ojt
.\scripts\build-apk.ps1 -ApiBaseUrl "http://YOUR_LAN_IP:8100/api"
```

Project 5:

```powershell
cd project-5-document-request
.\scripts\build-apk.ps1 -ApiBaseUrl "http://YOUR_LAN_IP:8000"
```

Copy the new APK from each project's `build/app/outputs/flutter-apk/app-release.apk` into this folder if you want the submission copies updated.

## Notes

- Emulator host for the laptop backend is `10.0.2.2`.
- Physical phone: use the laptop LAN IP or an ngrok HTTPS URL, and add that host to `DJANGO_ALLOWED_HOSTS`.
- APKs are tracked under `releases/` only. Build-folder APKs remain git-ignored.

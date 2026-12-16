# Release APKs

Installable Android release builds for faculty demonstration.

| File | Project | Default API target used at build time |
| --- | --- | --- |
| `project-3-ojt-monitor-release.apk` | Internship / OJT Monitor 1.0.1+2 | `https://project-3-internship-ojt.vercel.app/api` (live Vercel server; no laptop needed) |
| `project-5-document-request-release.apk` | Document Request | `https://project-5-document-request.vercel.app` (live Vercel server; no laptop needed) |

## Rebuild

Both projects build against their Vercel server by default: run `.\scripts\build-apk.ps1` in each project folder.

The sign-in page of each website links to its APK here, so keep these file names.

## Rebuild for a local backend (physical phone or ngrok)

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

- Project 3 accounts are created by coordinators/admins in the web portal's **Accounts** page. The mobile app directs new users to their coordinator.
- For a Project 3 build against a local backend, start its Django backend on port 8100 and point the ngrok tunnel at that port. The same tunnel must target the matching backend when switching between projects.
- Emulator host for the laptop backend is `10.0.2.2`.
- Physical phone: use the laptop LAN IP or an ngrok HTTPS URL, and add that host to `DJANGO_ALLOWED_HOSTS`.
- APKs are tracked under `releases/` only. Build-folder APKs remain git-ignored.

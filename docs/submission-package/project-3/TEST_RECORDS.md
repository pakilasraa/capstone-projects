# Project 3 — Test Records

## Automated backend tests

```powershell
cd project-3-internship-ojt\backend
.\.venv\Scripts\Activate.ps1
python manage.py test
```

Result: **19 tests OK** (accounts, internships, webportal).

Coverage includes:

- Login / me / register
- Attendance time-in / time-out and approve / reject
- Duplicate time-in prevention
- Hours calculation from time stamps
- Accomplishment attachment validation
- Evaluation score bounds
- Progress, missing-submissions, attendance, and evaluation reports
- Coordinator portal organization / placement / reports access

## Flutter checks

```powershell
cd project-3-internship-ojt\mobile
flutter analyze
flutter test
```

Widget tests passed. Analyze reported informational lint notes only (no errors).

## Integration / authorization evidence

| Check | Result |
| --- | --- |
| Unauthenticated placements | HTTP 401 |
| Intern cannot review attendance | HTTP 403 |
| Intern cannot post to another placement | HTTP 403 |
| Disallowed accomplishment file type | HTTP 400 |
| Coordinator progress / missing reports | HTTP 200 |

## End-to-end script evidence

See `DEMONSTRATION_RECORD.md` — 24/24 checks passed for the mobile API path through the database and coordinator web portal.

# Project 3 — Test Records

## Automated backend tests

```powershell
cd project-3-internship-ojt\backend
.\.venv\Scripts\Activate.ps1
python manage.py test
```

Result on 2026-12-12: **26 tests OK** (accounts, internships, webportal), using an isolated SQLite test database.

Coverage includes:

- Login / me / coordinator-only account provisioning; public signup rejected
- Provisioned intern/supervisor sign-in and portal-created intern sign-in
- Original `seed_demo --interns 0` compatibility and repeatable `seed_roster` (10 interns per supervisor)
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

Result: **13 widget tests passed**, covering coordinator account guidance at narrow phone widths and the responsive dashboard. Analyze reports five informational findings and no errors or warnings; it exits with code 1 because of those informational findings.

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

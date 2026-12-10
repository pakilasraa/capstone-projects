# Project 5 — Test Records

## Automated backend tests

```powershell
cd project-5-document-request\backend
..\.venv\Scripts\python.exe manage.py test
```

Result (PostgreSQL test database): **54 tests OK**.

Coverage includes:

- Registration always creates student role
- Token login / logout / me
- Role permissions on catalog, requests, assignment, release
- Unique `DR-YYYY-#####` request numbers
- Attachment type/size validation
- Mandatory-file completeness before for_processing
- Authorized workflow transitions and rejection with reason
- Release record creation
- Notifications and mark-as-read
- Staff reports endpoint (`/api/reports/requests/`)
- Office web login and processing screens

## Flutter checks

```powershell
cd project-5-document-request\flutter_app
flutter analyze
flutter test
```

Widget tests and live API test cover login/session and request display against a running backend.

## Integration / authorization evidence

| Check | Result |
| --- | --- |
| Student cannot assign staff | HTTP 403 |
| Unauthenticated request list | HTTP 401 |
| Disallowed attachment type (`.exe`) | HTTP 400 |
| Skip workflow to released | HTTP 400 |
| Staff reports readable by records/admin | HTTP 200 |

## End-to-end script evidence

See `DEMONSTRATION_RECORD.md` — 25/25 checks passed for Flutter-equivalent API path through PostgreSQL and the Django office site.

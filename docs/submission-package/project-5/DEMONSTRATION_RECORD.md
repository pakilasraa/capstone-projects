# Project 5 — Demonstration Record

Mandatory path: **Flutter → DRF → PostgreSQL → Django office web → Flutter refresh**.

## Sample accounts used

| Role | Username | Password |
| --- | --- | --- |
| Student | `ana.cruz` | `Request-pass-123` |
| Admin | `admin.demo` | `Request-pass-123` |
| Records | `records.maria` | `Request-pass-123` |

## Representative live transaction

1. Student created request `DR-2026-00131` for COE with purpose and mandatory attachments.
2. Admin assigned the request to `records.maria`.
3. Records staff advanced:
   - submitted → under_verification
   - under_verification → for_processing
   - for_processing → ready_for_release
4. Records staff recorded release (recipient `Ana Cruz`, delivery `pickup`, Window 2 instructions).
5. Student API detail returned status `released` with workflow events and notifications.
6. Office web request page showed the same request number and Released status.

Negative checks during the same run:

- `.exe` upload rejected
- student assign blocked (403)
- skip to released blocked (400)
- unauthenticated list blocked (401)

Automated E2E result: **25 passed / 0 failed**.

## Faculty live demo script

Use `docs/demo-cheat-sheet.md` (Project 5 section). Prefer creating a **new** request live so the transaction is visible end-to-end on demo day.

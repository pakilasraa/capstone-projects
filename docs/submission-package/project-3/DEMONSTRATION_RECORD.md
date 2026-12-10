# Project 3 — Demonstration Record

Mandatory path: **Flutter → DRF → database → Django web portal → Flutter refresh**.

## Sample accounts used

| Role | Username | Password |
| --- | --- | --- |
| Intern | `intern` | `Intern@12345` |
| Supervisor / Coordinator review | `coordinator` | `Coord@12345` |

## Representative live transaction

1. Intern timed in with GPS (`14.599500`, `120.984200`) and timed out.
2. Complete attendance for a prior weekday was recorded (08:00–16:30 → **8.50 hours**, pending).
3. Intern submitted an accomplishment with PDF attachment for that date.
4. Coordinator approved attendance and accomplishment.
5. Placement validated hours increased by exactly **8.50** (example: 34.0 → 42.5).
6. Intern received review notification.
7. Coordinator web placement page showed the same validated hours; Reports page loaded.

Negative checks during the same run:

- `.exe` accomplishment rejected
- intern review blocked (403)
- unauthenticated placements blocked (401)

Automated E2E result: **24 passed / 0 failed**.

## Faculty live demo script

Use `docs/demo-cheat-sheet.md` (Project 3 section). Prefer a live time-in / time-out + supervisor approval on demo day.

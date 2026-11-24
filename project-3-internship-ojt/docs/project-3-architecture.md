# Project 3 — System architecture

## Stack

| Layer | Technology |
|-------|------------|
| Mobile | Flutter (intern + company supervisor) |
| API | Django REST Framework + JWT (`simplejwt`) |
| Coordinator web | Django templates (Valex-based portal) |
| Database | PostgreSQL (production/demo); SQLite optional for local-only |

## Runtime flow

```
Flutter app ──HTTPS/HTTP──► DRF (/api/...) ──► PostgreSQL
                                 ▲
Coordinator browser ──► Django web portal (/) ──┘
```

Mandatory demo path: **Flutter → API → PostgreSQL → Django web → Flutter refresh**.

## Django apps

| App | Responsibility |
|-----|----------------|
| `accounts` | Users, roles, register/login/refresh/me |
| `internships` | Orgs, sites, placements, attendance, accomplishments, evaluations, notifications, reports |
| `webportal` | Coordinator/supervisor browser UI over the same models |

## Roles

| Role | Mobile | Web |
|------|--------|-----|
| Intern | Attendance, accomplishments, progress, notifications | Limited portal views |
| Company supervisor | Review queues, evaluations | Review queues |
| Coordinator / admin | Blocked (use web) | Orgs/sites, placements, reports, queues |

## Key APIs

- Auth: `/api/auth/login/`, `/api/auth/refresh/`, `/api/auth/me/`
- Attendance: `/api/attendance/time-in/`, `…/time-out/`, `…/review/`
- Accomplishments: `/api/accomplishments/` (+ multipart attachment)
- Reports: `/api/reports/progress/`, `missing-submissions/`, `attendance/`, `evaluations/`
- OpenAPI: `/api/docs/`

## Attendance hours

Only **approved** attendance rows contribute to `Placement.validated_hours`. Rejected rows do not count.

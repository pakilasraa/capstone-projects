# API Reference (summary)

Base URL: `/api/`  
Auth: JWT Bearer token from `POST /api/auth/login/`  
Interactive docs: `/api/docs/`

## Auth

| Method | Path | Access | Description |
|--------|------|--------|-------------|
| POST | `/auth/register/` | Coordinator/admin | Create an intern/supervisor account |
| POST | `/auth/login/` | Public | Obtain JWT + user payload |
| POST | `/auth/refresh/` | Public | Refresh access token |
| GET/PATCH | `/auth/me/` | Auth | Current profile |
| GET | `/users/` | Auth | Role-scoped user list |

## Internship domain

| Method | Path | Access | Description |
|--------|------|--------|-------------|
| CRUD | `/organizations/` | Coord write | Partner companies |
| CRUD | `/sites/` | Coord write | Company sites |
| CRUD | `/supervisor-assignments/` | Coord | Supervisor mapping |
| CRUD | `/placements/` | Coord write | Internship assignments |
| CRUD | `/attendance/` | Role-scoped | Attendance records |
| POST | `/attendance/time-in/` | Intern | Start today with GPS |
| POST | `/attendance/{id}/time-out/` | Intern | End shift |
| POST | `/attendance/{id}/review/` | Supervisor/Coord | Approve/reject |
| CRUD | `/accomplishments/` | Role-scoped | Daily reports + files |
| POST | `/accomplishments/{id}/review/` | Supervisor/Coord | Approve/reject |
| CRUD | `/evaluations/` | Supervisor/Coord create | Performance evaluation |
| GET | `/notifications/` | Owner | In-app notifications |
| GET | `/dashboard/` | Auth | Summary counters |
| GET | `/reports/progress/` | Auth | Hours/progress matrix |
| GET | `/reports/missing-submissions/` | Auth | Weekday dates missing attendance and/or accomplishment |
| GET | `/reports/attendance/` | Auth | Attendance status totals per placement |
| GET | `/reports/evaluations/` | Auth | Evaluation completion / ratings |

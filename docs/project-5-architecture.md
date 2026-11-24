# Project 5 — Architecture and database design

Student Document Request, Processing, and Release Management System.

## System context

```mermaid
flowchart LR
  StudentApp[Flutter student / staff app]
  OfficeWeb[Django records office site]
  API[Django REST Framework]
  DB[(PostgreSQL)]
  StudentApp -->|Token auth HTTPS| API
  OfficeWeb -->|Session auth| DjangoORM[Django ORM]
  API --> DjangoORM
  DjangoORM --> DB
```

## Request workflow

```mermaid
stateDiagram-v2
  [*] --> submitted
  submitted --> under_verification
  under_verification --> for_processing: mandatory files present
  under_verification --> rejected: reason required
  for_processing --> ready_for_release
  ready_for_release --> released: release record required
  rejected --> [*]
  released --> [*]
```

## Core entities

```mermaid
erDiagram
  User ||--o| StudentProfile : has
  User ||--o{ DocumentRequest : submits
  User ||--o{ DocumentRequest : assigned_to
  DocumentType ||--o{ DocumentRequirement : lists
  DocumentType ||--o{ DocumentRequest : requested_as
  DocumentRequest ||--o{ RequestAttachment : includes
  DocumentRequest ||--o{ WorkflowEvent : history
  DocumentRequest ||--o| ReleaseRecord : release
  User ||--o{ Notification : receives
```

## API map

| Area | Path |
| --- | --- |
| Auth | `/api/auth/register/`, `/api/auth/login/`, `/api/auth/logout/` |
| Catalog | `/api/catalog/` |
| Requests | `/api/requests/` |
| Reports | `/api/reports/requests/` |
| Notifications | `/api/notifications/` |
| OpenAPI | `/api/docs/` |

Interactive schema: start the backend and open `/api/docs/`.

## Deployment package

See `project-5-document-request/deploy/README.md` for Docker Compose and APK build steps.

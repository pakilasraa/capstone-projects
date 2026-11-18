# Project 5 data dictionary

Database: PostgreSQL `docrequest_db`.

The system stores document **requests**. It does not store official grades, transcripts, or enrollment records.

```mermaid
erDiagram
    User ||--o| StudentProfile : has
    User ||--o{ DocumentRequest : submits
    User ||--o{ DocumentRequest : "assigned to"
    DocumentType ||--o{ DocumentRequirement : lists
    DocumentType ||--o{ DocumentRequest : "requested as"
    DocumentRequest ||--o{ RequestAttachment : includes
    DocumentRequest ||--o{ WorkflowEvent : records
    DocumentRequest ||--o| ReleaseRecord : releases
    DocumentRequest ||--o{ Notification : notifies
    User ||--o{ Notification : receives
```

`RequestNumberSequence` is a one-row-per-year counter. It has no foreign key. It exists so two students cannot receive the same request number.

## accounts_user

Extends Django's user. Primary key: `id`.

| Field | Type | Notes |
| --- | --- | --- |
| username | varchar, unique | Login name |
| password | varchar | Stored as a hash |
| email, first_name, last_name | varchar | |
| role | varchar | `student`, `records_personnel`, or `administrator` |
| is_active, is_staff, is_superuser | boolean | Django account flags |

## accounts_studentprofile

| Field | Type | Notes |
| --- | --- | --- |
| user_id | foreign key, unique | One profile per student |
| student_number | varchar, unique | |
| program | varchar | |
| year_level | varchar | Example: `3rd Year` |
| contact_number | varchar | |

## catalog_documenttype

| Field | Type | Notes |
| --- | --- | --- |
| code | varchar, unique | Stored in uppercase, such as `COE` |
| name | varchar | |
| description | text | Optional |
| guidelines | text | Shown to the student before they request |
| is_active | boolean | Inactive types cannot be requested |

## catalog_documentrequirement

| Field | Type | Notes |
| --- | --- | --- |
| document_type_id | foreign key | Deleted when the document type is deleted |
| description | varchar | |
| is_mandatory | boolean | |
| sort_order | smallint | Display order |

## docrequests_documentrequest

| Field | Type | Notes |
| --- | --- | --- |
| request_number | varchar, unique | `DR-YYYY-#####`, assigned on save |
| student_id | foreign key | Protected from deletion |
| document_type_id | foreign key | Protected from deletion |
| copies | smallint | At least 1 |
| purpose | text | |
| status | varchar | See the workflow below |
| rejection_reason | text | Required when status is `rejected` |
| assigned_to_id | foreign key, nullable | Records staff member |
| submitted_at, updated_at | timestamp | |

Allowed status changes:

- Submitted → Under Verification
- Under Verification → For Processing, or Rejected
- For Processing → Ready for Release
- Ready for Release → Released, after a release record exists
- Released and Rejected stop the request

An administrator can update any open request. A records staff member can update only a request assigned to them. A student cannot change the status.

## docrequests_requestattachment

| Field | Type | Notes |
| --- | --- | --- |
| request_id | foreign key | |
| file | file path | PDF, Word, JPEG, or PNG, up to 5 MB |
| original_name | varchar | |
| uploaded_by_id | foreign key | |
| uploaded_at | timestamp | |

## docrequests_workflowevent

| Field | Type | Notes |
| --- | --- | --- |
| request_id | foreign key | |
| actor_id | foreign key | Who did it |
| action | varchar | `submitted`, `status_changed`, or `assigned` |
| from_status, to_status | varchar | |
| notes | text | Rejection reason is also copied here |
| created_at | timestamp | |

## docrequests_releaserecord

One row per released request.

| Field | Type | Notes |
| --- | --- | --- |
| request_id | foreign key, unique | |
| released_at | timestamp | |
| recipient_name | varchar | |
| delivery_method | varchar | `pickup` or `authorized_representative` |
| released_by_id | foreign key | |
| instructions | text | Optional directions for the student |
| notes | text | Optional |

## notifications_notification

| Field | Type | Notes |
| --- | --- | --- |
| recipient_id | foreign key | |
| request_id | foreign key, nullable | |
| kind | varchar | `status_change`, `release_available`, or `assignment` |
| title, message | text | |
| is_read | boolean | |
| created_at | timestamp | |

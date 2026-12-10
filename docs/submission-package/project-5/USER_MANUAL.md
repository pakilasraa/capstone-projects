# Project 5 — User Manual

## Student (Flutter)

1. Open the app and sign in, or create a student account.
2. Open **Catalog** to read document types, requirements, and guidelines.
3. Tap **New Request**, choose a document type, enter copies and purpose, then submit.
4. Upload required supporting files (PDF / Word / JPEG / PNG, max 5 MB).
5. Track status and history on the request detail screen.
6. Open **Notifications** when staff assigns, updates, rejects, or releases a request.
7. After release, read pickup / delivery instructions on the request detail screen.

## Records personnel (Office web or Flutter)

1. Sign in with a records account (`records.maria` / `Request-pass-123`).
2. Open an assigned request.
3. Move status one step at a time:
   - Submitted → Under Verification
   - Under Verification → For Processing **or** Rejected (reason required)
   - For Processing → Ready for Release
   - Ready for Release → Released (recipient name + delivery method)
4. The system blocks skipped steps and blocks accept-for-processing when mandatory files are missing.

## Administrator (Office web)

1. Sign in as `admin.demo`.
2. **People** — create staff/student accounts, activate/deactivate users.
3. **Catalog** — manage document types and requirements.
4. **Requests** — assign staff to submitted requests.
5. **Dashboard** — view pending queues, volume, completion, and turnaround.

## Important limits

- The system tracks requests. It does **not** generate official TOR / COE / COG files.
- Students use Flutter. Students are blocked from the office website.

# Project 5 deployment guide

This repository deploys the Django API and records-office website to Vercel. Production uses PostgreSQL on Neon and private Vercel Blob storage. The Flutter application is a separate client that calls the deployed API.

## Deploy the backend to Vercel

1. Import the Git repository as a Vercel project.
2. Set **Root Directory** to `project-5-document-request/backend` (relative to the repository root). This is the directory containing `vercel.json`, `manage.py`, and `requirements.txt`.
3. Connect a Neon PostgreSQL database to the Vercel project. Use the connection string provided by Neon/Vercel in `DATABASE_URL`. The application defaults PostgreSQL SSL to `require` and disables persistent connections for serverless requests.
4. Create a Vercel Blob store and connect it to this same project. Vercel supplies `BLOB_READ_WRITE_TOKEN`; the backend uses private access and serves files through short-lived signed Django URLs.
5. Add the environment variables below for **Production**, and add them to Preview if preview deployments need a separate database and Blob store.
6. Deploy. Vercel detects the Python application from this backend root and uses the existing `vercel.json` from the selected backend root.

Do not set `POSTGRES_*` for production when using `DATABASE_URL`; those values are the local-development fallback. Do not make the Blob store public. If `BLOB_READ_WRITE_TOKEN` is missing, Django falls back to local disk storage, which is not persistent across Vercel Function invocations.

### Required and optional environment variables

| Variable | Required | Purpose |
| --- | --- | --- |
| `DJANGO_SECRET_KEY` | Yes | Long random secret used for Django signing and session security. Use a different value for each environment. |
| `DATABASE_URL` | Yes in production | Neon PostgreSQL connection URL. Prefer the pooled/serverless connection URL for Vercel. Include `sslmode=require` or rely on the backend's default. |
| `BLOB_READ_WRITE_TOKEN` | Yes for persistent production uploads | Token for the connected private Vercel Blob store. Vercel normally injects this when the store is connected. |
| `DJANGO_DEBUG` | Recommended: `False` | Keep debug pages disabled in production. |
| `DJANGO_ALLOWED_HOSTS` | Usually optional | Comma-separated hostnames for custom domains. Vercel's `VERCEL_URL`, `VERCEL_BRANCH_URL`, and `VERCEL_PROJECT_PRODUCTION_URL` are added automatically when present. |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Only for additional origins | Comma-separated full origins including scheme, for example `https://records.example.edu`. Vercel origins are derived from the Vercel host variables. |

Keep secrets in Vercel Environment Variables, not in Git or Flutter build arguments. Neon credentials and `BLOB_READ_WRITE_TOKEN` must never be shipped in the app.

## Neon database setup

Use the `DATABASE_URL` from the Neon project or Vercel Neon integration. A pooled connection string is appropriate for the serverless Vercel runtime. The backend reads the database name, username, password, hostname, and optional `sslmode` from this URL; SSL defaults to `require`. `CONN_MAX_AGE` is set to zero for serverless connections.

After the first deployment, review the Vercel function logs for database connection and migration errors. Apply migrations as part of the project's deployment/release process using the same production database URL; do not point a local migration command at production unless that is the deliberate release procedure.

## Private Blob storage

Connect a Blob store to the Vercel project and confirm `BLOB_READ_WRITE_TOKEN` is available to the Production environment. The Django storage backend writes with private access. Attachment responses contain signed links served by Django, and authorization is checked before file contents are streamed from Blob. Do not replace these links with public Blob URLs or expose the token to Flutter.

The application limits supporting uploads to 4 MiB to stay under Vercel Function request-body limits. Verify uploads and downloads with an authenticated test account after deployment; successful deployment alone does not verify Blob credentials or file access.

## Flutter API configuration

The app's production default is `https://project-5-document-request.vercel.app`. A build can use another API origin without a source change:

```powershell
cd project-5-document-request/flutter_app
flutter pub get
flutter build apk --release --dart-define=API_BASE_URL=https://project-5-document-request.vercel.app
```

Use the same `--dart-define=API_BASE_URL=...` option with `flutter run` for a non-default API. The app also allows a user-entered API address and saves it with the session. On startup, a previously saved known ngrok tunnel URL is migrated to the build's `API_BASE_URL`, if supplied, or otherwise to the Vercel production URL. The saved authentication token and user are retained. Other saved custom API addresses are preserved.

For local development, use `http://10.0.2.2:8000` from an Android emulator, `http://127.0.0.1:8000` from Flutter Web on the development computer, or the computer's LAN address from a physical phone. These local addresses are not production endpoints.

## Production deployment verification

After a deployment, use this checklist with the deployed URL:

1. Confirm the Vercel deployment is **Ready** and inspect function/build logs for startup, environment-variable, and database errors.
2. Open `https://<deployment-host>/api/health/` and confirm it returns HTTP 200 with the API health response.
3. Open `/api/docs/` and the records-office sign-in page to confirm API routing and static assets load.
4. Sign in with a non-production test account, create a request, attach a small supported file, and confirm it appears in the request detail.
5. Open the attachment while authenticated and verify access is denied to an unrelated account and the signed link expires as configured.
6. Check the Vercel Blob store for the private object and review function logs for storage errors.
7. Install or run the Flutter build configured for the same API URL; verify sign-in, session restoration, request listing, and a supporting-file upload.

These are deployment checks to perform after release; they are not evidence that the live Vercel deployment has been tested by this repository change.

## Local development

The backend requires PostgreSQL. From the `project-5-document-request` directory:

```powershell
Copy-Item backend/.env.example backend/.env
# Set DJANGO_SECRET_KEY and the local POSTGRES_* values in backend/.env.
docker compose -f deploy/docker-compose.yml up --build
```

The Compose setup starts PostgreSQL and Django at `http://127.0.0.1:8000`. Without `BLOB_READ_WRITE_TOKEN`, local uploads use `backend/media/`. For an existing local PostgreSQL installation, configure `backend/.env` with `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, and `POSTGRES_PORT` instead.

In another PowerShell window, run backend checks and migrations from `project-5-document-request/backend`:

```powershell
..\.venv\Scripts\Activate.ps1
python manage.py check
python manage.py migrate
python manage.py runserver
```

Then run the Flutter checks and app from `project-5-document-request/flutter_app`:

```powershell
flutter pub get
flutter analyze
flutter test test/widget_test.dart test/session_test.dart
flutter run -d chrome --dart-define=API_BASE_URL=http://127.0.0.1:8000
```

The Android emulator address is `http://10.0.2.2:8000`; a physical phone needs the computer's LAN address and a Django allowed-host entry. Do not use an ngrok URL for the current production deployment.

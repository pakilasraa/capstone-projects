# Project 3 deployment package

## Vercel + Neon (live)

- Portal and API: https://project-3-internship-ojt.vercel.app/ (docs at `/api/docs/`)
- Vercel project `project-3-internship-ojt`, region `sin1`, connected to the GitHub
  repo with Root Directory `project-3-internship-ojt/backend`: pushes deploy
  automatically (production from the production branch, previews from others)
- Manual deploys use the repo-level link (`vercel link --repo` at the repo root);
  the root `.vercelignore` limits uploads to the two backends
- Database: Neon `ojt-monitor-db` (free plan, `sin1`), which sets `DATABASE_URL`
- Attachments: private Vercel Blob store `ojt-monitor-files`, which sets
  `BLOB_READ_WRITE_TOKEN`. Files are served through `/media/<name>` with signed
  links that expire after an hour. Uploads are capped at 4 MB (Vercel limit).
- `DJANGO_SECRET_KEY` is set in Vercel (Production and Preview). Debug is off on Vercel.

Deploy and run migrations (Vercel does not run them):

```powershell
cd backend
vercel deploy --prod
vercel env pull .env.local   # then set DATABASE_URL from it in your shell
python manage.py migrate
python manage.py seed_roster  # demo accounts, safe to re-run
```

The mobile app and `scripts/build-apk.ps1` use the Vercel API by default;
pass `API_BASE_URL` / `-ApiBaseUrl` to point at a local server.

## Full stack (Postgres + Django)

From `project-3-internship-ojt/`:

```powershell
docker compose up --build
```

- API / coordinator portal: http://127.0.0.1:8000/
- API docs: http://127.0.0.1:8000/api/docs/

Seed demo users (optional, after containers are up):

```powershell
docker compose exec web python manage.py seed_demo
```

## Flutter release APK

```powershell
cd mobile
flutter pub get
flutter build apk --release   # add --dart-define=API_BASE_URL=http://10.0.2.2:8000/api for a local server
```

APK: `mobile/build/app/outputs/flutter-apk/app-release.apk`

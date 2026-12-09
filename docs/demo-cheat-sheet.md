# Demo Cheat Sheet (1 page)

**Goal:** Flutter → API → PostgreSQL → Django web → Flutter refresh

---

## Project 5 — Document Request

**Pitch:** Students request docs on Flutter; records staff process/release on Django. Tracking only — no official record generation.

| Role | Username | Password | App |
|------|----------|----------|-----|
| Student | `ana.cruz` | `Request-pass-123` | Flutter |
| Records | `records.maria` | `Request-pass-123` | Web |
| Admin | `admin.demo` | `Request-pass-123` | Web |

**Flow:** Submitted → Under Verification → For Processing → Ready for Release → Released  
*(Reject only from Under Verification)*

**Click order**
1. Flutter student → New Request (COE) → upload files → submit → note `DR-YYYY-#####`
2. Web admin → Assign to `records.maria`
3. Web records → step status one-by-one → Release (recipient + pickup)
4. Flutter student → refresh → Released + notification + instructions
5. Optional: show dashboard / blocked skip / blocked bad file

**Server:** `runserver 0.0.0.0:8000` · Web `http://127.0.0.1:8000/` · Docs `/api/docs/`

---

## Project 3 — Internship / OJT

**Pitch:** Interns log attendance (GPS) + accomplishments; supervisor validates; coordinator reports on web. Hours count only when approved.

| Role | Username | Password | App |
|------|----------|----------|-----|
| Intern | `intern` | `Intern@12345` | Flutter |
| Supervisor | `supervisor` | `Super@12345` | Flutter |
| Coordinator | `coordinator` | `Coord@12345` | Web only |

**Click order**
1. Flutter intern → Time In (allow GPS) → Time Out → submit accomplishment + file
2. Progress tab → note validated / remaining hours
3. Flutter supervisor → approve attendance + accomplishment
4. Flutter intern → refresh Progress + Notifications
5. Web coordinator → Placements / Reports (progress + missing weekdays)
6. Optional: supervisor evaluation scores 1–5

**Server:** `runserver 0.0.0.0:8100` (if P5 uses 8000) · Web `http://127.0.0.1:8100/` · Docs `/api/docs/`

---

## Quick answers

| Question | Answer |
|----------|--------|
| Separate systems? | Yes — separate DB, users, APIs |
| Secure? | Server-side roles; invalid files blocked; secure token storage |
| GPS proof? | Supportive only; supervisor still validates |
| P5 out of scope? | No generation of official TOR/COE |
| Unique request #? | DB transaction + yearly sequence |

## If it breaks

| Issue | Fix |
|-------|-----|
| No connect | Server on? Wi-Fi / ngrok / API URL / ALLOWED_HOSTS |
| Bad login | Use table above; re-run `seed_demo` |
| Already timed in | Time out, or approve existing record |
| UI freeze | `/api/docs/` + web still shows the row |

**Talk while clicking. Always say: “saved in PostgreSQL.”**

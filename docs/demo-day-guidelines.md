# Demo Day Guidelines (Project 3 + Project 5)

Study this tonight. Goal: show one complete transaction per system:
**Flutter → API → PostgreSQL → Django web → Flutter refresh**.

---

## 1. Ano ang kailangan mong maipaliwanag (both projects)

Pag tinanong “ano ba ang system ninyo?”, sagutin:

1. **Problem** — ano ang hirap ngayon (manual requests / OJT monitoring).
2. **Roles** — sino gumagamit ng mobile, sino sa web.
3. **Main flow** — status steps o attendance → review → hours.
4. **Stack** — Django + DRF + PostgreSQL + Flutter.
5. **Proof** — live data, hindi hardcoded screens.

Kung tinanong tungkol sa architecture:
- Flutter = mobile client
- DRF = API + auth + role checks
- Django templates = office / coordinator web
- PostgreSQL = permanent storage
- Parehong web at mobile gumagamit ng **parehong database rules**

---

## 2. Project 5 — Document Request (study first)

### One-sentence pitch
Students submit document requests on Flutter; records staff verify/process/release on Django; the system tracks status, files, assignment, notifications, and release — **hindi** ito gumagawa ng official TOR/COE files.

### Roles
| Role | Where | What to show |
|------|-------|--------------|
| Student | Flutter | Submit request + attachments, track status, notifications, release instructions |
| Records personnel | Web (or Flutter assigned queue) | Verify → process → ready → release; can reject |
| Administrator | Web | Assign staff, catalog, people, dashboard/reports |

### Status flow (memorize)
`Submitted → Under Verification → For Processing → Ready for Release → Released`  
Branch: `Under Verification → Rejected` (with reason)  
Cannot skip steps. Mandatory files required before accept for processing.

### Demo accounts (seed)
Password for seeded users: `Request-pass-123`

| Role | Username |
|------|----------|
| Admin | `admin.demo` / `office` |
| Records | `records.maria` / `records` |
| Student | `ana.cruz` / `juan.delacruz` |

### Happy-path script (5–7 minutes)
1. **Flutter (student)** — login as `ana.cruz` → New Request (COE) → upload required files → submit.
2. Point to request number format: `DR-YYYY-#####`.
3. **Web (admin)** — login → open request → **Assign** to `records.maria`.
4. **Web (records)** — login → move one step at a time to Ready for Release → **Release** (recipient + pickup).
5. **Flutter (student)** — refresh → status Released + notification + pickup instructions.
6. **Optional proof** — try skip status or release without files → system blocks (shows server rules).
7. **Dashboard** — show pending / volume / turnaround numbers.

### Keywords to say
unique request number · role permissions · workflow history · attachment validation · release record · turnaround report

---

## 3. Project 3 — Internship / OJT

### One-sentence pitch
Interns log attendance (with GPS) and daily accomplishments on Flutter; supervisors validate; coordinators manage placements and reports on Django; hours count only when attendance is **approved**.

### Roles
| Role | Where | What to show |
|------|-------|--------------|
| Intern | Flutter | Time in/out + GPS, accomplishment + file, progress hours, notifications |
| Company supervisor | Flutter | Approve/reject attendance & accomplishments; submit evaluation |
| Coordinator / Admin | Django web only | Orgs, placements, queues, reports (mobile blocks them) |

### Demo accounts (seed)
| Role | Username | Password |
|------|----------|----------|
| Admin | `admin` | `Admin@12345` |
| Coordinator | `coordinator` | `Coord@12345` |
| Supervisor | `supervisor` | `Super@12345` |
| Intern | `intern` | `Intern@12345` |

### Happy-path script (5–7 minutes)
1. **Flutter (intern)** — login → Time In (allow location) → Time Out → submit accomplishment with PDF/JPG.
2. Show Progress: validated hours vs remaining (before approval, new hours not yet counted / or still pending).
3. **Flutter (supervisor)** — login → approve attendance + accomplishment.
4. **Flutter (intern)** — refresh Progress → validated hours increased; open Notifications.
5. **Web (coordinator)** — login → Placements / Attendance queue / Reports (progress + missing weekday submissions).
6. **Optional** — supervisor submits evaluation scores 1–5.

### Keywords to say
placement · GPS supportive only · approved hours only · missing weekday submissions · supervisor evaluation · role-gated mobile vs web

---

## 4. Common Q&A (memorize short answers)

**Q: Bakit separate projects?**  
A: Separate databases, users, and APIs. Walang shared login/data.

**Q: Secure ba?**  
A: Server-side auth + role checks. Students/interns cannot do staff actions. Invalid files rejected. Tokens/JWT stored securely on mobile.

**Q: Offline ba?**  
A: Hindi required for these two projects. Needs network to API.

**Q: Saan naka-host?**  
A: Demo backend on this machine (LAN / ngrok). Docker Compose available. Source on GitHub.

**Q: Ano ang out of scope (Project 5)?**  
A: Generating/editing official academic records. Tracking requests only.

**Q: GPS proof ba ng attendance (Project 3)?**  
A: Supportive data only, not conclusive proof. Supervisor still validates.

**Q: Paano unique ang request number (Project 5)?**  
A: Allocated in a DB transaction with a yearly sequence so concurrent submits don’t collide.

---

## 5. Tonight checklist (before sleep)

- [ ] Seed both backends (`seed_demo`) and test-login every demo account.
- [ ] Open both web portals in Chrome tabs (logged out, ready to login live).
- [ ] Flutter ready: either phone APK or Chrome/emulator with correct API URL.
- [ ] If phone: same Wi-Fi as laptop, or ngrok URL set + `ALLOWED_HOSTS` updated.
- [ ] One PDF ready on phone for upload (school ID / accomplishment).
- [ ] Print or keep this sheet + account passwords offline.
- [ ] Decide who speaks: one narrator + one clicker, or split by project.

### Start commands (Windows)

**Project 5**
```powershell
cd "c:\Users\HP\Documents\MOBILE APPDEV\project-5-document-request"
.\.venv\Scripts\Activate.ps1
cd backend
python manage.py runserver 0.0.0.0:8000
```
Office: `http://127.0.0.1:8000/`  
API docs: `http://127.0.0.1:8000/api/docs/`

**Project 3** (use another port if P5 is already on 8000)
```powershell
cd "c:\Users\HP\Documents\MOBILE APPDEV\project-3-internship-ojt\backend"
python manage.py runserver 0.0.0.0:8100
```
Portal: `http://127.0.0.1:8100/`  
API docs: `http://127.0.0.1:8100/api/docs/`

---

## 6. If something breaks during demo

| Problem | Quick fix |
|---------|-----------|
| Flutter cannot connect | Check server running; phone Wi-Fi; API URL; `ALLOWED_HOSTS` |
| Wrong password | Re-run `seed_demo` or use listed seed accounts |
| No GPS | Still time-in; say GPS is optional supportive data |
| Already timed in today (P3) | Time-out first, or show existing pending record + approve it |
| Request already released (P5) | Create a fresh request live |
| Charts empty | Run `seed_demo` before demo |
| Coordinator on mobile (P3) | Expected block — switch to web portal |

Fallback proof if UI freezes: open `/api/docs/`, login via Swagger/Postman-style call, then show same row in Django web.

---

## 7. Suggested demo order (15–20 min total)

1. Intro + stack (1 min)
2. **Project 5** full path (7 min)
3. **Project 3** full path (7 min)
4. Docs/Git mention: architecture, ERD, data dictionary, use cases, API docs (2 min)
5. Q&A

Keep talking while clicking. Always say what just got saved in PostgreSQL.

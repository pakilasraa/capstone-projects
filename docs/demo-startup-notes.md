# Demo startup notes (i-on / switch projects)

Isang ngrok URL lang:
`https://unadjustably-unwadable-nikia.ngrok-free.dev`

---

## A. Kapag Project 5 (Document Request)

### 1. Start Django (Terminal 1)
```powershell
cd "c:\Users\HP\Documents\MOBILE APPDEV\project-5-document-request"
.\.venv\Scripts\Activate.ps1
cd backend
python manage.py runserver 0.0.0.0:8000
```

### 2. Start ngrok (Terminal 2)
```powershell
ngrok http 8000
```
Dapat: `https://unadjustably-unwadable-nikia.ngrok-free.dev` → `localhost:8000`

### 3. Check `.env`
Sa `project-5-document-request/backend/.env`, may:
```env
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1,10.0.2.2,unadjustably-unwadable-nikia.ngrok-free.dev
```
Kung kaka-edit lang, i-restart ang Django.

### 4. Phone APK
I-install: `releases/project-5-document-request-release.apk`

(o `project-5-document-request/flutter_app/build/app/outputs/flutter-apk/app-release.apk`)

### 5. Login
| Role | Username | Password |
|------|----------|----------|
| Student | `ana.cruz` | `Request-pass-123` |
| Records | `records.maria` | `Request-pass-123` |
| Admin (web) | `admin.demo` | `Request-pass-123` |

Office web: `https://unadjustably-unwadable-nikia.ngrok-free.dev/`

---

## B. Kapag Project 3 (OJT / Internship)

Updated para sa Project 3 APK **1.0.1+2**. Pareho pa rin ang startup commands: Django sa port **8100**, tapos `ngrok http 8100`.

### 1. Stop ang dating ngrok
Sa ngrok terminal: `Ctrl+C`

(Free plan = isa lang. Kung P5 pa ang naka-on, stop muna.)

### 2. Start Django (Terminal 1)
```powershell
cd "c:\Users\HP\Documents\MOBILE APPDEV\project-3-internship-ojt\backend"
.\.venv\Scripts\Activate.ps1
python manage.py runserver 0.0.0.0:8100
```

### 3. Start ngrok (Terminal 2)
```powershell
ngrok http 8100
```
Dapat: same URL → `localhost:8100`

Ang API target na nasa bagong APK ay:
`https://unadjustably-unwadable-nikia.ngrok-free.dev/api`
Panatilihing bukas ang dalawang terminal habang ginagamit ang app.

### 4. Check `.env`
Sa `project-3-internship-ojt/backend/.env`, may:
```env
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1,10.0.2.2,unadjustably-unwadable-nikia.ngrok-free.dev
```

Kung binago ang `.env` o may lumang Django process na tumatakbo bago ang update, i-restart ang Django sa Terminal 1.

### 5. Phone APK
I-install/update sa phone ang bagong **1.0.1+2**: `releases/project-3-ojt-monitor-release.apk`

(o `project-3-internship-ojt/mobile/build/app/outputs/flutter-apk/app-release.apk`)

Na-build na ito para sa ngrok URL sa itaas; hindi kailangang mag-build ulit kada open kung pareho pa rin ang URL.

### 6. Login
| Role | Username | Password |
|------|----------|----------|
| Intern | `intern` | `Intern@12345` |
| Supervisor | `supervisor` | `Super@12345` |
| Coordinator (web only) | `coordinator` | `Coord@12345` |

Portal: `https://unadjustably-unwadable-nikia.ngrok-free.dev/`

### 7. Bagong account workflow

- Wala nang mobile self-signup. Sa login screen, makikita ang gabay na kontakin ang internship coordinator.
- Coordinator/admin: mag-login sa web portal → **Accounts** → **Add account** para gumawa ng intern/supervisor login.
- Pagkatapos, sa **Placements** i-assign ang intern, organization, at supervisor; ibigay ang login credentials sa user.
- Hindi kailangang mag-migrate o mag-seed ulit para sa build na ito o kada regular startup. Hindi binago o ni-reseed ng update ang existing application database.

---

## C. Quick switch (P5 ↔ P3)

1. `Ctrl+C` sa ngrok
2. Palitan / simulan ang tamang Django port (`8000` o `8100`)
3. `ngrok http 8000` **o** `ngrok http 8100`
4. Buksan ang **tamang APK** sa phone (P5 APK ≠ P3 APK)

---

## D. Kapag “Server unavailable”

1. Tumatakbo ba ang Django?
2. Tumatakbo ba ang ngrok? (huwag isara)
3. Tamang port ba ang ngrok? (8000 = P5, 8100 = P3)
4. Tamang APK ba ang naka-install?
5. May internet ba ang phone?
6. Kung nagbago ang ngrok URL: i-update `.env` + rebuild APK

---

## E. Demo order tip

1. Ipakita muna ang **isang project** hanggang tapos (Flutter → web)
2. Pagkatapos, switch ngrok + APK para sa pangalawang project
3. Huwag sabayin ang dalawang APK expecting parehong backend — isa lang ang tunnel

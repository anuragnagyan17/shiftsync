# ShiftSync

**Automated staff rostering, leave management, attendance tracking, and workforce reporting for clinics, shops, cafes, and small businesses.**

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Django](https://img.shields.io/badge/Django-5.2-092E20?logo=django&logoColor=white)](https://www.djangoproject.com/)
[![DRF](https://img.shields.io/badge/Django%20REST%20Framework-3.18-A30000)](https://www.django-rest-framework.org/)
[![React](https://img.shields.io/badge/React-19.3-61DAFB?logo=react&logoColor=black)](https://react.dev/)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind%20CSS-4.3-06B6D4?logo=tailwindcss&logoColor=white)](https://tailwindcss.com/)
[![Vite](https://img.shields.io/badge/Vite-8.4-646CFF?logo=vite&logoColor=white)](https://vite.dev/)
[![OR-Tools](https://img.shields.io/badge/OR--Tools-CP--SAT-4285F4?logo=google&logoColor=white)](https://developers.google.com/optimization)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-psycopg%203-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED?logo=docker&logoColor=white)](https://www.docker.com/)

---

## Live Demo & Screenshots

- **Live Demo:** `[ADD LIVE DEMO LINK]`
- **Dashboard & Weekly Roster:** `[ADD SCREENSHOT]`
- **Attendance & Live Notifications:** `[ADD SCREENSHOT]`
- **Workforce Reports & Pay Estimates:** `[ADD SCREENSHOT]`

---

## Key Features

- **Constraint-Based Auto-Rostering:** Generates weekly staff schedules using Google OR-Tools CP-SAT optimization (with a greedy baseline fallback), enforcing approved leave, 11-hour rest gaps, and weekly hour limits.
- **Interactive Weekly Calendar:** Drag-and-drop, swap, or release shift assignments in real time with client-side conflict previews and transactional server-side validation (`/api/roster/calendar/`).
- **Multi-Tenant Organizations & Role-Based Access Control:** Session-authenticated workspaces with `X-Organization-ID` header enforcement and granular roles (Owner, Administrator, Manager, HR, Employee), plus one-time invitation codes.
- **Leave Request Workflow:** Employees submit leave requests; managers and HR approve or reject them with automatic warnings when an employee is already assigned to overlapping shifts.
- **Attendance Tracking & Live Notifications:** Employees clock in and out (`/api/attendance/clock/`); the server prevents duplicate open entries, flags punches outside scheduled shifts as **unscheduled**, splits sessions at the Monday 00:00 IST boundary, and streams live notifications via Server-Sent Events (`/api/notifications/stream/`).
- **Workforce Reports & Browser-Side Pay Estimates:** Aggregates assigned vs. completed hours (`/api/reports/`) and computes weekly gross pay and overtime estimates in the browser with CSV and print/PDF export.
- **Schedule Auditing (Insights):** Independently re-checks every assignment against role eligibility, leave, rest gaps, weekly hours, and staffing levels to surface manual-edit violations.

---

## Tech Stack

| Layer | Technologies |
|---|---|
| **Frontend** | React 19, Vite 8, Tailwind CSS 4, Radix UI (`@radix-ui/react-slot`), `lucide-react`, `clsx`, `tailwind-merge`, `class-variance-authority` |
| **Backend** | Python 3.12, Django 5.2, Django REST Framework 3.18, Uvicorn (ASGI), Gunicorn, WhiteNoise |
| **Optimization** | Google OR-Tools 9.15 (CP-SAT), NumPy, Pandas |
| **Database** | PostgreSQL (`psycopg` 3) in production; SQLite for local development |
| **Auth & Security** | Django session authentication, CSRF protection, organization-scoped membership permissions |
| **Deployment** | Multi-stage `Dockerfile` (Node 24 asset build + Python 3.12 runtime), `python-dotenv` |

---

## Architecture Overview

ShiftSync is a single-service monolith where Django serves both the REST API (`/api/...`), server-rendered web routes, and the compiled React SPA bundle (`frontend/src/` built into `backend/apps/static/dashboard/`).

```text
Browser (React 19 + Tailwind CSS 4)
  │
  ├──► Django Web Views & Template Tag (workspace JSON + CSRF + Session)
  │
  └──► Django REST Framework (/api/*)
         ├── scheduling/   ──► OR-Tools CP-SAT & Greedy Roster Generator
         ├── attendance/   ──► Clock In/Out + IST Weekly Timesheet Engine
         ├── leave/        ──► Leave Requests & Approval/Conflict Checks
         ├── notifications/──► Persistent Inbox + In-Memory SSE Stream
         ├── reports/      ──► Workforce Hours & CSV/Pay Aggregation
         └── organizations/──► Multi-Tenant Workspaces & Role Permissions
                │
                ▼
         PostgreSQL / SQLite
```

---

## Installation & Setup

### Prerequisites
- Python 3.12+
- Node.js 24+ and `npm`

### 1. Clone & Install Dependencies
```sh
git clone <your-repo-url>
cd ShiftSync

# Backend
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt

# Frontend
npm ci --prefix frontend
npm run build --prefix frontend
```

### 2. Environment Configuration
Copy `.env.example` to `.env` and adjust values as needed (leave `DB_NAME` unset when `DEBUG=true` to use local SQLite):
```sh
cp .env.example .env
```

### 3. Database & Initial Bootstrap
```sh
python backend/manage.py migrate
python backend/manage.py createsuperuser --username localowner
python backend/manage.py bootstrap_owner localowner --organization 1
python backend/manage.py seed_demo   # Optional: seeds demo data for local dev only
python backend/manage.py collectstatic --noinput
```

### 4. Run the Server
```sh
python -m uvicorn --app-dir backend config.asgi:application --host 127.0.0.1 --port 8000 --workers 1 --lifespan off
```
Open `http://127.0.0.1:8000/dashboard/` in your browser.

### 5. Development & Tests
```sh
# Watch frontend changes
npm run watch --prefix frontend

# Run tests
npm test --prefix frontend
(cd backend && python manage.py test)
```

---

## API Documentation

All `/api/` endpoints use Django session authentication (with CSRF token and `X-Organization-ID` header for workspace-scoped mutations).

| Method | Endpoint | Description | Auth Required |
|---|---|---|---|
| `GET`, `POST` | `/api/roster/calendar/` | Fetch weekly calendar board (`204` if unchanged) or apply drag/swap/release edits | Yes (Manager+) |
| `GET` | `/api/shifts/` | List shifts for the active organization | Yes (Manager+) |
| `GET` | `/api/my-shifts/` | List shifts assigned to the current user | Yes |
| `POST` | `/api/roster/generate/` | Generate weekly roster (Greedy or OR-Tools CP-SAT) | Yes (Manager+) |
| `POST` | `/api/roster/benchmark/` | Compare Greedy vs. CP-SAT schedules without saving | Yes (Manager+) |
| `GET`, `POST` | `/api/leave-requests/` | List leave requests or submit a new leave request | Yes |
| `POST` | `/api/leave-requests/<id>/approve/` | Approve a leave request | Yes (Manager/HR) |
| `POST` | `/api/leave-requests/<id>/reject/` | Reject a leave request | Yes (Manager/HR) |
| `GET`, `POST` | `/api/attendance/clock/` | Get current clock status or clock in / clock out | Yes |
| `GET` | `/api/attendance/timesheet/` | View or export weekly attendance timesheets | Yes |
| `GET` | `/api/notifications/` | Fetch latest 50 notifications | Yes |
| `GET` | `/api/notifications/stream/` | Live Server-Sent Events (SSE) notification stream | Yes |
| `GET` | `/api/reports/` | Workforce assigned vs. completed hours report | Yes (Manager/HR) |

---

## Folder Structure

```text
ShiftSync/
├── Dockerfile                  # Multi-stage build (Node 24 + Python 3.12)
├── .env.example                # Environment variable template
├── backend/
│   ├── manage.py
│   ├── requirements.txt
│   ├── config/                 # Django settings, ASGI/WSGI, root URLs
│   └── apps/
│       ├── analytics/          # Schedule insights & rule auditing
│       ├── attendance/         # Clock in/out & IST timesheet splitting
│       ├── authentication/     # Sign-in & session pages
│       ├── dashboard/          # Manager/employee dashboard selectors
│       ├── employees/          # Employee & job title models
│       ├── leave/              # Leave requests & approval workflow
│       ├── notifications/      # Inbox & SSE live stream
│       ├── organizations/      # Multi-tenant workspaces & invitations
│       ├── reports/            # Workforce hours & reporting API
│       ├── scheduling/         # Calendar API & OR-Tools CP-SAT solver
│       └── shared/             # Decorators & week utilities
└── frontend/
    ├── package.json
    ├── vite.config.js
    └── src/
        ├── App.jsx
        ├── components/         # Feature modules (attendance, leave, scheduling, etc.)
        ├── layouts/            # App shell & navigation frame
        ├── routes/             # Page routing map
        └── shared/             # UI primitives, services, and utilities
```

---

## Technical Decisions & Challenges Solved

1. **Optimistic Concurrency & Swap Validation on the Calendar:** Calendar edits (`/api/roster/calendar/`) pass a board `revision` token. Stale saves return `409 Conflict` with a fresh board, and shift swaps validate both employees (leave, role eligibility, 11-hour rest, weekly limits) inside a database transaction before committing.
2. **Bounded CP-SAT Optimization with Greedy Warm-Start:** The OR-Tools CP-SAT solver runs in-process with a 2-second search budget and a 6,000-variable cap, seeded with a greedy baseline hint so it always returns a valid schedule even under tight resource limits.
3. **IST Monday-Midnight Session Splitting:** Attendance sessions spanning across Monday 00:00 IST are split at the week boundary so weekly hours and overtime calculations remain accurate across ISO weeks.

---

## Roadmap

- [ ] Add GitHub Actions CI/CD pipeline for automated Django & Node test runs
- [ ] Replace in-memory SSE notification delivery with Redis/broker pub-sub for multi-worker scaling
- [ ] Add email/webhook delivery for shift changes and leave approvals
- [ ] Persist organization-level pay rate configurations on the backend

---

## License & Contact

- **License:** `[ADD LICENSE, e.g. MIT]`
- **GitHub:** `[ADD GITHUB URL]`
- **LinkedIn:** `[ADD LINKEDIN URL]`
- **Email:** `[ADD EMAIL]`

# ShiftSync: Smart Staff Roster, Leave & Attendance Planner

## What the Project Does

ShiftSync is a full-stack web application (Django + React) and REST API designed for clinics, shops, cafes, and small businesses to manage weekly staff scheduling, leave requests, and attendance tracking.

Small businesses often coordinate shifts over WhatsApp or spreadsheets, leading to double-bookings, forgotten leave, and unfair distribution of night or weekend shifts. ShiftSync solves this by:

- **Automated & Fair Rostering:** Generates weekly staff schedules using a greedy baseline and Google OR-Tools CP-SAT optimization while respecting approved leave, 11-hour rest gaps, and weekly hour limits.
- **Interactive Weekly Calendar:** Allows managers to drag-and-drop, swap, or release shift assignments with real-time conflict validation.
- **Leave Management:** Employees submit leave requests from their own view, and managers/HR approve or reject them with automatic warnings if an employee is already assigned to a shift.
- **Attendance & Live Notifications:** Tracks employee clock-in/clock-out sessions, flags unscheduled punches, and delivers live notifications for attendance, schedule changes, and leave activity.
- **Workforce Reports & Pay Estimates:** Summarizes weekly assigned vs. completed hours and provides browser-side gross pay estimates (with overtime rules) and CSV/PDF exports.
- **Multi-Organization & Role-Based Access:** Supports isolated workspaces with distinct roles (Owner, Administrator, Manager, HR, and Employee).

---

## How Attendance Works (Theoretical Explanation)

ShiftSync's attendance system connects scheduled shifts with actual worked hours through a structured, server-validated workflow:

1. **Clock-In & Clock-Out Recording**
   - Employees clock in and out from the **My Shifts** or **Attendance** pages.
   - The server records timestamps and enforces a single active session per employee, preventing duplicate open clock-in entries.

2. **Shift Matching & Unscheduled Punches**
   - When an employee clocks in, the system checks whether the punch corresponds to an assigned shift.
   - Punches made outside of a matching scheduled shift are automatically labeled as **unscheduled**, ensuring managers have visibility into unplanned or extra work.

3. **Time Zone & Weekly Boundary Handling**
   - All weekly attendance totals are computed in **India Standard Time (IST)**.
   - If a work session spans across the **Monday midnight** boundary, the system splits the session at Monday 00:00 IST so that hours are accurately attributed to their respective ISO weeks.

4. **Review, Notifications & Exports**
   - Open (unclosed) attendance entries are flagged so managers can review them before finalizing weekly totals or payroll estimates.
   - A live notification bell (persisted in the database, showing the latest 50 events) alerts managers and staff to attendance punches, schedule updates, and leave decisions.
   - Employees can review and export their own hours, while Owners, Administrators, Managers, and HR can filter and export weekly team timesheets as CSV.

---

## Project Execution Process

### Prerequisites
- **Python 3.12+**
- **Node.js 24+** (with `npm`)

### 1. Clone & Set Up Environment
Run the following commands from the project root directory (containing `backend/` and `frontend/`):

```sh
# Create and activate a Python virtual environment
python3.12 -m venv .venv
source .venv/bin/activate

# Install backend dependencies
python -m pip install -r backend/requirements.txt

# Install frontend dependencies and build the React bundle
npm ci --prefix frontend
npm run build --prefix frontend
```

### 2. Database & Initial Setup
Leave `DB_NAME` unset in `.env` to use local SQLite:

```sh
# Apply database migrations
python backend/manage.py migrate

# Create an owner account and bootstrap the default organization
python backend/manage.py createsuperuser --username localowner
python backend/manage.py bootstrap_owner localowner --organization 1

# (Optional) Seed demo data for a fresh local development database
python backend/manage.py seed_demo

# Collect static files for serving
python backend/manage.py collectstatic --noinput
```

### 3. Run the Application
Start the ASGI server with Uvicorn (single worker for in-memory live notifications):

```sh
python -m uvicorn --app-dir backend config.asgi:application --host 127.0.0.1 --port 8000 --workers 1 --lifespan off
```

Open `http://127.0.0.1:8000/dashboard/` in your browser and sign in with your owner account.

### 4. Development & Testing
- **Frontend watch mode** (auto-rebuilds on changes):
  ```sh
  npm run watch --prefix frontend
  ```
- **Run tests**:
  ```sh
  npm test --prefix frontend
  (cd backend && python manage.py test)
  ```

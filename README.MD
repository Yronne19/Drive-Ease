# DriveEase

DriveEase is a role-based car rental management system for Tagum City, Davao del Norte. It provides a Flet desktop client and a FastAPI/SQLAlchemy backend for fleet browsing, reservations, payments, rental handovers, returns, maintenance, account management, receipts, and public booking tracking.

| Component | Technology |
|---|---|
| Desktop frontend | Python, Flet 1.1.4, HTTPX |
| REST backend | FastAPI, Uvicorn, Pydantic |
| Database | MySQL/MariaDB through SQLAlchemy 2 async + aiomysql |
| Local development database | Laragon |
| Authentication | PBKDF2 password hashing and signed bearer tokens |

Repository: <https://github.com/Yronne19/Drive-Ease>

## Features

### Customer
- Browse and search the fleet with date-aware availability.
- Create reservations for one or more units.
- Select pickup and drop-off times, add-ons, and driver information.
- Track personal reservations and transactions.
- Pay through a demo GCash or credit-card flow, or record a cash payment at the desk.
- View itemized receipts and public reservation status.
- Change profile details, password, and profile picture.

### Staff
- View the operations overview and reservation checklist.
- Create, update, confirm, and cancel reservations.
- Perform vehicle check-out and return/settlement.
- Record payments and view the payment ledger.
- Monitor fleet availability and maintenance.
- Manage customer accounts and reset customer passwords.

### Admin
- Access all staff operations.
- Create, edit, and remove cars and car gallery images.
- Manage the complete customer, staff, and admin account list.
- View dashboard, fleet, transaction, and rental history reports.
- Create and update maintenance records.

## Project Structure

```text
Drive-Ease/
├── backend/
│   ├── app/
│   │   ├── core/          # Settings, JWT/security, and logging
│   │   ├── database/      # Async engine and schema helpers
│   │   ├── models/        # SQLAlchemy models
│   │   ├── routes/        # FastAPI route modules
│   │   ├── schemas/       # Pydantic request/response models
│   │   ├── service/       # Reservation, payment, car, user, and maintenance logic
│   │   └── main.py        # FastAPI application entry point
│   ├── database/          # Laragon setup, reset, seed, and SQL reference
│   ├── storage/           # Seeded car photographs
│   ├── uploads/           # Uploaded profile and vehicle images
│   ├── tests/             # Transactional backend tests
│   └── requirements.txt
├── frontend/
│   ├── app.py             # Flet application shell and role routing
│   ├── main.py            # Frontend entry point
│   ├── assets/            # Icons, images, and theme styles
│   ├── components/        # Reusable UI components and dialogs
│   ├── pages/             # Landing, auth, and role dashboards
│   ├── services/          # HTTP API client
│   ├── utils/             # Formatting, validation, and calculations
│   └── requirements.txt
└── README.MD
```

## Prerequisites

- Windows 10 or later
- Python 3.11 or later recommended
- Git
- Laragon with MySQL/MariaDB
- PowerShell

Confirm Python and Git:

```powershell
python --version
git --version
```

## 1. Clone the Project

```powershell
git clone https://github.com/Yronne19/Drive-Ease.git
cd Drive-Ease
code .
```

## 2. Start and Configure MySQL

1. Open Laragon.
2. Click **Start All**.
3. Open the Laragon database tool or run `backend\database\laragon_setup.sql`.

The SQL creates the `drive_ease` database with UTF-8 MB4 support. The backend can also create the database automatically if the configured MySQL account has permission.

## 3. Configure the Backend

The backend reads `backend\.env`. URL-encode special characters in passwords (`@` becomes `%40`, for example).

Example `backend\.env`:

```env
APP_NAME="Drive Ease Car Rental Management"
DATABASE_URL=mysql+pymysql://root:<password>@127.0.0.1:3306/drive_ease?charset=utf8mb4
SECRET_KEY=<long-random-secret>
ACCESS_TOKEN_EXPIRE_MINUTES=1440
CORS_ORIGINS=http://127.0.0.1:8550,http://localhost:8550
LOG_LEVEL=INFO
LOG_DIR=logs
```

For a Laragon installation with no MySQL root password, use:

```text
DATABASE_URL=mysql+pymysql://root:@127.0.0.1:3306/drive_ease?charset=utf8mb4
```

Before deployment, replace `SECRET_KEY` with a unique random value.

## 4. Install and Run the Backend

Open PowerShell in the repository root:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

The API starts at:

- API: <http://127.0.0.1:8000>
- Interactive docs: <http://127.0.0.1:8000/docs>
- ReDoc: <http://127.0.0.1:8000/redoc>
- OpenAPI JSON: <http://127.0.0.1:8000/openapi.json>

Startup creates missing tables and runs schema migrations automatically. The API serves `backend\storage` at `/storage` and `backend\uploads` at `/uploads`.

### Reset and Seed the Database

Use this for a clean local database. It drops every existing table and recreates seed data:

```powershell
cd backend
.\.venv\Scripts\python.exe database\reset_db.py
```

The reset script creates five accounts, the seeded fleet, and two rental add-ons. It does not seed reservations, payments, or maintenance records.

## 5. Install and Run the Frontend

Open a second PowerShell terminal at the repository root:

```powershell
cd frontend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python main.py
```

The frontend connects to `http://127.0.0.1:8000` by default. To use another API address:

```powershell
$env:API_BASE_URL="http://127.0.0.1:8000"
python main.py
```

## Seed Accounts

These accounts are for local development only.

| Role | Email | Password |
|---|---|---|
| Admin | `admin@driveease.ph` | `Admin@DriveEase2026` |
| Admin | `admin2@driveease.ph` | `DriveEaseAdmin!2026` |
| Staff | `staff@driveease.ph` | `Staff@DriveEase2026` |
| Staff | `staff2@driveease.ph` | `DriveEaseStaff!2026` |
| Customer | `customer@driveease.ph` | `Customer@2026` |

Keep these credentials out of production databases. Change or remove seed accounts before deployment.

## Core API Routes

| Area | Routes |
|---|---|
| Authentication | `POST /auth/register`, `POST /auth/login`, `GET /auth/me`, `POST /auth/change-password` |
| Dashboard | `GET /dashboard/overview` |
| Cars | `GET /cars`, `GET /cars/{id}`, `POST/PUT/DELETE /cars`, image upload routes |
| Reservations | `GET/POST /reservations`, `PUT/DELETE /reservations/{id}`, checkout, return, receipt, and public tracking |
| Payments | `GET/POST /payments`, `GET /payments/summary`, `POST /payments/online` |
| Users | `GET/POST /users`, `GET/PUT/DELETE /users/{id}`, password reset, profile picture upload |
| Maintenance | `GET/POST /maintenance`, `PUT /maintenance/{id}` |

Send a bearer token to protected endpoints:

```http
Authorization: Bearer <access_token>
```

## Reservation and Pricing Behavior

- DriveEase operates from one pickup and return point: Tagum City, Davao del Norte.
- There are no branch or separate location tables.
- Driver license details belong to each reservation, not the user account.
- Rental quantities are supported.
- Overlapping reservations are rejected.
- Add-ons are calculated per day:
  - Child safety seat: PHP 250/day
  - Additional driver: PHP 350/day
- Reservation totals include 12% VAT.
- Money is represented as integer Philippine pesos in application code and validated through database `DECIMAL(12, 2)` columns.
- Check-out records a security deposit and optional initial payment.
- Return processing supports fuel, damage, and late fees plus settlement/refunds.
- Cancelling a reservation preserves rental history instead of deleting the reservation.
- Online GCash and card payments are static demo payments. They do not charge real money or connect to a payment gateway.

## Database Notes

The SQLAlchemy models cover users, cars, reservations, payments, maintenance records, and add-ons. The repository contains `backend\database\ERD.md` and `backend\database\drive_ease_schema.sql` for the schema diagram and SQL reference.

The backend uses `create_all` plus targeted migration helpers on startup. It is safe to start against an existing compatible Laragon database and removes legacy branch/location and user-license fields when the migration detects them.

## Testing

The backend test suite uses an in-memory SQLite database and tests pricing, overlap prevention, check-out/return settlement, permissions, and account flows.

From `backend`:

```powershell
python -m pip install aiosqlite
python -m unittest discover -s tests -p "test_*.py"
```

The test suite is under `backend\tests\test_transactions.py`.

## Troubleshooting

### `Unknown database` or cannot connect

- Confirm Laragon MySQL is running.
- Confirm `DATABASE_URL` in `backend\.env` has the correct username and password.
- URL-encode password characters such as `@`, `#`, `/`, and `?`.
- Confirm MySQL is listening on `127.0.0.1:3306`.

### Frontend says it cannot connect

- Start the backend before the frontend.
- Open <http://127.0.0.1:8000> or `/docs`.
- Keep `API_BASE_URL` set to the backend URL.
- Restart the frontend after changing environment variables.

### PowerShell blocks virtual environment activation

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

### Missing package errors

Use each component's own virtual environment and requirements file:

```powershell
cd backend
pip install -r requirements.txt

cd ..\frontend
pip install -r requirements.txt
```

### Logs

Backend request logs and unexpected tracebacks are written to `backend\logs\driveease.log` and the console.

## Git Workflow

Do not commit virtual environments, `.env`, database files, local logs, uploads, or credentials.

```powershell
git switch main
git pull origin main
git switch -c feature/your-feature-name

git add <changed-files>
git commit -m "feat: describe the change"
git push -u origin feature/your-feature-name
```

Open a Pull Request against `main` and describe the changed backend, frontend, and database behavior.

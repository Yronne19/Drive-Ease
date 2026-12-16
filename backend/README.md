# DriveEase backend

FastAPI + SQLAlchemy backend for the DriveEase frontend.

## Laragon MySQL setup (local)

The database runs on the local MySQL/MariaDB server in Laragon.

1. Open Laragon and click **Start All** so MySQL is running.
2. Create the database `drive_ease`. Open Laragon **Database** (HeidiSQL) or
   run `database/laragon_setup.sql` as root. It creates:
   `CREATE DATABASE drive_ease CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;`
3. Go to the `backend` folder and open `.env`. Set your Laragon root password
   in `DATABASE_URL` (leave it empty if root has no password):
   `DATABASE_URL=mysql+pymysql://root:@127.0.0.1:3306/drive_ease?charset=utf8mb4`
   If the password has `@` or `#`, URL-encode it (for example `@` becomes `%40`).
4. Install dependencies and start the API:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Tables are created in `drive_ease` on the first run. For a clean start:

```powershell
.\.venv\Scripts\python.exe database\reset_db.py
```

`reset_db.py` drops all tables, recreates them, and seeds the 5 default
accounts, the 23 cars with photos from `backend/storage`, and 2 add-ons.

The backend is fully async (SQLAlchemy async engine + `aiomysql`). Dependencies:
`pip install -r requirements.txt`. Logs are written to `backend/logs/driveease.log`
(and the console): every request, every 4xx response, and full tracebacks for
unexpected errors.

Seed accounts (for local testing only):

| Role | Email | Password |
|---|---|---|
| Admin | `admin@driveease.ph` | ``Admin@DriveEase2026`` |
| Staff | `staff@driveease.ph` | `Staff@DriveEase2026` |
| Customer | `customer@driveease.ph` | `Customer@2026` |

The API documentation is available at `http://127.0.0.1:8000/docs` (run with `uvicorn app.main:app --port 8000`).

`database/laragon_setup.sql` creates the database. `database/drive_ease_schema.sql`
is an optional full schema reference. The backend creates its own tables with
SQLAlchemy on startup, so you only need to create the empty `drive_ease` database.

## Initial API contract

- `POST /auth/register` — create a customer and receive a bearer token.
- `POST /auth/login` — authenticate with email and password.
- `GET /auth/me` — read the signed-in user.
- `POST /auth/change-password` — change the signed-in user's password.
- `GET /dashboard/overview` — overview metrics and upcoming reservations.
- `GET /cars` — public fleet browsing. Supports `search`, `available_only=true`, and date-aware `available_from` plus `available_to` filters.
- `POST/PUT/DELETE /cars` — staff and admin can manage the fleet.
- `POST /cars/{id}/image` — admin only.
- `GET /reservations` — signed-in user's reservations; staff/admin see all.
- `POST /reservations` — create a reservation. The server calculates `total_price` from the selected car and add-ons.
- `PUT/DELETE /reservations/{id}` — update or cancel an owned reservation; staff/admin can manage any reservation. DELETE marks a reservation as `cancelled` so rental history is preserved.
- `GET /users` — staff/admin only; supports `search`, `role`, and `status` filters and `skip`/`limit` pagination. `POST /users` — staff can create customers; admins can create customers, staff, and admins. `GET/PUT /users/{id}` — the signed-in user or staff/admin. `POST /users/{id}/reset-password` — admin, or staff for customer passwords. `DELETE /users/{id}` — admin only; removes accounts with no history and deactivates accounts that have booking or payment records so history is kept.
- `GET/POST /payments` and `GET /payments/summary` — payment ledger.
- `POST /payments/online` — temporary static online payment (`method`: `gcash` or `card`, no real gateway).
- `GET /reservations/{id}/receipt` — itemized receipt data (charges, VAT, payments, balance).
- `GET /reservations/track/{reference}` — public booking status lookup by receipt number.
- `GET/POST/PUT /maintenance` — maintenance logs (list: staff/admin; create/update: admin).

Monetary values are integer Philippine pesos inside the application and API. The SQLAlchemy money type converts them at the database boundary to `DECIMAL(..., 2)` columns, keeping storage/reporting compatible without using floating-point money arithmetic in the system.

Send the token on protected requests:

```http
Authorization: Bearer <access_token>
```

The current database initialization uses SQLAlchemy `create_all` plus the
idempotent `ensure_schema` helper. It works with the local Laragon MySQL setup.

After registering your own account, promote it to staff only when needed for fleet management:

```sql
UPDATE users SET role = 'staff' WHERE email = 'your@email.com';
```

## Single-location schema and reservation license data

DriveEase currently operates from one service location. The active schema does not
include a `branches` table or branch/pick-up/drop-off location columns. Driver's
license numbers are stored on each reservation (`reservations.driver_license_no`)
and are not part of user accounts. On startup, the schema migration removes the
legacy `users.license_number` column and obsolete branch/location schema from an
existing database when present.

# DriveEase backend

FastAPI + SQLAlchemy backend for the DriveEase frontend.

## Laragon / MySQL setup

1. Start **MySQL** in Laragon.
2. Run `database/laragon_setup.sql` in HeidiSQL or phpMyAdmin.
3. Copy `.env.example` to `.env` and update `DATABASE_URL` and `SECRET_KEY`.
4. Install dependencies and start the API:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

To add the three cars used by the current frontend reference, run:

```powershell
python -m database.seed_cars
```

The API documentation is available at `http://127.0.0.1:8000/docs`.

## Initial API contract

- `POST /auth/register` — create a customer and receive a bearer token.
- `POST /auth/login` — authenticate with email and password.
- `GET /auth/me` — read the signed-in user.
- `GET /dashboard/overview` — overview metrics and upcoming reservations.
- `GET /cars` — public fleet browsing. Supports `search`, `available_only=true`, and date-aware `available_from` plus `available_to` filters.
- `POST/PUT/DELETE /cars` — staff/admin only.
- `GET /reservations` — signed-in user's reservations; staff/admin see all.
- `POST /reservations` — create a reservation. The server calculates `total_price` from the selected car and add-ons.

Monetary values are integer Philippine pesos inside the application and API. The SQLAlchemy money type converts them at the database boundary to the existing `DECIMAL(..., 2)` columns, keeping storage/reporting compatible without using floating-point money arithmetic in the system.
- `PUT/DELETE /reservations/{id}` — update or cancel an owned reservation; staff/admin can manage any reservation. DELETE marks a reservation as `cancelled` so rental history is preserved.
- `GET /users` — staff/admin only. `GET/PUT /users/{id}` — the signed-in user or staff/admin. `DELETE /users/{id}` — staff/admin only and deactivates the account instead of removing rental history.

Send the token on protected requests:

```http
Authorization: Bearer <access_token>
```

The current database initialization uses SQLAlchemy `create_all`. It is suitable for this first local setup; a migration tool should be added before changing an existing production schema.

After registering your own account, promote it to staff only when needed for fleet management:

```sql
UPDATE users SET role = 'staff' WHERE email = 'your@email.com';
```

"""Idempotent schema synchronization for local SQLite and MySQL databases."""

from __future__ import annotations

from sqlalchemy import Engine, inspect, text

_MISSING_COLUMNS: dict[str, tuple[tuple[str, str], ...]] = {
    "users": (
        ("preferences", "JSON NULL"),
        ("profile_picture_url", "VARCHAR(500) NULL"),
        ("license_number", "VARCHAR(50) NULL"),
    ),
    "cars": (
        ("status", "VARCHAR(20) NOT NULL DEFAULT 'available'"),
        ("color", "VARCHAR(30) NULL"),
        ("fuel_type", "VARCHAR(20) NOT NULL DEFAULT 'Gasoline'"),
        ("odometer", "INTEGER NOT NULL DEFAULT 0"),
        ("branch_id", "INTEGER NULL"),
    ),
    "reservations": (
        ("pickup_branch_id", "INTEGER NULL"),
        ("dropoff_branch_id", "INTEGER NULL"),
        ("payment_status", "VARCHAR(20) NOT NULL DEFAULT 'unpaid'"),
        ("amount_paid", "DECIMAL(12, 2) NOT NULL DEFAULT 0.00"),
        ("late_fee", "DECIMAL(12, 2) NOT NULL DEFAULT 0.00"),
        ("damage_fee", "DECIMAL(12, 2) NOT NULL DEFAULT 0.00"),
        ("driver_license_no", "VARCHAR(50) NULL"),
        ("odometer_out", "INTEGER NULL"),
        ("odometer_in", "INTEGER NULL"),
        ("fuel_out", "VARCHAR(20) NULL"),
        ("fuel_in", "VARCHAR(20) NULL"),
        ("checked_out_at", "DATETIME NULL"),
        ("returned_at", "DATETIME NULL"),
    ),
    "payments": (
        ("payment_type", "VARCHAR(20) NOT NULL DEFAULT 'rental'"),
        ("notes", "VARCHAR(300) NULL"),
        ("recorded_by_id", "INTEGER NULL"),
    ),
}

_MYSQL_DECIMAL_UPGRADES: tuple[tuple[str, str, str], ...] = (
    ("cars", "price_per_day", "DECIMAL(10, 2) NOT NULL"),
    ("reservations", "total_price", "DECIMAL(12, 2) NOT NULL"),
    ("payments", "amount", "DECIMAL(12, 2) NOT NULL"),
    ("maintenance_records", "cost", "DECIMAL(12, 2) NOT NULL DEFAULT 0.00"),
)


def ensure_schema(engine: Engine) -> None:
    """Add new transactional columns if running against an older existing DB."""
    inspector = inspect(engine)
    existing_tables = set(inspector.get_table_names())
    is_mysql = engine.dialect.name == "mysql"

    with engine.begin() as conn:
        for table, columns in _MISSING_COLUMNS.items():
            if table not in existing_tables:
                continue
            current = {col["name"] for col in inspector.get_columns(table)}
            for col_name, ddl in columns:
                if col_name not in current:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {col_name} {ddl}"))

        # Backfill the new fleet status for older rows that only had is_available.
        if {"cars", "reservations", "maintenance_records"}.issubset(existing_tables):
            conn.execute(text(
                "UPDATE cars SET status = 'maintenance' "
                "WHERE is_available = 0 AND status = 'available' AND EXISTS ("
                "SELECT 1 FROM maintenance_records m WHERE m.car_id = cars.id "
                "AND m.status != 'completed')"
            ))
            conn.execute(text(
                "UPDATE cars SET status = 'rented' "
                "WHERE is_available = 0 AND status = 'available' AND EXISTS ("
                "SELECT 1 FROM reservations r WHERE r.car_id = cars.id "
                "AND r.status = 'on_rent')"
            ))
            conn.execute(text(
                "UPDATE cars SET status = 'unavailable' "
                "WHERE is_available = 0 AND status = 'available'"
            ))

        if is_mysql:
            for table, col_name, ddl in _MYSQL_DECIMAL_UPGRADES:
                if table not in existing_tables:
                    continue
                cols = {col["name"]: col for col in inspector.get_columns(table)}
                col_info = cols.get(col_name)
                if col_info is not None and "DOUBLE" in str(col_info.get("type", "")).upper():
                    conn.execute(text(f"ALTER TABLE {table} MODIFY COLUMN {col_name} {ddl}"))

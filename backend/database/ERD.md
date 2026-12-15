# DriveEase ERD (Real-World Car Rental Management)

This is the improved Entity Relationship Diagram for the DriveEase database.
It keeps the working API tables and adds real rental-company concepts: branches,
add-ons, customer driver's license, and an explicit fleet status.

## Mermaid ERD

```mermaid
erDiagram
    BRANCHES ||--o{ CARS : "houses"
    BRANCHES ||--o{ RESERVATIONS : "pickup branch"
    BRANCHES ||--o{ RESERVATIONS : "dropoff branch"
    USERS ||--o{ RESERVATIONS : "books as customer"
    USERS ||--o{ PAYMENTS : "records payment"
    CARS ||--o{ RESERVATIONS : "rented in"
    CARS ||--o{ MAINTENANCE_RECORDS : "serviced in"
    RESERVATIONS ||--o{ PAYMENTS : "paid by"
    ADDONS }o--o{ RESERVATIONS : "included by addon code"

    USERS {
        int id PK
        string full_name
        string email UK
        string phone
        string license_number
        string password_hash
        enum role "customer | staff | admin"
        bool is_active
        json preferences
        string profile_picture_url
        datetime created_at
    }

    BRANCHES {
        int id PK
        string name UK
        string city
        string address
        string phone
        bool is_active
        datetime created_at
    }

    CARS {
        int id PK
        int branch_id FK
        string brand
        string model
        int year
        string plate_number UK
        decimal price_per_day
        string category
        string transmission
        int seats
        float rating
        string image_url
        string color
        string fuel_type
        int odometer
        enum status "available | rented | maintenance | unavailable"
        bool is_available
        datetime created_at
    }

    ADDONS {
        int id PK
        string code UK
        string name
        decimal daily_price
        bool is_active
        datetime created_at
    }

    RESERVATIONS {
        int id PK
        string reference UK
        int car_id FK
        int customer_id FK
        int pickup_branch_id FK
        int dropoff_branch_id FK
        date start_date
        date end_date
        string pickup_time
        string dropoff_time
        string pickup_location
        string dropoff_location
        decimal total_price
        enum payment_status "unpaid | partial | paid | refunded"
        decimal amount_paid
        decimal late_fee
        decimal damage_fee
        json addons
        string driver_name
        string driver_phone
        string driver_license_no
        int odometer_out
        int odometer_in
        string fuel_out
        string fuel_in
        datetime checked_out_at
        datetime returned_at
        enum status "confirmed | on_rent | completed | cancelled"
        string internal_note
        datetime created_at
    }

    PAYMENTS {
        int id PK
        int reservation_id FK
        int recorded_by_id FK
        decimal amount
        enum method "cash | gcash | maya | bank_transfer | card"
        enum payment_type "rental | deposit | late_fee | damage_fee | refund"
        enum status "pending | paid | failed | refunded"
        string transaction_reference UK
        string notes
        datetime paid_at
        datetime created_at
    }

    MAINTENANCE_RECORDS {
        int id PK
        int car_id FK
        string title
        string description
        decimal cost
        enum status "open | in_progress | completed"
        date started_at
        date completed_at
        datetime created_at
    }
```

## Business rules shown by the ERD

- A **customer** is a `users` row with role `customer`; staff and admin accounts
  can manage operations. Staff can reset customer passwords, but only admins can
  change roles and account status.
- A **branch** keeps a set of cars. A reservation records the pick-up and
  drop-off branch.
- A **car** has one explicit `status`: `available`, `rented`, `maintenance`, or
  `unavailable`. `is_available` stays in sync with this status so maintenance is
  never shown as rented.
- A **reservation** belongs to one customer and one car. Its add-ons store the
  codes of the `addons` table (child seat, additional driver).
- A **payment** always points to a reservation. Staff/admin accounts are stored
  in `recorded_by_id` as the audit trail.
- **Maintenance records** belong to one car. Opening maintenance sets the car to
  `maintenance` and blocks new rentals until it is completed.

## Notes for Laragon MySQL

The backend creates these tables with SQLAlchemy on startup. Existing databases
get the new columns from `ensure_schema` in `app/database/schema_sync.py`.
The full optional schema is in `drive_ease_schema.sql`.

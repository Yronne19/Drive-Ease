# DriveEase ERD (Tagum City, Davao del Norte)

DriveEase is a single-location car rental service. There are **no branches** and
**no separate pick-up/drop-off locations**: every rental is picked up and
returned at the Tagum City pick-up point. The business is transactional:
browse → reserve → pay (cash at desk, or demo online GCash / card) → check out
→ return and settle → receipt.

```mermaid
erDiagram
    USERS ||--o{ RESERVATIONS : "books"
    CARS ||--o{ RESERVATIONS : "rented in"
    CARS ||--o{ MAINTENANCE_RECORDS : "serviced by"
    RESERVATIONS ||--o{ PAYMENTS : "paid by"
    USERS ||--o{ PAYMENTS : "records"

    USERS {
        int id PK
        string full_name
        string username UK
        string email UK
        string phone
        string address
        string password_hash
        string role "customer|staff|admin"
        bool is_active
        string status "active|inactive|suspended"
        json preferences
        string profile_picture_url
        datetime created_at
    }
    CARS {
        int id PK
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
        bool is_available
        string status "available|rented|maintenance|unavailable"
        datetime created_at
    }
    RESERVATIONS {
        int id PK
        int car_id FK
        int customer_id FK
        date start_date
        date end_date
        decimal total_price
        string payment_status "unpaid|partial|paid|refunded"
        decimal amount_paid
        decimal late_fee
        decimal fuel_fee
        decimal damage_fee
        int late_minutes
        string pickup_time
        string dropoff_time
        json addons
        string driver_name
        string driver_phone
        string driver_license_no
        string fuel_out
        string fuel_in
        datetime checked_out_at
        datetime returned_at
        string status "confirmed|on_rent|completed|cancelled"
        string reference UK
        datetime created_at
    }
    PAYMENTS {
        int id PK
        int reservation_id FK
        decimal amount
        string method "cash|gcash|card"
        string payment_type "rental|deposit|late_fee|damage_fee|refund"
        string status
        string transaction_reference UK
        string notes
        int recorded_by_id FK
        datetime paid_at
        datetime created_at
    }
    MAINTENANCE_RECORDS {
        int id PK
        int car_id FK
        string title
        string description
        decimal cost
        string status
        date started_at
        date completed_at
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
```

Notes:
- Driver license details are stored on each reservation, not on the user account.
- `pickup_location` / `dropoff_location` / `branches` were removed. The city is
  a constant in the backend (`SERVICE_CITY = "Tagum City, Davao del Norte"`)
  and is returned as `pickup_city` on reservations, receipts and tracking.
- Money is stored as `DECIMAL(12, 2)` and handled as whole pesos (`int`) in
  Python.
- A refund is a `payments` row with `payment_type = 'refund'`.

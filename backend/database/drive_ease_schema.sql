-- DriveEase schema reference (Tagum City, Davao del Norte).
-- The backend creates these tables automatically on startup.
-- Single location: no branches table and no pickup/dropoff location columns.
-- Driver license numbers are stored per reservation, never in users.
-- For a clean database run: python database/reset_db.py

CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(100) NOT NULL,
    username VARCHAR(50) NULL,
    email VARCHAR(120) NOT NULL,
    phone VARCHAR(30) NULL,
    address VARCHAR(255) NULL,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'customer',
    is_active BOOL NOT NULL DEFAULT 1,
    status VARCHAR(20) NOT NULL DEFAULT 'active',
    preferences JSON NULL,
    profile_picture_url VARCHAR(500) NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_users_email (email),
    UNIQUE KEY uq_users_username (username)
);

CREATE TABLE IF NOT EXISTS cars (
    id INT AUTO_INCREMENT PRIMARY KEY,
    brand VARCHAR(50) NOT NULL,
    model VARCHAR(50) NOT NULL,
    year INT NOT NULL,
    plate_number VARCHAR(20) NOT NULL,
    plate_numbers JSON NULL,
    price_per_day DECIMAL(10, 2) NOT NULL,
    category VARCHAR(30) NOT NULL DEFAULT 'Sedan',
    categories JSON NULL,
    quantity INT NOT NULL DEFAULT 1,
    transmission VARCHAR(30) NOT NULL DEFAULT 'Automatic',
    seats INT NOT NULL DEFAULT 5,
    rating FLOAT NOT NULL DEFAULT 0,
    image_url VARCHAR(500) NULL,
    color VARCHAR(30) NULL,
    fuel_type VARCHAR(20) NOT NULL DEFAULT 'Gasoline',
    is_available BOOL NOT NULL DEFAULT 1,
    status VARCHAR(20) NOT NULL DEFAULT 'available',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_cars_plate (plate_number)
);

CREATE TABLE IF NOT EXISTS addons (
    id INT AUTO_INCREMENT PRIMARY KEY,
    code VARCHAR(50) NOT NULL,
    name VARCHAR(100) NOT NULL,
    daily_price DECIMAL(10, 2) NOT NULL,
    is_active BOOL NOT NULL DEFAULT 1,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_addons_code (code)
);

CREATE TABLE IF NOT EXISTS reservations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    car_id INT NOT NULL,
    customer_id INT NOT NULL,
    quantity INT NOT NULL DEFAULT 1,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    total_price DECIMAL(12, 2) NOT NULL,
    payment_status VARCHAR(20) NOT NULL DEFAULT 'unpaid',
    amount_paid DECIMAL(12, 2) NOT NULL DEFAULT 0,
    late_fee DECIMAL(12, 2) NOT NULL DEFAULT 0,
    fuel_fee DECIMAL(12, 2) NOT NULL DEFAULT 0,
    damage_fee DECIMAL(12, 2) NOT NULL DEFAULT 0,
    late_minutes INT NOT NULL DEFAULT 0,
    pickup_time VARCHAR(20) NULL,
    dropoff_time VARCHAR(20) NULL,
    addons JSON NOT NULL,
    internal_note VARCHAR(500) NULL,
    driver_name VARCHAR(100) NULL,
    driver_phone VARCHAR(30) NULL,
    driver_license_no VARCHAR(50) NULL,
    fuel_out VARCHAR(20) NULL,
    fuel_in VARCHAR(20) NULL,
    checked_out_at DATETIME NULL,
    returned_at DATETIME NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'confirmed',
    reference VARCHAR(30) NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_reservations_reference (reference),
    KEY ix_reservations_car (car_id),
    KEY ix_reservations_customer (customer_id),
    CONSTRAINT fk_reservations_car FOREIGN KEY (car_id) REFERENCES cars(id),
    CONSTRAINT fk_reservations_customer FOREIGN KEY (customer_id) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS payments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    reservation_id INT NOT NULL,
    amount DECIMAL(12, 2) NOT NULL,
    method VARCHAR(30) NOT NULL DEFAULT 'cash',
    payment_type VARCHAR(20) NOT NULL DEFAULT 'rental',
    status VARCHAR(20) NOT NULL DEFAULT 'paid',
    transaction_reference VARCHAR(100) NULL,
    notes VARCHAR(300) NULL,
    recorded_by_id INT NULL,
    paid_at DATETIME NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_payments_reference (transaction_reference),
    CONSTRAINT fk_payments_reservation FOREIGN KEY (reservation_id) REFERENCES reservations(id),
    CONSTRAINT fk_payments_recorded_by FOREIGN KEY (recorded_by_id) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS maintenance_records (
    id INT AUTO_INCREMENT PRIMARY KEY,
    car_id INT NOT NULL,
    title VARCHAR(120) NOT NULL,
    quantity INT NOT NULL DEFAULT 1,
    description VARCHAR(500) NULL,
    cost DECIMAL(12, 2) NOT NULL DEFAULT 0,
    status VARCHAR(20) NOT NULL DEFAULT 'open',
    started_at DATE NULL,
    completed_at DATE NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_maintenance_car FOREIGN KEY (car_id) REFERENCES cars(id)
);

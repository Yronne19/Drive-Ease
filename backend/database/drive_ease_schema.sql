-- DriveEase Car Rental Management
-- MySQL 8 / Laragon schema compatible with the current FastAPI backend.

CREATE DATABASE IF NOT EXISTS drive_ease
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE drive_ease;

CREATE TABLE IF NOT EXISTS users (
    id INT NOT NULL AUTO_INCREMENT,
    full_name VARCHAR(100) NOT NULL,
    email VARCHAR(120) NOT NULL,
    phone VARCHAR(30) NULL,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'customer',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_users_email (email),
    KEY ix_users_role (role),
    CONSTRAINT chk_users_role CHECK (role IN ('customer', 'staff', 'admin'))
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS cars (
    id INT NOT NULL AUTO_INCREMENT,
    brand VARCHAR(50) NOT NULL,
    model VARCHAR(50) NOT NULL,
    year SMALLINT UNSIGNED NOT NULL,
    plate_number VARCHAR(20) NOT NULL,
    price_per_day DOUBLE NOT NULL,
    category VARCHAR(30) NOT NULL DEFAULT 'Sedan',
    transmission VARCHAR(30) NOT NULL DEFAULT 'Automatic',
    seats TINYINT UNSIGNED NOT NULL DEFAULT 5,
    rating DOUBLE NOT NULL DEFAULT 0,
    image_url VARCHAR(500) NULL,
    is_available BOOLEAN NOT NULL DEFAULT TRUE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_cars_plate_number (plate_number),
    KEY ix_cars_available (is_available),
    CONSTRAINT chk_cars_price CHECK (price_per_day > 0),
    CONSTRAINT chk_cars_rating CHECK (rating >= 0 AND rating <= 5),
    CONSTRAINT chk_cars_seats CHECK (seats > 0)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS reservations (
    id INT NOT NULL AUTO_INCREMENT,
    reference VARCHAR(30) NOT NULL,
    car_id INT NOT NULL,
    customer_id INT NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    total_price DOUBLE NOT NULL,
    pickup_location VARCHAR(100) NOT NULL,
    dropoff_location VARCHAR(100) NOT NULL,
    pickup_time VARCHAR(20) NULL,
    dropoff_time VARCHAR(20) NULL,
    addons JSON NOT NULL,
    internal_note VARCHAR(500) NULL,
    driver_name VARCHAR(100) NULL,
    driver_phone VARCHAR(30) NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'confirmed',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_reservations_reference (reference),
    KEY ix_reservations_car_dates (car_id, start_date, end_date),
    KEY ix_reservations_customer (customer_id),
    KEY ix_reservations_status (status),
    CONSTRAINT fk_reservations_car
        FOREIGN KEY (car_id) REFERENCES cars(id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_reservations_customer
        FOREIGN KEY (customer_id) REFERENCES users(id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT chk_reservations_dates CHECK (end_date >= start_date),
    CONSTRAINT chk_reservations_total CHECK (total_price >= 0),
    CONSTRAINT chk_reservations_status CHECK (
        status IN ('confirmed', 'cancelled', 'on_rent', 'completed')
    )
) ENGINE=InnoDB;

-- Optional future tables. They are safe to create now, but the current
-- frontend/backend does not use them yet.

CREATE TABLE IF NOT EXISTS payments (
    id INT NOT NULL AUTO_INCREMENT,
    reservation_id INT NOT NULL,
    amount DOUBLE NOT NULL,
    method VARCHAR(30) NOT NULL DEFAULT 'cash',
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    transaction_reference VARCHAR(100) NULL,
    paid_at DATETIME NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_payments_transaction_reference (transaction_reference),
    KEY ix_payments_reservation (reservation_id),
    CONSTRAINT fk_payments_reservation
        FOREIGN KEY (reservation_id) REFERENCES reservations(id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT chk_payments_amount CHECK (amount >= 0),
    CONSTRAINT chk_payments_status CHECK (status IN ('pending', 'paid', 'failed', 'refunded'))
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS maintenance_records (
    id INT NOT NULL AUTO_INCREMENT,
    car_id INT NOT NULL,
    title VARCHAR(120) NOT NULL,
    description VARCHAR(500) NULL,
    cost DOUBLE NOT NULL DEFAULT 0,
    status VARCHAR(20) NOT NULL DEFAULT 'open',
    started_at DATE NULL,
    completed_at DATE NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY ix_maintenance_car (car_id),
    CONSTRAINT fk_maintenance_car
        FOREIGN KEY (car_id) REFERENCES cars(id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT chk_maintenance_cost CHECK (cost >= 0),
    CONSTRAINT chk_maintenance_status CHECK (status IN ('open', 'in_progress', 'completed'))
) ENGINE=InnoDB;

-- Sample fleet data. INSERT IGNORE keeps this safe to run more than once.
INSERT IGNORE INTO cars
    (brand, model, year, plate_number, price_per_day, category, transmission, seats, rating, image_url, is_available)
VALUES
    ('Toyota', 'Corolla', 2023, 'DRV-TOY-001', 65, 'Sedan', 'Automatic', 5, 4.9, NULL, TRUE),
    ('Honda', 'CR-V', 2022, 'DRV-HON-001', 78, 'SUV', 'Automatic', 5, 4.8, NULL, TRUE),
    ('Hyundai', 'Tucson', 2024, 'DRV-HYU-001', 82, 'SUV', 'Automatic', 5, 5.0, NULL, TRUE);

-- Verify the core tables after execution.
SHOW TABLES;

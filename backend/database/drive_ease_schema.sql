-- DriveEase Car Rental Management (Philippines)
-- MySQL 8 / Laragon schema compatible with the transactional FastAPI backend.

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
    price_per_day DECIMAL(10, 2) NOT NULL,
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
    total_price DECIMAL(12, 2) NOT NULL,
    payment_status VARCHAR(20) NOT NULL DEFAULT 'unpaid',
    amount_paid DECIMAL(12, 2) NOT NULL DEFAULT 0.00,
    late_fee DECIMAL(12, 2) NOT NULL DEFAULT 0.00,
    damage_fee DECIMAL(12, 2) NOT NULL DEFAULT 0.00,
    pickup_location VARCHAR(100) NOT NULL,
    dropoff_location VARCHAR(100) NOT NULL,
    pickup_time VARCHAR(20) NULL,
    dropoff_time VARCHAR(20) NULL,
    addons JSON NOT NULL,
    internal_note VARCHAR(500) NULL,
    driver_name VARCHAR(100) NULL,
    driver_phone VARCHAR(30) NULL,
    driver_license_no VARCHAR(50) NULL,
    odometer_out INT NULL,
    odometer_in INT NULL,
    fuel_out VARCHAR(20) NULL,
    fuel_in VARCHAR(20) NULL,
    checked_out_at DATETIME NULL,
    returned_at DATETIME NULL,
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
    ),
    CONSTRAINT chk_reservations_payment_status CHECK (
        payment_status IN ('unpaid', 'partial', 'paid', 'refunded')
    )
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS payments (
    id INT NOT NULL AUTO_INCREMENT,
    reservation_id INT NOT NULL,
    amount DECIMAL(12, 2) NOT NULL,
    method VARCHAR(30) NOT NULL DEFAULT 'cash',
    payment_type VARCHAR(20) NOT NULL DEFAULT 'rental',
    status VARCHAR(20) NOT NULL DEFAULT 'paid',
    transaction_reference VARCHAR(100) NULL,
    notes VARCHAR(300) NULL,
    recorded_by_id INT NULL,
    paid_at DATETIME NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_payments_transaction_reference (transaction_reference),
    KEY ix_payments_reservation (reservation_id),
    CONSTRAINT fk_payments_reservation
        FOREIGN KEY (reservation_id) REFERENCES reservations(id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_payments_recorded_by
        FOREIGN KEY (recorded_by_id) REFERENCES users(id)
        ON UPDATE CASCADE ON DELETE SET NULL,
    CONSTRAINT chk_payments_amount CHECK (amount > 0),
    CONSTRAINT chk_payments_method CHECK (method IN ('cash', 'gcash', 'maya', 'bank_transfer', 'card')),
    CONSTRAINT chk_payments_type CHECK (payment_type IN ('rental', 'deposit', 'late_fee', 'damage_fee', 'refund')),
    CONSTRAINT chk_payments_status CHECK (status IN ('pending', 'paid', 'failed', 'refunded'))
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS maintenance_records (
    id INT NOT NULL AUTO_INCREMENT,
    car_id INT NOT NULL,
    title VARCHAR(120) NOT NULL,
    description VARCHAR(500) NULL,
    cost DECIMAL(12, 2) NOT NULL DEFAULT 0.00,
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

-- Sample Philippine fleet data (daily rates in PHP).
INSERT IGNORE INTO cars
    (brand, model, year, plate_number, price_per_day, category, transmission, seats, rating, image_url, is_available)
VALUES
    ('Toyota', 'Vios 1.3 XLE', 2024, 'NAA-1024', 2200.00, 'Sedan', 'Automatic', 5, 4.9, NULL, TRUE),
    ('Mitsubishi', 'Xpander GLS', 2024, 'NBB-2048', 3200.00, 'SUV', 'Automatic', 7, 4.8, NULL, TRUE),
    ('Toyota', 'Innova 2.8 E', 2023, 'NCC-3096', 3800.00, 'Van', 'Automatic', 7, 4.9, NULL, TRUE),
    ('Honda', 'CR-V V Turbo', 2024, 'NDD-4112', 4500.00, 'SUV', 'Automatic', 5, 5.0, NULL, TRUE),
    ('Toyota', 'Hiace Commuter', 2023, 'NEE-5120', 5500.00, 'Van', 'Manual', 12, 4.8, NULL, TRUE);

SHOW TABLES;

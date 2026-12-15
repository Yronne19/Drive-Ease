-- DriveEase Car Rental Management (Philippines)
-- MySQL 8 / Laragon schema compatible with the transactional FastAPI backend.

CREATE DATABASE IF NOT EXISTS drive_ease
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE drive_ease;

CREATE TABLE IF NOT EXISTS branches (
    id INT NOT NULL AUTO_INCREMENT,
    name VARCHAR(100) NOT NULL,
    city VARCHAR(80) NOT NULL,
    address VARCHAR(200) NULL,
    phone VARCHAR(30) NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_branches_name (name)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS addons (
    id INT NOT NULL AUTO_INCREMENT,
    code VARCHAR(50) NOT NULL,
    name VARCHAR(100) NOT NULL,
    daily_price DECIMAL(10, 2) NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_addons_code (code),
    CONSTRAINT chk_addons_price CHECK (daily_price >= 0)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS users (
    id INT NOT NULL AUTO_INCREMENT,
    full_name VARCHAR(100) NOT NULL,
    email VARCHAR(120) NOT NULL,
    phone VARCHAR(30) NULL,
    license_number VARCHAR(50) NULL,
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
    color VARCHAR(30) NULL,
    fuel_type VARCHAR(20) NOT NULL DEFAULT 'Gasoline',
    odometer INT NOT NULL DEFAULT 0,
    branch_id INT NULL,
    is_available BOOLEAN NOT NULL DEFAULT TRUE,
    status VARCHAR(20) NOT NULL DEFAULT 'available',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_cars_plate_number (plate_number),
    KEY ix_cars_available (is_available),
    KEY ix_cars_branch (branch_id),
    CONSTRAINT fk_cars_branch
        FOREIGN KEY (branch_id) REFERENCES branches(id)
        ON UPDATE CASCADE ON DELETE SET NULL,
    CONSTRAINT chk_cars_status CHECK (status IN ('available', 'rented', 'maintenance', 'unavailable')),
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
    pickup_branch_id INT NULL,
    dropoff_branch_id INT NULL,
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
    KEY ix_reservations_pickup_branch (pickup_branch_id),
    KEY ix_reservations_dropoff_branch (dropoff_branch_id),
    CONSTRAINT fk_reservations_pickup_branch
        FOREIGN KEY (pickup_branch_id) REFERENCES branches(id)
        ON UPDATE CASCADE ON DELETE SET NULL,
    CONSTRAINT fk_reservations_dropoff_branch
        FOREIGN KEY (dropoff_branch_id) REFERENCES branches(id)
        ON UPDATE CASCADE ON DELETE SET NULL,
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

-- Sample branches and add-ons.
INSERT IGNORE INTO branches (name, city, address, phone) VALUES
    ('Makati CBD Branch', 'Makati', 'Ayala Avenue, Makati City', '(02) 8555-0199'),
    ('NAIA Terminal 3 (Manila)', 'Pasay', 'NAIA Terminal 3, Pasay City', '(02) 8555-0200'),
    ('BGC Taguig Hub', 'Taguig', 'Bonifacio Global City, Taguig', '(02) 8555-0201'),
    ('Quezon City North', 'Quezon City', 'North Avenue, Quezon City', '(02) 8555-0202'),
    ('Cebu Mactan Airport', 'Lapu-Lapu', 'Mactan-Cebu International Airport', '(032) 555-0199');

INSERT IGNORE INTO addons (code, name, daily_price) VALUES
    ('child_seat', 'Child safety seat', 250.00),
    ('additional_driver', 'Additional driver', 350.00);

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

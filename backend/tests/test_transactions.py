"""Automated tests for DriveEase transactional backend workflows."""

from __future__ import annotations

import base64
import datetime
from decimal import Decimal
from pathlib import Path
import unittest

from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401
from app.core.security import hash_password, verify_password
from app.database.base import Base
from app.database.schema_sync import ensure_schema
from app.dependencies import require_admin
from app.models.car import Car
from app.models.payment import Payment
from app.models.reservation import Reservation
from app.models.user import User
from app.routes.auth_routes import change_password
from app.routes.car_routes import upload_car_image
from app.routes.reservation_routes import create_reservation as route_create_reservation
from app.routes.user_routes import create_user as route_create_user
from app.routes.user_routes import update_user as route_update_user
from app.schemas.auth import PasswordChangeRequest
from app.schemas.car import CarImageUpload
from app.schemas.maintenance import MaintenanceCreate, MaintenanceUpdate
from app.schemas.payment import PaymentCreate
from app.schemas.reservation import (
    ReservationCheckout,
    ReservationCreate,
    ReservationReturn,
    ReservationUpdate,
)
from app.schemas.user import AdminUserCreate, UserUpdate
from app.service.car_service import car_service
from app.service.maintenance_service import maintenance_service
from app.service.payment_service import payment_service
from app.service.reservation_service import reservation_service


class TransactionalBackendTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine(
            "sqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(bind=self.engine)
        ensure_schema(self.engine)
        self.SessionLocal = sessionmaker(bind=self.engine, autoflush=False, autocommit=False)
        self.db: Session = self.SessionLocal()

        self.admin = User(
            full_name="Admin User",
            email="admin@driveease.ph",
            phone="09170000001",
            password_hash=hash_password("AdminPass123"),
            role="admin",
            is_active=True,
        )
        self.staff = User(
            full_name="Staff Desk",
            email="staff@driveease.ph",
            phone="09170000002",
            password_hash=hash_password("StaffPass123"),
            role="staff",
            is_active=True,
        )
        self.customer = User(
            full_name="Juan Dela Cruz",
            email="juan@example.ph",
            phone="09171234567",
            password_hash=hash_password("JuanPass123"),
            role="customer",
            is_active=True,
        )
        self.car = Car(
            brand="Toyota",
            model="Vios 1.3 XLE",
            year=2024,
            plate_number="NAA-1024",
            price_per_day=Decimal("2200.00"),
            category="Sedan",
            transmission="Automatic",
            seats=5,
            rating=4.9,
            is_available=True,
        )
        self.db.add_all([self.admin, self.staff, self.customer, self.car])
        self.db.commit()
        self.db.refresh(self.admin)
        self.db.refresh(self.staff)
        self.db.refresh(self.customer)
        self.db.refresh(self.car)

    def tearDown(self) -> None:
        self.db.close()
        self.engine.dispose()

    def test_decimal_pricing_and_12_percent_vat(self) -> None:
        start = datetime.date.today() + datetime.timedelta(days=1)
        end = start + datetime.timedelta(days=2)  # 2 days
        res = reservation_service.create_reservation(
            self.db,
            ReservationCreate(
                car_id=self.car.id,
                start_date=start,
                end_date=end,
                pickup_location="Makati CBD Branch",
                dropoff_location="NAIA Terminal 3 (Manila)",
                addons=["child_seat", "additional_driver"],
            ),
            self.customer.id,
        )
        # Daily: 2200 + 250 + 350 = 2800 * 2 = 5600; + 12% VAT = 6272.00
        self.assertEqual(res.total_price, Decimal("6272.00"))
        self.assertEqual(res.payment_status, "unpaid")
        self.assertEqual(res.amount_paid, Decimal("0.00"))

    def test_overlap_rejection_and_safe_car_delete(self) -> None:
        start = datetime.date.today() + datetime.timedelta(days=2)
        end = start + datetime.timedelta(days=3)
        reservation_service.create_reservation(
            self.db,
            ReservationCreate(
                car_id=self.car.id,
                start_date=start,
                end_date=end,
                pickup_location="Makati CBD Branch",
                dropoff_location="Makati CBD Branch",
            ),
            self.customer.id,
        )
        with self.assertRaises(HTTPException) as ctx:
            reservation_service.create_reservation(
                self.db,
                ReservationCreate(
                    car_id=self.car.id,
                    start_date=start + datetime.timedelta(days=1),
                    end_date=end + datetime.timedelta(days=1),
                    pickup_location="Makati CBD Branch",
                    dropoff_location="Makati CBD Branch",
                ),
                self.customer.id,
            )
        self.assertEqual(ctx.exception.status_code, 409)

        with self.assertRaises(HTTPException) as del_ctx:
            car_service.delete_car(self.db, self.car.id)
        self.assertEqual(del_ctx.exception.status_code, 409)

    def test_atomic_checkout_return_late_fee_and_deposit_refund(self) -> None:
        start = datetime.date.today()
        end = start + datetime.timedelta(days=2)
        res = reservation_service.create_reservation(
            self.db,
            ReservationCreate(
                car_id=self.car.id,
                start_date=start,
                end_date=end,
                pickup_location="Makati CBD Branch",
                dropoff_location="BGC Taguig Hub",
            ),
            self.customer.id,
        )
        # Base total: 2200 * 2 * 1.12 = 4928.00
        self.assertEqual(res.total_price, Decimal("4928.00"))

        # Customer pays half via GCash before pickup
        payment_service.record_payment(
            self.db,
            PaymentCreate(
                reservation_id=res.id,
                amount=Decimal("2000.00"),
                method="gcash",
                payment_type="rental",
                transaction_reference="GCASH-998877",
            ),
            self.customer,
        )
        self.db.refresh(res)
        self.assertEqual(res.payment_status, "partial")
        self.assertEqual(res.amount_paid, Decimal("2000.00"))

        # Check-out with deposit
        checked_out = reservation_service.checkout_reservation(
            self.db,
            res.id,
            ReservationCheckout(
                driver_license_no="N01-23-456789",
                odometer_out=12500,
                fuel_out="Full",
                deposit_amount=Decimal("5000.00"),
                deposit_method="cash",
            ),
            self.staff.id,
        )
        self.db.refresh(self.car)
        self.assertEqual(checked_out.status, "on_rent")
        self.assertFalse(self.car.is_available)

        # Validation error during return rolls back cleanly (odometer_in < odometer_out)
        with self.assertRaises(HTTPException) as ret_err:
            reservation_service.return_reservation(
                self.db,
                res.id,
                ReservationReturn(odometer_in=12400, fuel_in="Full"),
                self.staff.id,
            )
        self.assertEqual(ret_err.exception.status_code, 422)
        self.db.refresh(res)
        self.assertEqual(res.status, "on_rent")

        # Return 1 day late with 500 fuel fee and settle full remaining balance + refund deposit
        # Late fee = 1 * 2200.00 = 2200.00; Damage/fuel fee = 500.00
        # Grand total = 4928.00 + 2200.00 + 500.00 = 7628.00
        # Remaining = 7628.00 - 2000.00 = 5628.00
        returned = reservation_service.return_reservation(
            self.db,
            res.id,
            ReservationReturn(
                actual_return_date=end + datetime.timedelta(days=1),
                odometer_in=12850,
                fuel_in="3/4",
                fuel_fee=Decimal("500.00"),
                settlement_amount=Decimal("5628.00"),
                settlement_method="maya",
                refund_deposit=True,
            ),
            self.staff.id,
        )
        self.db.refresh(self.car)
        self.assertEqual(returned.status, "completed")
        self.assertEqual(returned.late_fee, Decimal("2200.00"))
        self.assertEqual(returned.damage_fee, Decimal("500.00"))
        self.assertEqual(returned.amount_paid, Decimal("7628.00"))
        self.assertEqual(returned.payment_status, "paid")
        self.assertTrue(self.car.is_available)

        summary = payment_service.get_summary(self.db)
        self.assertEqual(summary.total_collected, Decimal("7628.00"))
        self.assertEqual(summary.deposits_held, Decimal("0.00"))
        self.assertEqual(summary.total_refunded, Decimal("5000.00"))
        self.assertEqual(summary.pending_balance, Decimal("0.00"))

    def test_maintenance_toggles_car_availability(self) -> None:
        rec = maintenance_service.create_record(
            self.db,
            MaintenanceCreate(car_id=self.car.id, title="PMS 10,000 km", cost=Decimal("4500.00")),
        )
        self.db.refresh(self.car)
        self.assertFalse(self.car.is_available)

        maintenance_service.update_record(
            self.db,
            rec.id,
            MaintenanceUpdate(status="completed"),
        )
        self.db.refresh(self.car)
        self.assertTrue(self.car.is_available)

    def test_auth_and_role_guards(self) -> None:
        # Staff cannot create admin accounts
        with self.assertRaises(HTTPException) as ctx:
            route_create_user(
                AdminUserCreate(
                    full_name="New Admin",
                    email="newadmin@driveease.ph",
                    password="Password123",
                    role="admin",
                ),
                db=self.db,
                current_user=self.staff,
            )
        self.assertEqual(ctx.exception.status_code, 403)

        # Customer cannot change own role
        with self.assertRaises(HTTPException) as role_ctx:
            route_update_user(
                self.customer.id,
                UserUpdate(role="admin"),
                db=self.db,
                current_user=self.customer,
            )
        self.assertEqual(role_ctx.exception.status_code, 403)

        # Customer cannot pay with cash online
        start = datetime.date.today() + datetime.timedelta(days=1)
        res = route_create_reservation(
            ReservationCreate(
                car_id=self.car.id,
                start_date=start,
                end_date=start + datetime.timedelta(days=1),
                pickup_location="Makati CBD Branch",
                dropoff_location="Makati CBD Branch",
            ),
            db=self.db,
            current_user=self.customer,
        )
        with self.assertRaises(HTTPException) as cash_ctx:
            payment_service.record_payment(
                self.db,
                PaymentCreate(reservation_id=res.id, amount=Decimal("1000.00"), method="cash"),
                self.customer,
            )
        self.assertEqual(cash_ctx.exception.status_code, 403)

        # Change password verifies old password
        change_password(
            PasswordChangeRequest(current_password="JuanPass123", new_password="NewJuanPass123"),
            db=self.db,
            current_user=self.customer,
        )
        with self.assertRaises(HTTPException) as pw_ctx:
            change_password(
                PasswordChangeRequest(current_password="WrongPassword", new_password="OtherPass123"),
                db=self.db,
                current_user=self.customer,
            )
        self.assertEqual(pw_ctx.exception.status_code, 400)

    def test_admin_only_car_permissions_and_image_upload(self) -> None:
        # Staff cannot pass require_admin
        with self.assertRaises(HTTPException) as adm_ctx:
            require_admin(self.staff)
        self.assertEqual(adm_ctx.exception.status_code, 403)

        # Admin passes require_admin and can upload a car photo
        self.assertEqual(require_admin(self.admin).id, self.admin.id)
        tiny_png = base64.b64encode(
            b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde"
        ).decode("ascii")
        updated = upload_car_image(
            self.car.id,
            CarImageUpload(filename="vios.png", data_base64=tiny_png),
            db=self.db,
            _admin=self.admin,
        )
        self.assertIsNotNone(updated.image_url)
        self.assertTrue(updated.image_url.startswith("/uploads/cars/"))
        uploaded_file = Path(__file__).resolve().parents[1] / updated.image_url.lstrip("/")
        self.assertTrue(uploaded_file.exists())
        uploaded_file.unlink(missing_ok=True)

        # Seeded accounts have valid hashes matching their documented passwords
        from database.seed_users import SEED_USERS

        for entry in SEED_USERS:
            hashed = hash_password(entry["password"])
            self.assertTrue(verify_password(entry["password"], hashed))


if __name__ == "__main__":
    unittest.main()

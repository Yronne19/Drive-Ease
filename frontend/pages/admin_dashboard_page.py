"""Admin workspace for the DriveEase car rental system.

The screen reads every row from the FastAPI backend. It has no sample data:
bookings, cars, customers and revenue all come from the live API.
"""

from __future__ import annotations

import csv
import datetime
from pathlib import Path
from typing import Any

import flet as ft

from components.browser import CarBrowser
from components.datetime_fields import DateField, TimeField
from pages.console_page import ConsoleShell
from services.api_client import ApiError
from utils.formatters import money_value, parse_money_input

CAR_CATEGORIES = ("Sedan", "SUV", "Pickup", "Hatchback", 
                  "Luxury", "Van", "Comfort", "Sports", "Electric",
                  "Convertible", "Economy")
TRANSMISSIONS = ("Automatic", "Manual")


class AdminDashboard(ConsoleShell):
    """Workspace for the administrator of the rental business."""

    TITLE = "DriveEase | Admin Dashboard"
    NAV = (
        ("overview", "Overview", ft.Icons.GRID_VIEW),
        ("reservations", "Reservations", ft.Icons.CALENDAR_MONTH),
        ("fleet", "Fleet management", ft.Icons.DIRECTIONS_CAR_FILLED),
        ("browse", "Browse cars", ft.Icons.SEARCH),
        ("transactions", "Transactions", ft.Icons.PAYMENTS),
        ("history", "Rental history", ft.Icons.HISTORY),
        ("team", "Team & access", ft.Icons.GROUP),
        ("settings", "Settings", ft.Icons.SETTINGS_OUTLINED),
    )

    def screen_builders(self):
        return {
            "overview": self.overview,
            "reservations": self.reservations_screen,
            "fleet": self.fleet_screen,
            "browse": self.browse_screen,
            "transactions": self.transactions,
            "history": self.history,
            "team": self.team,
            "settings": self.settings,
        }

    # ---------- overview ----------

    def overview(self) -> None:
        c = self.c
        today = datetime.date.today().isoformat()
        self.load_reservations(force=True)
        self.load_cars(force=True)
        summary = self.load_payment_summary(force=True)
        reservations = self.reservations
        active = [item for item in reservations if item.get("status") == "on_rent"]
        completed = [item for item in reservations if item.get("status") == "completed"]
        collected = money_value(summary.get("total_collected") or 0)
        available = [car for car in self.cars if car.get("is_available")]
        pickups = [
            item for item in reservations
            if item.get("status") == "confirmed" and str(item.get("start_date")) == today
        ]
        returns = [
            item for item in reservations
            if item.get("status") == "on_rent" and str(item.get("end_date")) == today
        ]
        recent = self._sorted_reservations()[:5]

        self._mount(self._screen("Overview", [
            self._heading(
                "Operations overview",
                f"Live view of the fleet and bookings for {datetime.date.today().strftime('%B %d, %Y')}.",
                "＋ New booking",
                lambda _e: self._new_booking_info(),
            ),
            self._metric_cards([
                ("Total bookings", str(len(reservations)), "All reservations in the system", None),
                ("Active rentals", str(len(active)), "Cars on the road now", c["warning_text"]),
                ("Fleet available", f"{len(available)} / {len(self.cars)}", "Ready to rent", c["positive_text"]),
                ("Revenue collected", self._money(collected), f"{len(completed)} completed rentals", c["positive_text"]),
            ]),
            self._columns(
                self._surface(ft.Column(spacing=10, controls=[
                    self._card_title(
                        "Today's operations",
                        action=ft.TextButton("All reservations", on_click=lambda _e: self.navigate("reservations")),
                        subtitle=f"{len(pickups)} pickups · {len(returns)} returns",
                    ),
                    self._today_table(pickups, returns),
                ])),
                self._surface(ft.Column(spacing=12, controls=[
                    self._card_title("Fleet status", subtitle="Availability from the backend."),
                    self._fleet_line("Available now", len(available), c["positive_text"]),
                    self._fleet_line("On rent", len(active), c["warning_text"]),
                    self._fleet_line("Unavailable", len(self.cars) - len(available), c["danger_text"]),
                    ft.Divider(height=1, color=c["border"]),
                    ft.Text(
                        "Availability changes when staff hand over or receive a vehicle.",
                        size=9,
                        color=c["muted"],
                    ),
                ])),
                7,
                5,
            ),
            self._surface(ft.Column(spacing=10, controls=[
                self._card_title(
                    "Recent bookings",
                    action=ft.TextButton("View all", on_click=lambda _e: self.navigate("reservations")),
                    subtitle="Newest reservations first.",
                ),
                self._reservations_table(self._sorted_reservations(recent)),
            ])),
        ]))

    def _today_table(
        self,
        pickups: list[dict[str, Any]],
        returns: list[dict[str, Any]],
    ) -> ft.Column:
        rows: list[list[ft.Control]] = []
        for item in pickups:
            rows.append([
                self._text(item.get("pickup_time") or "—"),
                self._customer_cell(item),
                self._text(self._car_name(item)),
                self._text("Pickup", color=self.c["primary"]),
                self._status_pill("confirmed"),
                self._action_buttons(item),
            ])
        for item in returns:
            rows.append([
                self._text(item.get("dropoff_time") or "—"),
                self._customer_cell(item),
                self._text(self._car_name(item)),
                self._text("Return", color=self.c["warning_text"]),
                self._status_pill("on_rent"),
                self._action_buttons(item),
            ])
        return self._table(
            ("Time", "Customer", "Vehicle", "Activity", "Status", "Actions"),
            rows,
            (6, 14, 12, 8, 9, 12),
            empty_text="No pickups or returns are scheduled for today.",
        )

    def _fleet_line(self, label: str, value: int, color: str) -> ft.Row:
        return ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            controls=[
                ft.Text(label, size=10, color=self.c["muted"]),
                ft.Text(str(value), size=13, weight=ft.FontWeight.BOLD, color=color),
            ],
        )

    def _booking_dropdown(
        self,
        label: str,
        options: list[tuple[str, str]],
        value: str,
        on_change: Any = None,
    ) -> ft.Dropdown:
        return ft.Dropdown(
            label=label,
            value=value,
            options=[ft.dropdown.Option(key, text) for key, text in options],
            text_size=12, height=52, border=ft.InputBorder.NONE, border_radius=8,
            filled=True, fill_color=self.c["soft"], on_select=on_change,
        )

    def _new_booking_info(self, preselected_car: dict[str, Any] | None = None) -> None:
        from utils.models import ADD_ONS, LOCATIONS

        self.load_users(force=True)
        self.load_cars(force=True)
        customers = [
            u for u in self.users
            if u.get("is_active") and str(u.get("role", "")).lower() == "customer"
        ]
        available_cars = [car for car in self.cars if car.get("is_available")]
        if not available_cars:
            self.show_message("Need at least one available vehicle.")
            return
        default_car_id = int(available_cars[0]["id"])
        if preselected_car is not None:
            if not preselected_car.get("is_available"):
                self.show_message("This vehicle is not available for booking.")
                return
            chosen_id = int(preselected_car["id"])
            if not any(int(car["id"]) == chosen_id for car in available_cars):
                available_cars.insert(0, preselected_car)
            default_car_id = chosen_id

        # ----- customer details: existing account or walk-in guest -----
        first_customer = customers[0] if customers else {}
        existing_license = self._field(
            "Driver's license no. (LTO)", str(first_customer.get("license_number") or "")
        )
        customer_drop = self._booking_dropdown(
            "Customer account",
            [
                (str(u["id"]), f"{u.get('full_name', '')} ({u.get('email', '')})")
                for u in customers
            ],
            str(first_customer.get("id", "")),
        )

        def sync_customer_license(e: ft.ControlEvent | None = None) -> None:
            selected = getattr(e, "data", None) or customer_drop.value
            chosen = next(
                (u for u in customers if str(u.get("id")) == str(selected)),
                first_customer,
            )
            customer_drop.value = str(chosen.get("id", ""))
            existing_license.value = str(chosen.get("license_number") or "")
            self.page.update()

        customer_drop.on_select = sync_customer_license

        guest_name = self._field("Full name", "")
        guest_phone = self._field("Mobile number", "")
        guest_license = self._field("Driver's license no. (LTO)", "")

        default_mode = "existing" if customers else "walkin"
        mode_group = ft.RadioGroup(
            value=default_mode,
            content=ft.Row(spacing=18, controls=[
                ft.Radio(value="existing", label="Existing customer", disabled=not customers),
                ft.Radio(value="walkin", label="Walk-in guest (no account)"),
            ]),
        )
        existing_block = ft.Column(spacing=10, visible=default_mode == "existing", controls=[
            customer_drop,
            existing_license,
        ])
        guest_block = ft.Column(spacing=10, visible=default_mode == "walkin", controls=[
            self._form_row(guest_name, guest_phone),
            guest_license,
            ft.Container(
                padding=10,
                bgcolor=self.c["soft"],
                border_radius=8,
                content=ft.Text(
                    "No account needed now. DriveEase creates a guest customer record "
                    "for this booking automatically.",
                    size=9.5,
                    color=self.c["muted"],
                ),
            ),
        ])

        def mode_changed(_e: ft.ControlEvent | None = None) -> None:
            mode = mode_group.value if customers else "walkin"
            existing_block.visible = mode == "existing"
            guest_block.visible = mode == "walkin"
            self.page.update()

        mode_group.on_change = mode_changed

        # ----- vehicle and schedule -----
        car_drop = self._booking_dropdown(
            "Vehicle",
            [
                (
                    str(car["id"]),
                    f"{car.get('brand', '')} {car.get('model', '')} ({car.get('plate_number', '')}) · {self._money(car.get('price_per_day'))}/day",
                )
                for car in available_cars
            ],
            str(default_car_id),
        )
        today = datetime.date.today()
        start_field = DateField(
            self.c, "Pick-up date", today.isoformat(),
            date_format="%Y-%m-%d", min_date=today, plain=True,
        )
        end_field = DateField(
            self.c, "Return date", (today + datetime.timedelta(days=2)).isoformat(),
            date_format="%Y-%m-%d", min_date=today, plain=True,
        )
        start_time = TimeField(self.c, "Pick-up time", "09:00 AM", plain=True)
        end_time = TimeField(self.c, "Return time", "09:00 AM", plain=True)
        pickup_drop = self._booking_dropdown(
            "Pick-up branch", [(loc, loc) for loc in LOCATIONS], LOCATIONS[0]
        )
        dropoff_drop = self._booking_dropdown(
            "Return branch", [(loc, loc) for loc in LOCATIONS], LOCATIONS[0]
        )
        addon_checks = {
            addon.key: ft.Checkbox(
                label=f"{addon.label} (+{self._money(addon.daily_price)}/day)", value=False
            )
            for addon in ADD_ONS
        }
        note_field = self._field("Desk note / special request (optional)", "")

        def submit(_e: ft.ControlEvent) -> None:
            mode = "existing" if (customers and mode_group.value != "walkin") else "walkin"
            start = (start_field.value or "").strip()
            end = (end_field.value or "").strip()
            if not start or not end:
                self.show_message("Enter the pick-up and return dates (YYYY-MM-DD).")
                return
            payload: dict[str, Any] = {
                "car_id": int(car_drop.value or available_cars[0]["id"]),
                "start_date": start,
                "end_date": end,
                "pickup_location": pickup_drop.value or LOCATIONS[0],
                "dropoff_location": dropoff_drop.value or LOCATIONS[0],
                "pickup_time": (start_time.value or "").strip() or None,
                "dropoff_time": (end_time.value or "").strip() or None,
                "addons": [k for k, box in addon_checks.items() if box.value],
                "internal_note": (note_field.value or "").strip() or None,
            }
            if mode == "existing":
                chosen = next(
                    (u for u in customers if str(u.get("id")) == str(customer_drop.value)),
                    first_customer,
                )
                license_no = (existing_license.value or "").strip().upper()
                if len(license_no) < 4:
                    self.show_message("Enter the driver's license number (min 4 characters).")
                    return
                payload.update(
                    customer_id=int(chosen["id"]),
                    driver_name=str(chosen.get("full_name") or ""),
                    driver_phone=str(chosen.get("phone") or ""),
                    driver_license_no=license_no,
                )
            else:
                name = (guest_name.value or "").strip()
                phone = (guest_phone.value or "").strip()
                license_no = (guest_license.value or "").strip().upper()
                digits = "".join(ch for ch in phone if ch.isdigit())
                if len(name) < 2:
                    self.show_message("Enter the walk-in customer's full name.")
                    return
                if len(digits) < 7:
                    self.show_message("Enter a valid mobile number for the walk-in customer.")
                    return
                if len(license_no) < 4:
                    self.show_message("Enter the driver's license number (min 4 characters).")
                    return
                payload.update(
                    walk_in=True,
                    driver_name=name,
                    driver_phone=phone,
                    driver_license_no=license_no,
                )
            try:
                res = self.api.create_reservation(payload)
            except ApiError as exc:
                self.show_message(str(exc))
                return
            self.page.pop_dialog()
            self.load_reservations(force=True)
            label = "Walk-in booking" if mode == "walkin" else "Booking"
            self.show_message(f"{label} {res.get('reference', '')} created.")
            self.refresh()

        self._form_dialog(
            icon=ft.Icons.ADD_ROAD,
            title="Create booking",
            subtitle="Counter booking for an existing customer or a walk-in guest.",
            sections=[
                self._form_section("Customer", [mode_group, existing_block, guest_block], ft.Icons.PERSON_OUTLINE),
                self._form_section("Vehicle & schedule", [
                    car_drop,
                    self._form_row(start_field, end_field),
                    self._form_row(start_time, end_time),
                    self._form_row(pickup_drop, dropoff_drop),
                ], ft.Icons.DIRECTIONS_CAR_OUTLINED),
                self._form_section("Extras & note", [
                    ft.Row(spacing=14, wrap=True, controls=list(addon_checks.values())),
                    note_field,
                ], ft.Icons.LUGGAGE_OUTLINED),
            ],
            submit_label="Create booking",
            submit=submit,
            width=560,
        )

    # ---------- reservations ----------

    def reservations_screen(self) -> None:
        c = self.c
        self.load_reservations(force=True)
        options = (
            ("all", "All reservations"),
            ("confirmed", "Confirmed"),
            ("on_rent", "On rent"),
            ("completed", "Completed"),
            ("cancelled", "Cancelled"),
        )
        selected = self.reservation_filter
        items = self.reservations
        if selected != "all":
            items = [item for item in items if item.get("status") == selected]

        self._mount(self._screen("Reservations", [
            self._heading(
                "Reservations",
                "Every booking, from confirmation to return.",
                "＋ New booking",
                lambda _e: self._new_booking_info(),
            ),
            self._surface(ft.Column(spacing=12, controls=[
                self._tabs(options, selected, lambda key: self._set_reservation_filter(key)),
                ft.Row(controls=[self._search_box("Search by reference, customer or vehicle", self._set_search)]),
                self._reservations_table(items),
            ])),
        ]))

    def _set_reservation_filter(self, key: str) -> None:
        self.reservation_filter = key
        self.refresh()

    def _set_search(self, event: ft.ControlEvent) -> None:
        self.search_text = (getattr(event, "data", None) or getattr(event.control, "value", "") or "").strip()
        self.refresh()

    # ---------- fleet ----------

    def fleet_screen(self) -> None:
        c = self.c
        self.load_cars(force=True)
        self.load_maintenance(force=True)
        query = self.search_text.strip().lower()
        cars = [
            car for car in self.cars
            if not query
            or query in str(car.get("brand", "")).lower()
            or query in str(car.get("model", "")).lower()
            or query in str(car.get("plate_number", "")).lower()
        ]
        rows = [self._car_row(car) for car in cars]
        maint_rows = [self._maintenance_row(rec) for rec in self.maintenance_records[:12]]
        self._mount(self._screen("Fleet management", [
            self._heading(
                "Fleet management",
                "Add, update, service and retire vehicles in the rental fleet.",
                "＋ Add vehicle",
                lambda _e: self._car_dialog(),
            ),
            self._metric_cards([
                ("Vehicles", str(len(self.cars)), "Total in the fleet", None),
                ("Available", str(sum(1 for car in self.cars if car.get("is_available"))), "Ready to rent", c["positive_text"]),
                ("Unavailable / Shop", str(sum(1 for car in self.cars if not car.get("is_available"))), "On rent or in maintenance", c["warning_text"]),
                ("Open maintenance", str(sum(1 for rec in self.maintenance_records if rec.get("status") != "completed")), "Active service tickets", None),
            ]),
            self._surface(ft.Column(spacing=12, controls=[
                self._card_title("Vehicles", subtitle="Every change is saved to the backend."),
                ft.Row(controls=[self._search_box("Search by brand, model or plate", self._set_search)]),
                self._table(
                    ("Vehicle", "Plate", "Category", "Price / day", "Availability", "Actions"),
                    rows,
                    (14, 9, 9, 10, 10, 18),
                    empty_text="No vehicles match this search.",
                ),
            ])),
            self._surface(ft.Column(spacing=12, controls=[
                self._card_title("Maintenance log", subtitle="Opening maintenance automatically marks a vehicle unavailable."),
                self._table(
                    ("Vehicle", "Service", "Cost", "Started", "Status", "Actions"),
                    maint_rows,
                    (14, 18, 9, 10, 9, 12),
                    empty_text="No maintenance records logged yet.",
                ),
            ])),
        ]))

    def _car_row(self, car: dict[str, Any]) -> list[ft.Control]:
        c = self.c
        name = f"{car.get('brand', '')} {car.get('model', '')}".strip()
        available = bool(car.get("is_available", True))
        return [
            ft.Column(spacing=1, controls=[
                self._text(name, bold=True),
                self._text(f"{car.get('year', '—')} · {car.get('transmission', '—')} · {car.get('seats', 0)} seats", size=8.5, muted=True),
            ]),
            self._text(car.get("plate_number", "—")),
            self._text(car.get("category", "—")),
            self._text(f"{self._money(car.get('price_per_day'))} / day"),
            ft.Row(spacing=6, controls=[
                ft.Switch(
                    value=available,
                    active_color=c["primary"],
                    on_change=lambda e, item=car: self._toggle_car(item, e),
                ),
                self._status_pill(self._car_status(car)),
            ]),
            ft.Row(spacing=2, controls=[
                ft.TextButton(
                    "Edit",
                    height=24,
                    on_click=lambda _e, item=car: self._car_dialog(item),
                    style=ft.ButtonStyle(color=c["primary"], padding=ft.Padding.symmetric(horizontal=4)),
                ),
                ft.TextButton(
                    "Service",
                    height=24,
                    on_click=lambda _e, item=car: self._maintenance_dialog(item),
                    style=ft.ButtonStyle(color=c["warning_text"], padding=ft.Padding.symmetric(horizontal=4)),
                ),
                ft.TextButton(
                    "Delete",
                    height=24,
                    on_click=lambda _e, item=car: self._confirm_delete_car(item),
                    style=ft.ButtonStyle(color=c["danger_text"], padding=ft.Padding.symmetric(horizontal=4)),
                ),
            ]),
        ]

    def _car_dialog(self, car: dict[str, Any] | None = None) -> None:
        c = self.c
        car = car or {}
        title = "Edit vehicle" if car else "Add vehicle"
        fields = {
            "brand": self._field("Brand", str(car.get("brand", ""))),
            "model": self._field("Model", str(car.get("model", ""))),
            "year": self._field("Year", str(car.get("year", datetime.date.today().year))),
            "plate_number": self._field("Plate number", str(car.get("plate_number", ""))),
            "price_per_day": self._field("Price per day (PHP)", str(car.get("price_per_day", ""))),
            "seats": self._field("Seats", str(car.get("seats", 5))),
        }
        category = ft.Dropdown(
            label="Category",
            value=str(car.get("category", CAR_CATEGORIES[0])),
            options=[ft.dropdown.Option(item) for item in CAR_CATEGORIES],
            text_size=12,
            height=52,
            border=ft.InputBorder.NONE,
            border_radius=8,
            filled=True,
            fill_color=c["soft"],
            menu_height=220,
        )
        transmission = ft.Dropdown(
            label="Transmission",
            value=str(car.get("transmission", TRANSMISSIONS[0])),
            options=[ft.dropdown.Option(item) for item in TRANSMISSIONS],
            text_size=12,
            height=52,
            border=ft.InputBorder.NONE,
            border_radius=8,
            filled=True,
            fill_color=c["soft"],
        )
        image_state: dict[str, Any] = {"files": []}
        existing_url = self.api.resolve_image_url(car.get("image_url")) if car else None
        photo_preview = ft.Container(
            height=150,
            border_radius=10,
            bgcolor=c["soft"],
            alignment=ft.Alignment(0, 0),
            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
            content=(
                ft.Image(src=existing_url, fit=ft.BoxFit.COVER, expand=True)
                if existing_url
                else ft.Icon(ft.Icons.ADD_PHOTO_ALTERNATE_OUTLINED, size=42, color=c["muted"])
            ),
        )
        photo_label = ft.Text(
            "Current photo" if existing_url else "No photo yet. Add a photo for the browse-cars page.",
            size=10,
            color=c["muted"],
        )

        async def pick_photo(_e: ft.ControlEvent) -> None:
            files = await self.car_image_picker.pick_files(
                dialog_title="Choose vehicle photos (front, side, rear, trunk, interior...)",
                file_type=ft.FilePickerFileType.CUSTOM,
                allowed_extensions=["png", "jpg", "jpeg", "webp"],
                allow_multiple=True,
                with_data=True,
                compression_quality=85,
            )
            if not files:
                return
            selected = []
            for image in files:
                if image.size > 5 * 1024 * 1024:
                    self.show_message(f"{image.name} is larger than 5 MB. Choose smaller images.")
                    return
                if not image.bytes:
                    self.show_message(f"The selected image {image.name} could not be read.")
                    return
                selected.append({"name": image.name, "bytes": image.bytes})
            image_state["files"] = selected
            photo_preview.content = ft.Image(
                src=selected[0]["bytes"], fit=ft.BoxFit.CONTAIN, expand=True
            )
            photo_label.value = f"{len(selected)} photo(s) selected: " + ", ".join(
                item["name"] for item in selected[:3]
            ) + (" …" if len(selected) > 3 else "") + " (uploads when you save)"
            self.page.update()

        self._form_dialog(
            icon=ft.Icons.DIRECTIONS_CAR_FILLED if car else ft.Icons.ADD_CIRCLE_OUTLINE,
            title=title,
            subtitle="Photo, details and daily rate for the browse-cars page.",
            sections=[
                self._form_section("Photo", [
                    photo_preview,
                    ft.Row(spacing=10, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                        ft.OutlinedButton(
                            "Choose photo" if not existing_url else "Change photo",
                            icon=ft.Icons.UPLOAD_FILE,
                            on_click=pick_photo,
                        ),
                        ft.Container(expand=True, content=photo_label),
                    ]),
                ], ft.Icons.PHOTO_CAMERA_OUTLINED),
                self._form_section("Vehicle details", [
                    self._form_row(fields["brand"], fields["model"]),
                    self._form_row(fields["year"], fields["seats"]),
                    self._form_row(fields["plate_number"]),
                ], ft.Icons.DIRECTIONS_CAR_OUTLINED),
                self._form_section("Pricing & type", [
                    self._form_row(fields["price_per_day"], category),
                    transmission,
                    ft.Text("The plate number must be unique in the fleet.", size=9, color=c["muted"]),
                    ft.Text(
                        "Tip: name photos with their angle (front, side, rear, trunk, interior, dashboard) for automatic gallery labels.",
                        size=9, color=c["muted"],
                    ),
                ], ft.Icons.PAYMENTS_OUTLINED),
            ],
            submit_label="Save vehicle",
            submit=lambda _e: self._save_car(car or None, fields, category, transmission, image_state),
            width=500,
        )

    def _save_car(
        self,
        car: dict[str, Any] | None,
        fields: dict[str, ft.TextField],
        category: ft.Dropdown,
        transmission: ft.Dropdown,
        image_state: dict[str, Any] | None = None,
    ) -> None:
        brand = (fields["brand"].value or "").strip()
        model = (fields["model"].value or "").strip()
        plate = (fields["plate_number"].value or "").strip().upper()
        if len(brand) < 2 or not model or len(plate) < 3:
            self.show_message("Enter a brand, a model and a plate number.")
            return
        try:
            year = int(fields["year"].value or 0)
            seats = int(fields["seats"].value or 0)
            price = parse_money_input(fields["price_per_day"].value)
            if price is None:
                raise ValueError
        except ValueError:
            self.show_message("Year, seats and price must be numbers.")
            return
        if year < 1990 or price <= 0 or seats < 1:
            self.show_message("Check the year, seats and daily price.")
            return
        payload = {
            "brand": brand,
            "model": model,
            "year": year,
            "plate_number": plate,
            "price_per_day": price,
            "category": category.value or CAR_CATEGORIES[0],
            "transmission": transmission.value or TRANSMISSIONS[0],
            "seats": seats,
            "is_available": bool(car.get("is_available", True)) if car else True,
        }
        try:
            if car:
                saved = self.api.update_car(int(car["id"]), payload)
            else:
                saved = self.api.create_car(payload)
        except ApiError as exc:
            self.show_message(str(exc))
            return
        selected_photos = (image_state or {}).get("files", [])
        if selected_photos:
            try:
                for photo in selected_photos:
                    filename = str(photo.get("name") or "photo.jpg")
                    stem = Path(filename).stem.strip().lower()
                    normalized = stem.replace("-", "_").replace(" ", "_")
                    angle_aliases = (
                        "front_left", "front_right", "front", "left_side", "right_side",
                        "left", "right", "side", "rear", "back", "trunk",
                        "interior", "dashboard", "engine", "main", "cover",
                    )
                    category_name = next(
                        (angle for angle in angle_aliases if normalized.endswith(angle)),
                        normalized or "photo",
                    )
                    self.api.upload_car_gallery_image(
                        int(saved["id"]), filename, photo["bytes"], category_name
                    )
            except ApiError as exc:
                self.page.pop_dialog()
                self.load_cars(force=True)
                self.refresh()
                self.show_message(f"Vehicle saved, but one or more photos failed: {exc}")
                return
        self.page.pop_dialog()
        self.load_cars(force=True)
        self.refresh()
        self.show_message(f"{brand} {model} saved.")

    # ---------- browse cars (admin) ----------

    def browse_screen(self) -> None:
        self.load_cars(force=True)
        self._render_browse()

    def _render_browse(self) -> None:
        p = self.theme.palette
        self._mount(self._screen("Browse cars", [
            self._heading(
                "Browse cars",
                "Inspect the live fleet as customers see it.",
                "＋ Add vehicle",
                lambda _e: self._car_dialog(),
            ),
            CarBrowser(
                palette=p,
                cars=self.cars,
                state=self.browse_state,
                page=self.page,
                on_change=self._render_browse,
                on_reset=self._reset_browse,
                on_book=self._browse_book,
                resolve_image_url=self.api.resolve_image_url,
                format_price=self._money,
            ).build(),
        ]))
        self.page.update()

    def _reset_browse(self) -> None:
        self.browse_state.reset()
        self._render_browse()

    def _browse_book(self, car: dict[str, Any]) -> None:
        self._new_booking_info(car)

    def _confirm_delete_car(self, car: dict[str, Any]) -> None:
        c = self.c
        name = f"{car.get('brand', '')} {car.get('model', '')}".strip()
        self.page.show_dialog(ft.AlertDialog(
            modal=True,
            bgcolor=c["card"],
            title=ft.Text("Remove this vehicle?", color=c["text"]),
            content=ft.Text(
                f"{name} ({car.get('plate_number', '')}) will be removed from the fleet. "
                "Existing reservations keep their record.",
                size=11,
                color=c["muted"],
            ),
            actions=[
                ft.TextButton("Keep vehicle", on_click=lambda _e: self.page.pop_dialog()),
                ft.FilledButton(
                    "Remove vehicle",
                    on_click=lambda _e: self._delete_car(car),
                    style=ft.ButtonStyle(bgcolor=c["danger_text"], color="#FFFFFF"),
                ),
            ],
        ))

    def _delete_car(self, car: dict[str, Any]) -> None:
        try:
            self.api.delete_car(int(car["id"]))
        except ApiError as exc:
            self.page.pop_dialog()
            self.show_message(str(exc))
            return
        self.page.pop_dialog()
        self.load_cars(force=True)
        self.refresh()
        self.show_message("Vehicle removed from the fleet.")

    def _maintenance_row(self, record: dict[str, Any]) -> list[ft.Control]:
        c = self.c
        car = record.get("car") or {}
        car_label = f"{car.get('brand', '')} {car.get('model', '')} ({car.get('plate_number', '')})".strip()
        status = str(record.get("status", "open"))
        actions: list[ft.Control] = []
        if status != "completed":
            actions.append(ft.TextButton(
                "Mark completed",
                height=24,
                on_click=lambda _e, rec=record: self._complete_maintenance(rec),
                style=ft.ButtonStyle(color=c["primary"], padding=ft.Padding.symmetric(horizontal=4)),
            ))
        else:
            actions.append(self._text("—", muted=True))
        return [
            self._text(car_label, bold=True),
            self._text(record.get("title", "—")),
            self._text(self._money(record.get("cost"))),
            self._text(self._date_text(record.get("started_at")), muted=True),
            self._status_pill(status),
            ft.Row(spacing=2, controls=actions),
        ]

    def _maintenance_dialog(self, car: dict[str, Any]) -> None:
        c = self.c
        title_field = self._field("Service title (e.g. PMS / Tire change)", "")
        desc_field = self._field("Notes / scope of work", "")
        cost_field = self._field("Estimated cost (PHP)", "0.00")

        def submit(_e: ft.ControlEvent) -> None:
            title = (title_field.value or "").strip()
            if len(title) < 2:
                self.show_message("Enter a service title.")
                return
            try:
                cost = parse_money_input(cost_field.value)
                if cost is None:
                    raise ValueError
            except ValueError:
                self.show_message("Cost must be a valid number.")
                return
            try:
                self.api.create_maintenance({
                    "car_id": int(car["id"]),
                    "title": title,
                    "description": (desc_field.value or "").strip() or None,
                    "cost": max(0, cost),
                    "status": "in_progress",
                })
            except ApiError as exc:
                self.show_message(str(exc))
                return
            self.page.pop_dialog()
            self.load_cars(force=True)
            self.load_maintenance(force=True)
            self.show_message("Maintenance record opened; vehicle marked unavailable.")
            self.refresh()

        self._form_dialog(
            icon=ft.Icons.BUILD_OUTLINED,
            title="Log maintenance",
            subtitle=f"{car.get('brand', '')} {car.get('model', '')} · {car.get('plate_number', '')}",
            sections=[
                self._form_section("Service", [
                    title_field,
                    cost_field,
                    desc_field,
                ], ft.Icons.HANDYMAN_OUTLINED),
                ft.Container(
                    padding=10,
                    bgcolor=self.c["soft"],
                    border_radius=8,
                    content=ft.Text(
                        "Opening maintenance marks this vehicle as Maintenance and blocks new bookings.",
                        size=9.5,
                        color=self.c["muted"],
                    ),
                ),
            ],
            submit_label="Open maintenance",
            submit=submit,
            width=460,
        )

    def _complete_maintenance(self, record: dict[str, Any]) -> None:
        try:
            self.api.update_maintenance(int(record["id"]), {"status": "completed"})
        except ApiError as exc:
            self.show_message(str(exc))
            return
        self.load_cars(force=True)
        self.load_maintenance(force=True)
        self.show_message("Maintenance completed; vehicle returned to service.")
        self.refresh()

    # ---------- transactions ----------

    def transactions(self) -> None:
        c = self.c
        self.load_payments(force=True)
        summary = self.load_payment_summary(force=True)
        self.load_reservations(force=True)

        collected = money_value(summary.get("total_collected") or 0)
        pending = money_value(summary.get("pending_balance") or 0)
        refunds = money_value(summary.get("total_refunded") or 0)
        deposits = money_value(summary.get("deposits_held") or 0)

        query = self.search_text.strip().lower()
        selected = self.transaction_filter
        items = self.payments
        if selected != "all":
            items = [item for item in items if item.get("payment_type") == selected]
        if query:
            items = [
                item for item in items
                if query in str(item.get("transaction_reference") or "").lower()
                or query in str(item.get("reservation_reference") or "").lower()
                or query in str(item.get("customer_name") or "").lower()
                or query in str(item.get("car_name") or "").lower()
                or query in str(item.get("method") or "").lower()
            ]
        rows = [self._transaction_row(item) for item in items]

        self._mount(self._screen("Transactions", [
            self._heading(
                "Transactions",
                "Real-time Philippine payment ledger across Cash, GCash, Maya, Bank Transfer, and Card.",
                "＋ Record payment",
                lambda _e: self._record_payment_info(),
            ),
            self._metric_cards([
                ("Total collected", self._money(collected), "Rental & fee payments", c["positive_text"]),
                ("Pending balances", self._money(pending), "Unpaid active/completed rentals", c["warning_text"]),
                ("Deposits held", self._money(deposits), "Active refundable deposits", None),
                ("Refunds issued", self._money(refunds), f"Net revenue: {self._money(summary.get('net_revenue') or 0)}", c["danger_text"]),
            ]),
            self._surface(ft.Column(spacing=12, controls=[
                self._tabs(
                    (
                        ("all", "All payments"),
                        ("rental", "Rental"),
                        ("deposit", "Deposits"),
                        ("refund", "Refunds"),
                    ),
                    selected,
                    self._set_transaction_filter,
                ),
                ft.Row(controls=[self._search_box("Search by reference, customer, car, or method", self._set_search)]),
                self._table(
                    ("Reference", "Booking / Customer", "Method", "Type", "Date", "Amount", "Status"),
                    rows,
                    (12, 18, 10, 8, 10, 10, 8),
                    empty_text="No payment transactions recorded yet.",
                ),
            ])),
        ]))

    def _transaction_row(self, payment: dict[str, Any]) -> list[ft.Control]:
        method_labels = {
            "cash": "Cash",
            "gcash": "GCash",
            "maya": "Maya",
            "bank_transfer": "Bank transfer",
            "card": "Card",
        }
        method = method_labels.get(str(payment.get("method", "")), str(payment.get("method", "—")).title())
        return [
            self._text(payment.get("transaction_reference") or f"PAY-{payment.get('id')}", bold=True, color=self.c["primary"]),
            ft.Column(spacing=1, controls=[
                self._text(f"{payment.get('reservation_reference', '—')} · {payment.get('customer_name', 'Guest')}", bold=True),
                self._text(payment.get("car_name", "—"), size=8.5, muted=True),
            ]),
            self._text(method),
            self._status_pill(str(payment.get("payment_type", "rental"))),
            self._text(self._date_text(payment.get("paid_at") or payment.get("created_at")), muted=True),
            self._text(self._money(payment.get("amount")), bold=True),
            self._status_pill(str(payment.get("status", "paid"))),
        ]

    def _set_transaction_filter(self, key: str) -> None:
        self.transaction_filter = key
        self.refresh()

    def _record_payment_info(self) -> None:
        from utils.models import PAYMENT_METHODS

        c = self.c
        self.load_reservations(force=True)
        eligible = [r for r in self._sorted_reservations()]
        if not eligible:
            self.show_message("No reservations available to record a payment against.")
            return

        res_drop = ft.Dropdown(
            label="Reservation",
            value=str(eligible[0]["id"]),
            options=[
                ft.dropdown.Option(
                    str(r["id"]),
                    f"{r.get('reference', '')} · {self._customer_name(r)} (Bal: {self._money(r.get('balance_due', 0))})",
                )
                for r in eligible
            ],
            text_size=12, height=52, border=ft.InputBorder.NONE, border_radius=8, filled=True, fill_color=c["soft"],
        )
        type_drop = ft.Dropdown(
            label="Transaction type",
            value="rental",
            options=[
                ft.dropdown.Option("rental", "Rental payment"),
                ft.dropdown.Option("deposit", "Security deposit"),
                ft.dropdown.Option("late_fee", "Late fee"),
                ft.dropdown.Option("damage_fee", "Damage / fuel fee"),
                ft.dropdown.Option("refund", "Refund"),
            ],
            text_size=12, height=52, border=ft.InputBorder.NONE, border_radius=8, filled=True, fill_color=c["soft"],
        )
        method_drop = ft.Dropdown(
            label="Payment method",
            value="gcash",
            options=[ft.dropdown.Option(k, lbl) for k, lbl in PAYMENT_METHODS],
            text_size=12, height=52, border=ft.InputBorder.NONE, border_radius=8, filled=True, fill_color=c["soft"],
        )
        amount_field = self._field("Amount (PHP)", str(money_value(eligible[0].get("balance_due") or 0)))
        ref_field = self._field("Reference no. (optional, e.g. GCash ref)", "")
        notes_field = self._field("Notes (optional)", "")

        def submit(_e: ft.ControlEvent) -> None:
            try:
                amount = parse_money_input(amount_field.value)
                if amount is None:
                    raise ValueError
            except ValueError:
                self.show_message("Enter a valid numeric amount.")
                return
            if amount <= 0:
                self.show_message("Amount must be greater than zero.")
                return
            try:
                self.api.create_payment({
                    "reservation_id": int(res_drop.value or eligible[0]["id"]),
                    "amount": amount,
                    "method": method_drop.value or "cash",
                    "payment_type": type_drop.value or "rental",
                    "transaction_reference": (ref_field.value or "").strip() or None,
                    "notes": (notes_field.value or "").strip() or None,
                })
            except ApiError as exc:
                self.show_message(str(exc))
                return
            self.page.pop_dialog()
            self.load_payments(force=True)
            self.load_payment_summary(force=True)
            self.load_reservations(force=True)
            self.show_message("Payment transaction recorded.")
            self.refresh()

        self._form_dialog(
            icon=ft.Icons.PAYMENTS_OUTLINED,
            title="Record payment",
            subtitle="Log a rental payment, deposit, fee or refund.",
            sections=[
                self._form_section("Reservation", [res_drop], ft.Icons.RECEIPT_LONG_OUTLINED),
                self._form_section("Payment details", [
                    self._form_row(type_drop, method_drop),
                    self._form_row(amount_field, ref_field),
                    notes_field,
                ], ft.Icons.PAYMENTS_OUTLINED),
            ],
            submit_label="Record transaction",
            submit=submit,
            width=500,
        )

    # ---------- rental history ----------

    def history(self) -> None:
        c = self.c
        self.load_reservations(force=True)
        today = datetime.date.today().isoformat()
        items = self._sorted_reservations()
        completed = [item for item in items if item.get("status") == "completed"]
        cancelled = [item for item in items if item.get("status") == "cancelled"]
        late = [
            item for item in items
            if item.get("status") in {"confirmed", "on_rent"} and str(item.get("end_date", "")) < today
        ]
        revenue = sum(money_value(item.get("grand_total") or item.get("total_price") or 0) for item in completed)
        average_days = (sum(self._days(item) for item in completed) / len(completed)) if completed else 0
        counts: dict[int, int] = {}
        for item in completed:
            key = int(item.get("customer_id") or 0)
            counts[key] = counts.get(key, 0) + 1
        repeat = (
            round(100 * sum(1 for value in counts.values() if value > 1) / len(counts))
            if counts else 0
        )
        selected = self.history_filter
        visible = {
            "all": completed + cancelled + late,
            "completed": completed,
            "late": late,
            "cancelled": cancelled,
        }.get(selected, items)
        rows = [self._history_row(item) for item in visible]

        self._mount(self._screen("Rental history", [
            self._heading(
                "Rental history",
                "A complete record of every journey with DriveEase.",
                "⤓ Download report",
                lambda _e: self._export_history(),
            ),
            self._metric_cards([
                ("Completed rentals", str(len(completed)), "All time", c["positive_text"]),
                ("Rental revenue", self._money(revenue), "From completed rentals", None),
                ("Average duration", f"{average_days:.1f} days", "Per reservation", None),
                ("Repeat customers", f"{repeat}%", "More than one completed rental", None),
            ]),
            self._surface(ft.Column(spacing=12, controls=[
                self._tabs(
                    (("all", "All rentals"), ("completed", "Completed"), ("late", "Late returns"), ("cancelled", "Cancelled")),
                    selected,
                    self._set_history_filter,
                ),
                ft.Row(controls=[self._search_box("Search by reference, customer or vehicle", self._set_search)]),
                self._table(
                    ("Reservation", "Customer", "Vehicle", "Rental period", "Total", "Status"),
                    rows,
                    (12, 16, 13, 14, 8, 9),
                    empty_text="No rentals in this view.",
                ),
            ])),
        ]))

    def _history_row(self, reservation: dict[str, Any]) -> list[ft.Control]:
        today = datetime.date.today().isoformat()
        is_late = (
            reservation.get("status") in {"confirmed", "on_rent"}
            and str(reservation.get("end_date", "")) < today
        )
        return [
            self._text(reservation.get("reference", "—"), bold=True, color=self.c["primary"]),
            self._customer_cell(reservation),
            self._text(self._car_name(reservation)),
            self._text(self._period(reservation), muted=True),
            self._text(self._money(reservation.get("grand_total") or reservation.get("total_price")), bold=True),
            self._status_pill("late" if is_late else str(reservation.get("status", ""))),
        ]

    def _set_history_filter(self, key: str) -> None:
        self.history_filter = key
        self.refresh()

    def _export_history(self) -> None:
        rows = self._sorted_reservations()
        if not rows:
            self.show_message("There is no rental history to export yet.")
            return
        folder = Path("exports")
        folder.mkdir(parents=True, exist_ok=True)
        stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M")
        path = folder / f"rental_history_{stamp}.csv"
        try:
            with path.open("w", newline="", encoding="utf-8") as handle:
                writer = csv.writer(handle)
                writer.writerow([
                    "Reference", "Customer", "Email", "Vehicle", "Plate",
                    "Start date", "End date", "Days", "Grand Total (PHP)", "Paid (PHP)", "Payment Status", "Status",
                ])
                for item in rows:
                    car = item.get("car") or {}
                    writer.writerow([
                        item.get("reference", ""),
                        self._customer_name(item),
                        self._customer_email(item),
                        self._car_name(item),
                        car.get("plate_number", ""),
                        item.get("start_date", ""),
                        item.get("end_date", ""),
                        self._days(item),
                        item.get("grand_total") or item.get("total_price", 0),
                        item.get("amount_paid", 0),
                        item.get("payment_status", "unpaid"),
                        item.get("status", ""),
                    ])
        except OSError as exc:
            self.show_message(f"Could not write the report: {exc}")
            return
        self.show_message(f"Report saved to {path.resolve()}")

    # ---------- team ----------

    def team(self) -> None:
        c = self.c
        self.load_users(force=True)
        query = self.search_text.strip().lower()
        users = [
            user for user in self.users
            if not query
            or query in str(user.get("full_name", "")).lower()
            or query in str(user.get("email", "")).lower()
            or query in str(user.get("role", "")).lower()
        ]
        rows = [self._team_row(user) for user in users]
        counts = {
            "admin": sum(1 for user in self.users if user.get("role") == "admin"),
            "staff": sum(1 for user in self.users if user.get("role") == "staff"),
            "customer": sum(1 for user in self.users if user.get("role") == "customer"),
        }
        self._mount(self._screen("Team & access", [
            self._heading(
                "Team & access",
                "Manage staff, administrator, and customer accounts.",
                "＋ Add account",
                lambda _e: self._add_user_dialog(),
            ),
            self._metric_cards([
                ("Accounts", str(len(self.users)), "All registered accounts", None),
                ("Admins", str(counts["admin"]), "Full workspace access", None),
                ("Staff", str(counts["staff"]), "Operations access", None),
                ("Customers", str(counts["customer"]), "Client accounts", None),
            ]),
            self._surface(ft.Column(spacing=12, controls=[
                self._card_title("Accounts", subtitle="Admins can update roles and account activation."),
                ft.Row(controls=[self._search_box("Search by name, email or role", self._set_search)]),
                self._table(
                    ("Name", "Email", "Phone", "Role", "Status", "Joined", "Actions"),
                    rows,
                    (14, 18, 10, 8, 7, 10, 8),
                    empty_text="No accounts match this search.",
                ),
            ])),
        ]))

    def _team_row(self, user: dict[str, Any]) -> list[ft.Control]:
        return [
            self._text(user.get("full_name", "—"), bold=True),
            self._text(user.get("email", "—")),
            self._text(user.get("phone") or "—", muted=True),
            self._text(str(user.get("role", "—")).title()),
            self._status_pill("active" if user.get("is_active") else "inactive"),
            self._text(self._date_text(user.get("created_at")), muted=True),
            ft.TextButton(
                "Manage",
                height=24,
                on_click=lambda _e, u=user: self._edit_user_dialog(u),
                style=ft.ButtonStyle(color=self.c["primary"], padding=ft.Padding.symmetric(horizontal=4)),
            ),
        ]

    def _add_user_dialog(self) -> None:
        c = self.c
        name_field = self._field("Full name", "")
        email_field = self._field("Email", "")
        phone_field = self._field("Phone", "")
        pw_field = self._field("Password (min 8 chars)", "", password=True, can_reveal_password=True)
        role_drop = ft.Dropdown(
            label="Role",
            value="staff",
            options=[
                ft.dropdown.Option("customer", "Customer"),
                ft.dropdown.Option("staff", "Staff"),
                ft.dropdown.Option("admin", "Admin"),
            ],
            text_size=12, height=52, border=ft.InputBorder.NONE, border_radius=8, filled=True, fill_color=c["soft"],
        )

        def submit(_e: ft.ControlEvent) -> None:
            if len((name_field.value or "").strip()) < 2 or "@" not in (email_field.value or "") or len(pw_field.value or "") < 8:
                self.show_message("Enter valid name, email, and password (min 8 chars).")
                return
            try:
                self.api.create_user({
                    "full_name": (name_field.value or "").strip(),
                    "email": (email_field.value or "").strip(),
                    "phone": (phone_field.value or "").strip() or None,
                    "password": pw_field.value or "",
                    "role": role_drop.value or "customer",
                })
            except ApiError as exc:
                self.show_message(str(exc))
                return
            self.page.pop_dialog()
            self.load_users(force=True)
            self.show_message("Account created.")
            self.refresh()

        self._form_dialog(
            icon=ft.Icons.PERSON_ADD_ALT_1_OUTLINED,
            title="Create account",
            subtitle="Add a customer, staff member or administrator.",
            sections=[
                self._form_section("Account details", [
                    self._form_row(name_field, email_field),
                    self._form_row(phone_field, role_drop),
                    pw_field,
                ], ft.Icons.BADGE_OUTLINED),
            ],
            submit_label="Create account",
            submit=submit,
            width=480,
        )

    def _edit_user_dialog(self, user: dict[str, Any]) -> None:
        c = self.c
        role_drop = ft.Dropdown(
            label="Role",
            value=str(user.get("role", "customer")),
            options=[
                ft.dropdown.Option("customer", "Customer"),
                ft.dropdown.Option("staff", "Staff"),
                ft.dropdown.Option("admin", "Admin"),
            ],
            text_size=12, height=52, border=ft.InputBorder.NONE, border_radius=8, filled=True, fill_color=c["soft"],
        )
        active_switch = ft.Switch(label="Account active", value=bool(user.get("is_active", True)), active_color=c["primary"])
        new_pw = self._field("Reset password (optional, min 8 chars)", "", password=True, can_reveal_password=True)

        def submit(_e: ft.ControlEvent) -> None:
            password = new_pw.value or ""
            if password and len(password) < 8:
                self.show_message("New password must be at least 8 characters.")
                return
            try:
                self.api.update_user(
                    int(user["id"]),
                    {"role": role_drop.value, "is_active": bool(active_switch.value)},
                )
                if password:
                    self.api.reset_user_password(int(user["id"]), password)
            except ApiError as exc:
                self.show_message(str(exc))
                return
            self.page.pop_dialog()
            self.load_users(force=True)
            self.show_message("Account updated.")
            self.refresh()

        self._form_dialog(
            icon=ft.Icons.MANAGE_ACCOUNTS_OUTLINED,
            title="Manage account",
            subtitle=str(user.get("email", "")),
            sections=[
                self._form_section("Access", [
                    ft.Container(
                        padding=12,
                        bgcolor=c["soft"],
                        border_radius=10,
                        content=ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            controls=[
                                ft.Column(spacing=1, controls=[
                                    ft.Text(user.get("full_name", ""), size=12, weight=ft.FontWeight.W_600, color=c["text"]),
                                    ft.Text("Toggle to deactivate or reactivate this account.", size=9.5, color=c["muted"]),
                                ]),
                                active_switch,
                            ],
                        ),
                    ),
                    role_drop,
                ], ft.Icons.SHIELD_OUTLINED),
                self._form_section("Password reset (optional)", [new_pw], ft.Icons.LOCK_RESET),
            ],
            submit_label="Save",
            submit=submit,
            width=400,
        )


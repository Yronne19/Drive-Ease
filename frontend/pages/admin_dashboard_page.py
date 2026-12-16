"""Admin workspace for the DriveEase car rental system.

The screen reads every row from the FastAPI backend. It has no sample data:
bookings, cars, customers and revenue all come from the live API.
"""

from __future__ import annotations

import csv
import datetime
from pathlib import Path
from typing import Any, Callable

import flet as ft

from components.browser import CarBrowser
from components.datetime_fields import DateField, TimeField
from pages.console_page import ConsoleShell
from services.api_client import ApiError
from utils.formatters import money_value, parse_money_input
from utils.validation import (
    contact_phone_error,
    email_error,
    normalize_contact_phone,
    username_error,
)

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
        ("team", "Account management", ft.Icons.MANAGE_ACCOUNTS_OUTLINED),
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
            or query in " ".join(str(p) for p in (car.get("plate_numbers") or [])).lower()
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
                    ("Vehicle", "Plate", "Categories", "Price / day", "Qty", "Availability", "Actions"),
                    rows,
                    (14, 8, 13, 9, 5, 10, 16),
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

    def _availability_label(self, car: dict[str, Any]) -> str:
        total = int(car.get("quantity") or 1)
        raw = car.get("available_units")
        if raw is None:
            raw = total if car.get("is_available", True) else 0
        return f"{max(0, int(raw))}/{total}"

    @staticmethod
    def _plates_label(car: dict[str, Any]) -> str:
        plates = [str(p).strip() for p in (car.get("plate_numbers") or []) if str(p).strip()]
        if not plates and car.get("plate_number"):
            plates = [str(car.get("plate_number"))]
        return ", ".join(plates) or "—"

    def _car_row(self, car: dict[str, Any]) -> list[ft.Control]:
        c = self.c
        name = f"{car.get('brand', '')} {car.get('model', '')}".strip()
        available = self._car_status(car) == "available"
        return [
            ft.Column(spacing=1, controls=[
                self._text(name, bold=True),
                self._text(f"{car.get('year', '—')} · {car.get('transmission', '—')} · {car.get('seats', 0)} seats", size=8.5, muted=True),
            ]),
            self._text(self._plates_label(car)),
            self._text(", ".join(car.get("categories") or [car.get("category", "—")])),
            self._text(f"{self._money(car.get('price_per_day'))} / day"),
            self._text(str(car.get("quantity", 1))),
            ft.Column(spacing=3, controls=[
                self._text(self._availability_label(car), bold=True),
                ft.Row(spacing=6, controls=[
                    ft.Switch(
                        value=bool(car.get("is_available", True)),
                        active_color=c["primary"],
                        on_change=lambda e, item=car: self._toggle_car(item, e),
                    ),
                    self._status_pill(self._car_status(car)),
                ]),
            ]),
            ft.Row(spacing=2, controls=[
                ft.TextButton(
                    "Edit",
                    height=24,
                    on_click=lambda _e, item=car: self._car_dialog(item),
                    style=ft.ButtonStyle(color=c["primary"], padding=ft.Padding.symmetric(horizontal=5)),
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
        initial_quantity = max(1, int(car.get("quantity", 1) or 1))
        existing_plates = [str(plate or "") for plate in (car.get("plate_numbers") or [])]
        if not existing_plates and car.get("plate_number"):
            existing_plates = [str(car.get("plate_number"))]
        plate_state: dict[str, Any] = {"fields": [], "values": existing_plates}
        plate_box = ft.Column(spacing=6, controls=[])
        fields = {
            "brand": self._field("Brand", str(car.get("brand", ""))),
            "model": self._field("Model", str(car.get("model", ""))),
            "year": self._field("Year", str(car.get("year", datetime.date.today().year))),
            "price_per_day": self._field("Price per day (PHP)", str(car.get("price_per_day", ""))),
            "seats": self._field("Seats", str(car.get("seats", 5))),
            "quantity": self._field("Quantity (units of this model)", str(initial_quantity)),
        }

        def rebuild_plate_fields(_event: ft.ControlEvent | None = None) -> None:
            """Show one plate number field for each unit of this model."""
            current = [str(field.value or "") for field in plate_state["fields"]]
            if current:
                plate_state["values"] = current
            try:
                count = int(fields["quantity"].value or 1)
            except (TypeError, ValueError):
                count = initial_quantity
            count = max(1, min(20, count))
            values = list(plate_state["values"])
            new_fields: list[ft.TextField] = []
            for index in range(count):
                value = values[index] if index < len(values) else ""
                label = f"Plate number {index + 1}" + (" (main)" if index == 0 else "")
                new_fields.append(self._field(label, value))
            plate_state["fields"] = new_fields
            plate_box.controls = [
                *new_fields,
                ft.Text(
                    "Each unit of this model needs its own plate number. All plates must be unique.",
                    size=9,
                    color=c["muted"],
                ),
            ]
            try:
                if plate_box.page is not None:
                    plate_box.update()
            except RuntimeError:
                pass

        fields["quantity"].on_change = rebuild_plate_fields
        rebuild_plate_fields()
        existing_categories = list(
            car.get("categories") or ([car.get("category")] if car.get("category") else [])
        )
        primary_category = str(car.get("category", CAR_CATEGORIES[0]))
        extra_categories = {
            item: ft.Checkbox(
                label=item,
                value=item in existing_categories and item != primary_category,
            )
            for item in CAR_CATEGORIES
            if item != primary_category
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
        photo_slots = (
            ("main", "Main photo"),
            ("front", "Front photo"),
            ("side", "Side photo"),
            ("trunk", "Trunk photo"),
            ("interior", "Interior photo"),
        )
        image_state: dict[str, Any] = {"files": {}}
        gallery = {
            str(item.get("label", "")).strip().lower(): item.get("url")
            for item in (car.get("image_gallery") or [])
            if isinstance(item, dict)
        }
        existing_main = self.api.resolve_image_url(car.get("image_url")) if car else None
        photo_cards: list[ft.Control] = []
        for key, label in photo_slots:
            existing_for_slot = None
            if key == "main":
                existing_for_slot = existing_main
            elif gallery.get(key) or gallery.get(label.lower()):
                existing_for_slot = self.api.resolve_image_url(
                    gallery.get(key) or gallery.get(label.lower())
                )
            preview = ft.Container(
                height=86,
                border_radius=8,
                bgcolor=c["soft"],
                alignment=ft.Alignment(0, 0),
                clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                content=(
                    ft.Image(src=existing_for_slot, fit=ft.BoxFit.COVER, expand=True)
                    if existing_for_slot
                    else ft.Icon(ft.Icons.ADD_PHOTO_ALTERNATE_OUTLINED, size=26, color=c["muted"])
                ),
            )
            choose_label = ft.Text(
                "Change" if existing_for_slot else "Choose", size=9, color=c["primary"],
                weight=ft.FontWeight.W_600,
            )

            async def pick_photo(
                _e: ft.ControlEvent, slot_key: str = key, slot_label: str = label,
                slot_preview: ft.Container = preview, slot_button: ft.Text = choose_label,
            ) -> None:
                files = await self.car_image_picker.pick_files(
                    dialog_title=f"Choose {slot_label.lower()}",
                    file_type=ft.FilePickerFileType.CUSTOM,
                    allowed_extensions=["png", "jpg", "jpeg", "webp"],
                    allow_multiple=False,
                    with_data=True,
                    compression_quality=85,
                )
                if not files:
                    return
                image = files[0]
                if image.size > 5 * 1024 * 1024:
                    self.show_message(f"{image.name} is larger than 5 MB. Choose a smaller image.")
                    return
                if not image.bytes:
                    self.show_message(f"The selected image {image.name} could not be read.")
                    return
                image_state["files"][slot_key] = {"name": image.name, "bytes": image.bytes}
                slot_preview.content = ft.Image(
                    src=image.bytes, fit=ft.BoxFit.COVER, expand=True
                )
                slot_button.value = "Change"
                self.page.update()

            photo_cards.append(
                ft.Container(
                    col={"xs": 12, "sm": 6},
                    padding=8,
                    bgcolor=c["card"],
                    border=ft.Border.all(1, c["border"]),
                    border_radius=10,
                    content=ft.Column(spacing=6, controls=[
                        preview,
                        ft.Row(spacing=6, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                            ft.Text(label, size=10, color=c["text"], expand=True,
                                    weight=ft.FontWeight.W_600),
                            ft.TextButton(
                                content=choose_label,
                                height=24,
                                on_click=pick_photo,
                                style=ft.ButtonStyle(padding=ft.Padding.symmetric(horizontal=4)),
                            ),
                        ]),
                    ]),
                )
            )
        photos_grid = ft.ResponsiveRow(spacing=8, run_spacing=8, controls=photo_cards)

        self._form_dialog(
            icon=ft.Icons.DIRECTIONS_CAR_FILLED if car else ft.Icons.ADD_CIRCLE_OUTLINE,
            title=title,
            subtitle="Photo, details and daily rate for the browse-cars page.",
            sections=[
                self._form_section("Photos", [
                    photos_grid,
                    ft.Text(
                        "Add a main, front, side, trunk and interior photo. Photos upload when you save.",
                        size=9, color=c["muted"],
                    ),
                ], ft.Icons.PHOTO_CAMERA_OUTLINED),
                self._form_section("Vehicle details", [
                    self._form_row(fields["brand"], fields["model"]),
                    self._form_row(fields["year"], fields["seats"]),
                    fields["quantity"],
                    plate_box,
                ], ft.Icons.DIRECTIONS_CAR_OUTLINED),
                self._form_section("Pricing & type", [
                    self._form_row(fields["price_per_day"], category),
                    ft.Text(
                        "Extra categories (cars under ₱2,500 and the most comfortable cars get their categories automatically):",
                        size=9,
                        color=c["muted"],
                    ),
                    ft.Row(spacing=10, run_spacing=4, wrap=True, controls=list(extra_categories.values())),
                    transmission,
                    ft.Text(
                        "Tip: name photos with their angle (front, side, rear, trunk, interior, dashboard) for automatic gallery labels.",
                        size=9, color=c["muted"],
                    ),
                ], ft.Icons.PAYMENTS_OUTLINED),
            ],
            submit_label="Save vehicle",
            submit=lambda _e: self._save_car(
                car or None, fields, category, transmission, image_state, extra_categories, plate_state
            ),
            width=500,
        )

    def _save_car(
        self,
        car: dict[str, Any] | None,
        fields: dict[str, ft.TextField],
        category: ft.Dropdown,
        transmission: ft.Dropdown,
        image_state: dict[str, Any] | None = None,
        extra_categories: dict[str, ft.Checkbox] | None = None,
        plate_state: dict[str, Any] | None = None,
    ) -> None:
        brand = (fields["brand"].value or "").strip()
        model = (fields["model"].value or "").strip()
        if len(brand) < 2 or not model:
            self.show_message("Enter a brand and a model.")
            return
        try:
            year = int(fields["year"].value or 0)
            seats = int(fields["seats"].value or 0)
            quantity = int(fields["quantity"].value or 0)
            price = parse_money_input(fields["price_per_day"].value)
            if price is None:
                raise ValueError
        except ValueError:
            self.show_message("Year, seats, quantity and price must be numbers.")
            return
        if year < 1990 or price <= 0 or seats < 1 or quantity < 1:
            self.show_message("Check the year, seats, quantity and daily price.")
            return
        plate_fields = (plate_state or {}).get("fields", [])
        plates = [str(field.value or "").strip().upper() for field in plate_fields]
        if len(plates) != quantity or any(len(plate) < 3 for plate in plates):
            self.show_message(f"Enter one plate number for each of the {quantity} unit(s).")
            return
        if len(set(plates)) != len(plates):
            self.show_message("Each unit needs its own unique plate number.")
            return
        plate = plates[0]
        payload = {
            "brand": brand,
            "model": model,
            "year": year,
            "plate_number": plate,
            "plate_numbers": plates,
            "price_per_day": price,
            "category": category.value or CAR_CATEGORIES[0],
            "categories": [
                name for name, box in (extra_categories or {}).items() if box.value
            ],
            "quantity": quantity,
            "transmission": transmission.value or TRANSMISSIONS[0],
            "seats": seats,
        }
        if not car:
            payload["is_available"] = True
        try:
            if car:
                saved = self.api.update_car(int(car["id"]), payload)
            else:
                saved = self.api.create_car(payload)
        except ApiError as exc:
            self.show_message(str(exc))
            return
        selected_photos = (image_state or {}).get("files", {})
        if selected_photos:
            try:
                for slot_key in ("main", "front", "side", "trunk", "interior"):
                    photo = selected_photos.get(slot_key) if isinstance(selected_photos, dict) else None
                    if not photo:
                        continue
                    filename = str(photo.get("name") or f"{slot_key}.jpg")
                    self.api.upload_car_gallery_image(
                        int(saved["id"]), filename, photo["bytes"], slot_key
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
                bookable=False,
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
        self.page.show_dialog(self._dialog_shell(
            title=ft.Text("Remove this vehicle?", color=c["text"], weight=ft.FontWeight.BOLD, no_wrap=False),
            content=ft.Container(
                width=self._dialog_width(420),
                content=ft.Text(
                    f"{name} ({car.get('plate_number', '')}) will be removed from the fleet. "
                    "Existing reservations keep their record.",
                    size=11,
                    color=c["muted"],
                    no_wrap=False,
                ),
            ),
            actions=[
                ft.TextButton("Keep vehicle", on_click=lambda _e: self.page.pop_dialog()),
                ft.FilledButton(
                    "Remove vehicle",
                    on_click=lambda _e: self._delete_car(car),
                    style=ft.ButtonStyle(bgcolor=c["danger_text"], color="#FFFFFF", shape=ft.RoundedRectangleBorder(radius=8)),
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
        units = max(1, int(record.get("quantity") or 1))
        car_label = (
            f"{car.get('brand', '')} {car.get('model', '')} ({car.get('plate_number', '')})"
            f" · {units} unit(s)"
        ).strip()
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
        total_units = max(1, int(car.get("quantity") or 1))
        car_id = int(car["id"])
        in_service = sum(
            max(1, int(rec.get("quantity") or 1))
            for rec in self.maintenance_records
            if int(rec.get("car_id") or 0) == car_id
            and str(rec.get("status", "")).lower() != "completed"
        )
        if car.get("available_units") is not None:
            max_units = max(0, int(car.get("available_units") or 0))
        else:
            on_rent = int(car.get("rented_units") or 0)
            max_units = max(0, total_units - in_service - on_rent)
        if max_units <= 0:
            self.show_message("All units of this car are on rent or already in service.")
            return
        title_field = self._field("Service title (e.g. PMS / Tire change)", "")
        qty_field = self._field(f"Units to service (1 to {max_units})", "1")
        desc_field = self._field("Notes / scope of work", "")
        cost_field = self._field("Estimated cost (PHP)", "0.00")
        error_text = ft.Text("", size=10, color=c["danger_text"])

        def fail(message: str) -> None:
            error_text.value = message
            self.page.update()

        def submit(_e: ft.ControlEvent) -> None:
            title = (title_field.value or "").strip()
            if len(title) < 2:
                fail("Enter a service title.")
                return
            try:
                units = int(qty_field.value or 0)
            except (TypeError, ValueError):
                fail("Units to service must be a whole number.")
                return
            if units < 1 or units > max_units:
                fail(f"Enter between 1 and {max_units} unit(s) to service.")
                return
            try:
                cost = parse_money_input(cost_field.value)
                if cost is None:
                    raise ValueError
            except ValueError:
                fail("Cost must be a valid number.")
                return
            try:
                self.api.create_maintenance({
                    "car_id": car_id,
                    "title": title,
                    "quantity": units,
                    "description": (desc_field.value or "").strip() or None,
                    "cost": max(0, cost),
                    "status": "in_progress",
                })
            except ApiError as exc:
                fail(str(exc))
                return
            self.page.pop_dialog()
            self.load_cars(force=True)
            self.load_maintenance(force=True)
            self.show_message(f"{units} unit(s) marked as in service.")
            self.refresh()

        self._form_dialog(
            icon=ft.Icons.BUILD_OUTLINED,
            title="Log maintenance",
            subtitle=f"{car.get('brand', '')} {car.get('model', '')} · {car.get('plate_number', '')} · {in_service}/{total_units} in service",
            sections=[
                self._form_section("Service", [
                    title_field,
                    qty_field,
                    cost_field,
                    desc_field,
                    error_text,
                ], ft.Icons.HANDYMAN_OUTLINED),
                ft.Container(
                    padding=10,
                    bgcolor=self.c["soft"],
                    border_radius=8,
                    content=ft.Text(
                        f"Choose how many of the {total_units} unit(s) to service. "
                        "Units on rent or in service cannot be booked.",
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
                "Real-time Philippine payment ledger across Cash, GCash, and Credit Card.",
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
            "card": "Credit Card",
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
                ft.dropdown.Option("damage_fee", "Damage / other fee"),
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
        average_days = (
            max(0, round(sum(self._days(item) for item in completed) / len(completed)))
            if completed else 0
        )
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
                ("Average duration", f"{average_days} day{'s' if average_days != 1 else ''}", "Per reservation", None),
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

    # ---------- account management ----------

    ROLE_OPTIONS = (
        ("customer", "Customer"),
        ("staff", "Staff"),
        ("admin", "Admin"),
    )
    ROLE_FILTERS = (("all", "All roles"), *ROLE_OPTIONS)
    STATUS_OPTIONS = (
        ("active", "Active"),
        ("suspended", "Suspended"),
        ("inactive", "Inactive"),
    )
    STATUS_FILTERS = (("all", "All statuses"), *STATUS_OPTIONS)

    def team(self) -> None:
        c = self.c
        self.load_users(force=True)
        query = self.search_text.strip().lower()
        role_filter = getattr(self, "account_role_filter", "all")
        status_filter = getattr(self, "account_status_filter", "all")
        filtered: list[dict[str, Any]] = []
        for user in self.users:
            if role_filter != "all" and str(user.get("role", "")).lower() != role_filter:
                continue
            if status_filter != "all" and self._user_status_key(user) != status_filter:
                continue
            if query:
                haystack = " ".join(
                    str(user.get(key) or "")
                    for key in (
                        "full_name", "username", "email", "phone",
                        "address", "role", "status",
                    )
                ).lower()
                if query not in haystack:
                    continue
            filtered.append(user)
        rows = [self._team_row(user) for user in filtered]
        counts = {
            "admin": sum(1 for user in self.users if user.get("role") == "admin"),
            "staff": sum(1 for user in self.users if user.get("role") == "staff"),
            "customer": sum(1 for user in self.users if user.get("role") == "customer"),
        }
        active_count = sum(1 for user in self.users if self._user_status_key(user) == "active")
        filter_controls: list[ft.Control] = [
            self._search_box("Search name, username, email, phone or address", self._set_search, width=280),
            self._account_filter_dropdown("Role", role_filter, self.ROLE_FILTERS, self._set_account_role_filter),
            self._account_filter_dropdown("Status", status_filter, self.STATUS_FILTERS, self._set_account_status_filter),
        ]
        if query or role_filter != "all" or status_filter != "all":
            filter_controls.append(ft.TextButton(
                content=ft.Text("Clear filters", size=10, color=c["primary"], weight=ft.FontWeight.W_600),
                height=34,
                on_click=lambda _e: self._clear_account_filters(),
            ))
        self._mount(self._screen("Account management", [
            self._heading(
                "Account management",
                "View, create, edit, and manage customer, staff, and admin accounts.",
                "＋ New account",
                lambda _e: self._add_user_dialog(),
            ),
            self._metric_cards([
                ("Accounts", str(len(self.users)), f"{active_count} active", None),
                ("Admins", str(counts["admin"]), "Full workspace access", None),
                ("Staff", str(counts["staff"]), "Operations access", None),
                ("Customers", str(counts["customer"]), "Client accounts", None),
            ]),
            self._surface(ft.Column(spacing=12, controls=[
                self._card_title(
                    "Accounts",
                    subtitle=f"Showing {len(filtered)} of {len(self.users)} registered accounts.",
                ),
                ft.Row(spacing=10, run_spacing=8, wrap=True, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=filter_controls),
                self._table(
                    ("Name", "Email", "Contact", "Role", "Status", "Joined", "Actions"),
                    rows,
                    (15, 18, 10, 8, 8, 9, 15),
                    empty_text="No accounts match these filters.",
                ),
            ])),
        ]))

    def _set_account_role_filter(self, key: str) -> None:
        self.account_role_filter = key
        self.refresh()

    def _set_account_status_filter(self, key: str) -> None:
        self.account_status_filter = key
        self.refresh()

    def _clear_account_filters(self) -> None:
        self.search_text = ""
        self.account_role_filter = "all"
        self.account_status_filter = "all"
        self.refresh()

    def _account_filter_dropdown(
        self,
        label: str,
        value: str,
        options: tuple[tuple[str, str], ...],
        on_select: Callable[[str], None],
    ) -> ft.Dropdown:
        c = self.c

        def changed(event: ft.ControlEvent) -> None:
            selected = getattr(event, "data", None)
            if not isinstance(selected, str) or not selected:
                selected = getattr(getattr(event, "control", None), "value", value)
            if selected:
                on_select(str(selected))

        return ft.Dropdown(
            label=label,
            value=value,
            options=[ft.dropdown.Option(key, text) for key, text in options],
            width=155,
            height=36,
            text_size=10,
            border=ft.InputBorder.NONE,
            border_radius=7,
            filled=True,
            fill_color=c["soft"],
            on_select=changed,
        )

    def _account_dropdown(
        self,
        label: str,
        value: str,
        options: tuple[tuple[str, str], ...],
        disabled: bool = False,
    ) -> ft.Dropdown:
        c = self.c
        return ft.Dropdown(
            label=label,
            value=value,
            options=[ft.dropdown.Option(key, text) for key, text in options],
            disabled=disabled,
            text_size=12,
            height=52,
            border=ft.InputBorder.NONE,
            border_radius=8,
            filled=True,
            fill_color=c["soft"],
        )

    def _account_button(self, label: str, color: str, handler: Callable) -> ft.TextButton:
        return ft.TextButton(
            content=ft.Text(label, size=9.5, color=color, weight=ft.FontWeight.W_600),
            height=24,
            on_click=handler,
            style=ft.ButtonStyle(padding=ft.Padding.symmetric(horizontal=4)),
        )

    def _team_row(self, user: dict[str, Any]) -> list[ft.Control]:
        c = self.c
        user_id = int(user.get("id") or 0)
        current_id = int(self.current_user.get("id") or 0)
        username = str(user.get("username") or "").strip()
        actions: list[ft.Control] = [
            self._account_button("View", c["primary"], lambda _e, u=user: self._view_user_profile(u)),
            self._account_button("Manage", c["primary"], lambda _e, u=user: self._edit_user_dialog(u)),
        ]
        if user_id != current_id:
            actions.append(self._account_button(
                "Delete", c["danger_text"], lambda _e, u=user: self._confirm_delete_user(u)
            ))
        return [
            ft.Column(spacing=1, controls=[
                self._text(user.get("full_name", "—"), bold=True),
                self._text(f"@{username}" if username else "No username", size=8.5, muted=True),
            ]),
            self._text(user.get("email", "—")),
            self._text(user.get("phone") or "—", muted=True),
            self._text(str(user.get("role", "—")).title()),
            self._status_pill(self._user_status_key(user)),
            self._text(self._date_text(user.get("created_at")), muted=True),
            ft.Row(spacing=0, controls=actions),
        ]

    def _account_detail_row(self, label: str, value: Any) -> ft.Container:
        c = self.c
        text_value = str(value) if value not in (None, "") else "—"
        return ft.Container(
            padding=ft.Padding.symmetric(vertical=6),
            border=ft.Border.only(bottom=ft.BorderSide(1, c["border"])),
            content=ft.Row(
                vertical_alignment=ft.CrossAxisAlignment.START,
                spacing=10,
                controls=[
                    ft.Text(label, size=10, color=c["muted"], width=120),
                    ft.Text(text_value, size=11, color=c["text"], expand=True, no_wrap=False),
                ],
            ),
        )

    def _view_user_profile(self, user: dict[str, Any]) -> None:
        c = self.c
        try:
            fresh = self.api.get_user(int(user["id"]))
            if fresh:
                user = fresh
        except ApiError as exc:
            self.show_message(str(exc))
            return
        username = str(user.get("username") or "").strip()
        status_label = self._user_status_key(user).title()
        details = [
            self._account_detail_row("Account ID", f"#{user.get('id')}"),
            self._account_detail_row("Full name", user.get("full_name")),
            self._account_detail_row("Username", f"@{username}" if username else "Not set"),
            self._account_detail_row("Email address", user.get("email")),
            self._account_detail_row("Contact number", user.get("phone")),
            self._account_detail_row("Address", user.get("address") or "Not provided"),
            self._account_detail_row("Account role", str(user.get("role", "—")).title()),
            self._account_detail_row("Account status", status_label),
            self._account_detail_row("Registration date", self._date_text(user.get("created_at"))),
        ]

        def reset_password(_e: ft.ControlEvent) -> None:
            self.page.pop_dialog()
            self._reset_password_dialog(user)

        def edit_account(_e: ft.ControlEvent) -> None:
            self.page.pop_dialog()
            self._edit_user_dialog(user)

        self.page.show_dialog(ft.AlertDialog(
            modal=True,
            scrollable=False,
            bgcolor=c["card"],
            shape=ft.RoundedRectangleBorder(radius=16),
            inset_padding=16,
            title_padding=ft.Padding.only(left=20, right=20, top=18, bottom=4),
            content_padding=ft.Padding.only(left=20, right=20, top=4, bottom=4),
            actions_padding=ft.Padding.only(left=20, right=20, top=4, bottom=16),
            actions_alignment=ft.MainAxisAlignment.END,
            title=self._dialog_title(
                ft.Icons.ACCOUNT_CIRCLE_OUTLINED,
                str(user.get("full_name") or "Account profile"),
                f"Account #{user.get('id')} · {str(user.get('role', '')).title()}",
            ),
            content=ft.Container(
                width=self._dialog_width(470),
                max_height=self._dialog_max_height(),
                content=ft.Column(
                    tight=True,
                    spacing=14,
                    scroll=ft.ScrollMode.AUTO,
                    controls=[
                        self._account_info_card(user),
                        self._form_section(
                            "Account details",
                            [ft.Column(spacing=0, controls=details)],
                            ft.Icons.BADGE_OUTLINED,
                        ),
                    ],
                ),
            ),
            actions=[
                ft.TextButton("Reset password", on_click=reset_password),
                ft.TextButton("Close", on_click=lambda _e: self.page.pop_dialog()),
                ft.FilledButton(
                    "Edit account",
                    on_click=edit_account,
                    style=ft.ButtonStyle(
                        bgcolor=c["accent"],
                        color=c["on_accent"],
                        shape=ft.RoundedRectangleBorder(radius=8),
                    ),
                ),
            ],
        ))

    def _add_user_dialog(self) -> None:
        c = self.c
        name_field = self._field("Full name", "")
        username_field = self._field("Username (optional, auto from email)", "")
        email_field = self._field("Email address", "")
        phone_field = self._field("Contact number (09XXXXXXXXX)", "")
        address_field = self._field("Address (optional)", "")
        role_drop = self._account_dropdown("Role", "staff", self.ROLE_OPTIONS)
        pw_field = self._field("Password (min 8 chars)", "", password=True, can_reveal_password=True)
        confirm_field = self._field("Confirm password", "", password=True, can_reveal_password=True)
        error_text = ft.Text("", size=10, color=c["danger_text"], no_wrap=False)

        def fail(message: str) -> None:
            error_text.value = message
            try:
                if error_text.page is not None:
                    error_text.update()
            except RuntimeError:
                pass
            self.page.update()

        def submit(_e: ft.ControlEvent) -> None:
            full_name = " ".join((name_field.value or "").split())
            username = (username_field.value or "").strip().lower()
            email = (email_field.value or "").strip().lower()
            phone_raw = phone_field.value or ""
            address = (address_field.value or "").strip() or None
            password = pw_field.value or ""
            confirm = confirm_field.value or ""
            if len(full_name) < 2:
                fail("Enter the account holder's full name.")
                return
            username_message = username_error(username, required=False)
            if username_message:
                fail(username_message)
                return
            email_message = email_error(email)
            if email_message:
                fail(f"Email: {email_message.lower()}.")
                return
            phone_message = contact_phone_error(phone_raw)
            if phone_message:
                fail(f"Contact number: {phone_message.lower()}.")
                return
            if len(password) < 8:
                fail("Password must be at least 8 characters.")
                return
            if password != confirm:
                fail("Passwords do not match.")
                return
            try:
                self.api.create_user({
                    "full_name": full_name,
                    "username": username or None,
                    "email": email,
                    "phone": normalize_contact_phone(phone_raw) or None,
                    "address": address,
                    "password": password,
                    "role": role_drop.value or "staff",
                })
            except ApiError as exc:
                fail(str(exc))
                return
            self.page.pop_dialog()
            self.load_users(force=True)
            self.show_message(f"{role_drop.value.title()} account created for {full_name}.")
            self.refresh()

        self._form_dialog(
            icon=ft.Icons.PERSON_ADD_ALT_1_OUTLINED,
            title="Create account",
            subtitle="Add a staff, customer or administrator account.",
            sections=[
                self._form_section("Account details", [
                    self._form_row(name_field, username_field),
                    self._form_row(email_field, phone_field),
                    address_field,
                ], ft.Icons.BADGE_OUTLINED),
                self._form_section("Role & password", [
                    role_drop,
                    self._form_row(pw_field, confirm_field),
                ], ft.Icons.SHIELD_OUTLINED),
                error_text,
            ],
            submit_label="Create account",
            submit=submit,
            width=520,
        )

    def _edit_user_dialog(self, user: dict[str, Any]) -> None:
        c = self.c
        is_self = int(user.get("id") or 0) == int(self.current_user.get("id") or 0)
        name_field = self._field("Full name", str(user.get("full_name") or ""))
        username_field = self._field("Username", str(user.get("username") or ""))
        email_field = self._field("Email address", str(user.get("email") or ""))
        phone_field = self._field("Contact number (09XXXXXXXXX)", str(user.get("phone") or ""))
        address_field = self._field("Address (optional)", str(user.get("address") or ""))
        role_drop = self._account_dropdown(
            "Role", str(user.get("role") or "customer"), self.ROLE_OPTIONS, disabled=is_self
        )
        status_drop = self._account_dropdown(
            "Account status", self._user_status_key(user), self.STATUS_OPTIONS, disabled=is_self
        )
        new_pw = self._field("New password (optional)", "", password=True, can_reveal_password=True)
        confirm_pw = self._field("Confirm new password", "", password=True, can_reveal_password=True)
        error_text = ft.Text("", size=10, color=c["danger_text"], no_wrap=False)

        def fail(message: str) -> None:
            error_text.value = message
            try:
                if error_text.page is not None:
                    error_text.update()
            except RuntimeError:
                pass
            self.page.update()

        def submit(_e: ft.ControlEvent) -> None:
            full_name = " ".join((name_field.value or "").split())
            username = (username_field.value or "").strip().lower()
            email = (email_field.value or "").strip().lower()
            phone_raw = phone_field.value or ""
            address = (address_field.value or "").strip() or None
            password = new_pw.value or ""
            confirm = confirm_pw.value or ""
            if len(full_name) < 2:
                fail("Enter the account holder's full name.")
                return
            username_message = username_error(username, required=True)
            if username_message:
                fail(username_message)
                return
            email_message = email_error(email)
            if email_message:
                fail(f"Email: {email_message.lower()}.")
                return
            phone_message = contact_phone_error(phone_raw)
            if phone_message:
                fail(f"Contact number: {phone_message.lower()}.")
                return
            if password:
                if len(password) < 8:
                    fail("New password must be at least 8 characters.")
                    return
                if password != confirm:
                    fail("New passwords do not match.")
                    return
            payload: dict[str, Any] = {
                "full_name": full_name,
                "username": username,
                "email": email,
                "phone": normalize_contact_phone(phone_raw) or None,
                "address": address,
            }
            if not is_self:
                payload["role"] = role_drop.value or user.get("role") or "customer"
                payload["status"] = status_drop.value or self._user_status_key(user)
            reset_done = False
            try:
                self.api.update_user(int(user["id"]), payload)
                if password:
                    self.api.reset_user_password(int(user["id"]), password)
                    reset_done = True
            except ApiError as exc:
                fail(str(exc))
                return
            self.page.pop_dialog()
            self.load_users(force=True)
            message = "Account updated."
            if reset_done:
                message += " Password was reset."
            self.show_message(message)
            self.refresh()

        sections: list[ft.Control] = [
            self._account_info_card(
                user,
                "Your own role and status are locked." if is_self else "",
            ),
            self._form_section("Account information", [
                self._form_row(name_field, username_field),
                self._form_row(email_field, phone_field),
                address_field,
            ], ft.Icons.BADGE_OUTLINED),
            self._form_section("Role & access", [
                self._form_row(role_drop, status_drop),
                ft.Text(
                    "Active accounts can sign in. Suspended accounts are blocked until reactivated. "
                    "Inactive accounts cannot sign in but stay in the records.",
                    size=9, color=c["muted"], no_wrap=False,
                ),
            ], ft.Icons.SHIELD_OUTLINED),
            self._form_section("Password reset (optional)", [
                self._form_row(new_pw, confirm_pw),
                ft.Text("Leave both password fields blank to keep the current password.", size=9, color=c["muted"], no_wrap=False),
            ], ft.Icons.LOCK_RESET),
            error_text,
        ]
        self._form_dialog(
            icon=ft.Icons.MANAGE_ACCOUNTS_OUTLINED,
            title="Manage account",
            subtitle=f"@{username_field.value} · {email_field.value}",
            sections=sections,
            submit_label="Save changes",
            submit=submit,
            width=540,
        )

    def _reset_password_dialog(self, user: dict[str, Any]) -> None:
        c = self.c
        new_pw = self._field("New password (min 8 chars)", "", password=True, can_reveal_password=True)
        confirm_pw = self._field("Confirm new password", "", password=True, can_reveal_password=True)
        error_text = ft.Text("", size=10, color=c["danger_text"], no_wrap=False)

        def fail(message: str) -> None:
            error_text.value = message
            try:
                if error_text.page is not None:
                    error_text.update()
            except RuntimeError:
                pass
            self.page.update()

        def submit(_e: ft.ControlEvent) -> None:
            first = new_pw.value or ""
            second = confirm_pw.value or ""
            if len(first) < 8:
                fail("New password must be at least 8 characters.")
                return
            if first != second:
                fail("New passwords do not match.")
                return
            try:
                self.api.reset_user_password(int(user["id"]), first)
            except ApiError as exc:
                fail(str(exc))
                return
            self.page.pop_dialog()
            self.show_message(f"Password reset for {user.get('full_name', 'account')}.")

        self._form_dialog(
            icon=ft.Icons.LOCK_RESET,
            title="Reset password",
            subtitle="Set a new password for this account.",
            sections=[
                self._account_info_card(user),
                self._form_section("New password", [
                    new_pw,
                    confirm_pw,
                ], ft.Icons.LOCK_RESET),
                error_text,
            ],
            submit_label="Reset password",
            submit=submit,
            width=430,
        )

    def _confirm_delete_user(self, user: dict[str, Any]) -> None:
        c = self.c
        if int(user.get("id") or 0) == int(self.current_user.get("id") or 0):
            self.show_message("You cannot delete your own account.")
            return
        name = str(user.get("full_name") or "this account")
        self.page.show_dialog(ft.AlertDialog(
            modal=True,
            scrollable=False,
            bgcolor=c["card"],
            shape=ft.RoundedRectangleBorder(radius=16),
            inset_padding=16,
            title_padding=ft.Padding.only(left=20, right=20, top=18, bottom=4),
            content_padding=ft.Padding.only(left=20, right=20, top=4, bottom=4),
            actions_padding=ft.Padding.only(left=20, right=20, top=4, bottom=16),
            actions_alignment=ft.MainAxisAlignment.END,
            title=ft.Text(f"Delete {name}?", color=c["text"], weight=ft.FontWeight.BOLD, no_wrap=False),
            content=ft.Container(
                width=self._dialog_width(420),
                content=ft.Column(tight=True, spacing=10, controls=[
                    self._account_info_card(user),
                    ft.Text(
                        "Accounts without booking or payment records are deleted permanently. "
                        "Accounts with history are deactivated instead so bookings and payments stay safe. "
                        "This action cannot be undone.",
                        size=10.5, color=c["muted"], no_wrap=False,
                    ),
                ]),
            ),
            actions=[
                ft.TextButton("Keep account", on_click=lambda _e: self.page.pop_dialog()),
                ft.FilledButton(
                    "Delete account",
                    on_click=lambda _e: self._delete_user(user),
                    style=ft.ButtonStyle(
                        bgcolor=c["danger_text"], color="#FFFFFF",
                        shape=ft.RoundedRectangleBorder(radius=8),
                    ),
                ),
            ],
        ))

    def _delete_user(self, user: dict[str, Any]) -> None:
        try:
            result = self.api.delete_user(int(user["id"]))
        except ApiError as exc:
            self.page.pop_dialog()
            self.show_message(str(exc))
            return
        self.page.pop_dialog()
        self.load_users(force=True)
        message = result.get("message") if isinstance(result, dict) else None
        self.show_message(message or "Account removed.")
        self.refresh()


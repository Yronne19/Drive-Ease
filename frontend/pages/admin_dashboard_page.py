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

from pages.console_page import ConsoleShell
from services.api_client import ApiError
from utils.formatters import money_value, parse_money_input

CAR_CATEGORIES = ("Sedan", "SUV", "Van", "Pickup", "Hatchback", "Luxury")
TRANSMISSIONS = ("Automatic", "Manual")


class AdminDashboard(ConsoleShell):
    """Workspace for the administrator of the rental business."""

    TITLE = "DriveEase | Admin Dashboard"
    NAV = (
        ("overview", "Overview", ft.Icons.GRID_VIEW),
        ("reservations", "Reservations", ft.Icons.CALENDAR_MONTH),
        ("fleet", "Fleet management", ft.Icons.DIRECTIONS_CAR_FILLED),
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

    def _new_booking_info(self) -> None:
        from utils.models import ADD_ONS, LOCATIONS

        c = self.c
        self.load_users(force=True)
        self.load_cars(force=True)
        customers = [u for u in self.users if u.get("is_active")]
        available_cars = [car for car in self.cars if car.get("is_available")]
        if not customers or not available_cars:
            self.show_message("Need at least one active account and one available vehicle.")
            return

        customer_drop = ft.Dropdown(
            label="Customer",
            value=str(customers[0]["id"]),
            options=[
                ft.dropdown.Option(str(u["id"]), f"{u.get('full_name', '')} ({u.get('email', '')})")
                for u in customers
            ],
            text_size=12, height=52, border=ft.InputBorder.NONE, border_radius=8, filled=True, fill_color=c["soft"],
        )
        car_drop = ft.Dropdown(
            label="Vehicle",
            value=str(available_cars[0]["id"]),
            options=[
                ft.dropdown.Option(
                    str(car["id"]),
                    f"{car.get('brand', '')} {car.get('model', '')} ({car.get('plate_number', '')}) · {self._money(car.get('price_per_day'))}/day",
                )
                for car in available_cars
            ],
            text_size=12, height=52, border=ft.InputBorder.NONE, border_radius=8, filled=True, fill_color=c["soft"],
        )
        today = datetime.date.today()
        start_field = self._field("Pick-up date (YYYY-MM-DD)", today.isoformat())
        end_field = self._field("Return date (YYYY-MM-DD)", (today + datetime.timedelta(days=2)).isoformat())
        pickup_drop = ft.Dropdown(
            label="Pick-up branch",
            value=LOCATIONS[0],
            options=[ft.dropdown.Option(loc) for loc in LOCATIONS],
            text_size=12, height=52, border=ft.InputBorder.NONE, border_radius=8, filled=True, fill_color=c["soft"],
        )
        dropoff_drop = ft.Dropdown(
            label="Return branch",
            value=LOCATIONS[0],
            options=[ft.dropdown.Option(loc) for loc in LOCATIONS],
            text_size=12, height=52, border=ft.InputBorder.NONE, border_radius=8, filled=True, fill_color=c["soft"],
        )
        addon_checks = {
            addon.key: ft.Checkbox(label=f"{addon.label} (+{self._money(addon.daily_price)}/day)", value=addon.key == "insurance")
            for addon in ADD_ONS
        }
        note_field = self._field("Walk-in / desk note (optional)", "")

        def submit(_e: ft.ControlEvent) -> None:
            try:
                res = self.api.create_reservation({
                    "customer_id": int(customer_drop.value or customers[0]["id"]),
                    "car_id": int(car_drop.value or available_cars[0]["id"]),
                    "start_date": (start_field.value or "").strip(),
                    "end_date": (end_field.value or "").strip(),
                    "pickup_location": pickup_drop.value or LOCATIONS[0],
                    "dropoff_location": dropoff_drop.value or LOCATIONS[0],
                    "addons": [k for k, box in addon_checks.items() if box.value],
                    "internal_note": (note_field.value or "").strip() or None,
                })
            except ApiError as exc:
                self.show_message(str(exc))
                return
            self.page.pop_dialog()
            self.load_reservations(force=True)
            self.show_message(f"Walk-in booking {res.get('reference', '')} created.")
            self.refresh()

        self.page.show_dialog(ft.AlertDialog(
            modal=True,
            bgcolor=c["card"],
            title=ft.Text("Create walk-in booking", color=c["text"]),
            content=ft.Container(
                width=540,
                content=ft.Column(tight=True, spacing=10, controls=[
                    customer_drop,
                    car_drop,
                    ft.ResponsiveRow(spacing=10, controls=[
                        ft.Container(col={"xs": 12, "sm": 6}, content=start_field),
                        ft.Container(col={"xs": 12, "sm": 6}, content=end_field),
                        ft.Container(col={"xs": 12, "sm": 6}, content=pickup_drop),
                        ft.Container(col={"xs": 12, "sm": 6}, content=dropoff_drop),
                    ]),
                    ft.Column(spacing=2, controls=list(addon_checks.values())),
                    note_field,
                ]),
            ),
            actions=[
                ft.TextButton("Cancel", on_click=lambda _e: self.page.pop_dialog()),
                ft.FilledButton("Create booking", on_click=submit, style=ft.ButtonStyle(bgcolor=c["accent"], color=c["on_accent"])),
            ],
        ))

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
                self._status_pill("available" if available else "rented"),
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
            "price_per_day": self._field("Price per day", str(car.get("price_per_day", ""))),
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
        dialog = ft.AlertDialog(
            modal=True,
            bgcolor=c["card"],
            title=ft.Text(title, color=c["text"]),
            content=ft.Container(
                width=520,
                content=ft.Column(tight=True, spacing=10, controls=[
                    ft.ResponsiveRow(spacing=10, controls=[
                        ft.Container(col={"xs": 12, "sm": 6}, content=fields["brand"]),
                        ft.Container(col={"xs": 12, "sm": 6}, content=fields["model"]),
                        ft.Container(col={"xs": 12, "sm": 4}, content=fields["year"]),
                        ft.Container(col={"xs": 12, "sm": 4}, content=fields["seats"]),
                        ft.Container(col={"xs": 12, "sm": 4}, content=fields["price_per_day"]),
                        ft.Container(col={"xs": 12, "sm": 6}, content=category),
                        ft.Container(col={"xs": 12, "sm": 6}, content=transmission),
                        ft.Container(col={"xs": 12}, content=fields["plate_number"]),
                    ]),
                    ft.Text("The plate number must be unique in the fleet.", size=9, color=c["muted"]),
                ]),
            ),
            actions=[
                ft.TextButton("Cancel", on_click=lambda _e: self.page.pop_dialog()),
                ft.FilledButton(
                    "Save vehicle",
                    on_click=lambda _e: self._save_car(car or None, fields, category, transmission),
                    style=ft.ButtonStyle(bgcolor=c["accent"], color=c["on_accent"]),
                ),
            ],
        )
        self.page.show_dialog(dialog)

    def _save_car(
        self,
        car: dict[str, Any] | None,
        fields: dict[str, ft.TextField],
        category: ft.Dropdown,
        transmission: ft.Dropdown,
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
                self.api.update_car(int(car["id"]), payload)
            else:
                self.api.create_car(payload)
        except ApiError as exc:
            self.show_message(str(exc))
            return
        self.page.pop_dialog()
        self.load_cars(force=True)
        self.refresh()
        self.show_message(f"{brand} {model} saved.")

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

        self.page.show_dialog(ft.AlertDialog(
            modal=True,
            bgcolor=c["card"],
            title=ft.Text(f"Log maintenance · {car.get('brand', '')} {car.get('model', '')}", color=c["text"]),
            content=ft.Container(
                width=440,
                content=ft.Column(tight=True, spacing=10, controls=[title_field, cost_field, desc_field]),
            ),
            actions=[
                ft.TextButton("Cancel", on_click=lambda _e: self.page.pop_dialog()),
                ft.FilledButton("Open maintenance", on_click=submit, style=ft.ButtonStyle(bgcolor=c["accent"], color=c["on_accent"])),
            ],
        ))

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

        self.page.show_dialog(ft.AlertDialog(
            modal=True,
            bgcolor=c["card"],
            title=ft.Text("Record payment transaction", color=c["text"]),
            content=ft.Container(
                width=500,
                content=ft.Column(tight=True, spacing=10, controls=[
                    res_drop,
                    ft.ResponsiveRow(spacing=10, controls=[
                        ft.Container(col={"xs": 12, "sm": 6}, content=type_drop),
                        ft.Container(col={"xs": 12, "sm": 6}, content=method_drop),
                        ft.Container(col={"xs": 12, "sm": 6}, content=amount_field),
                        ft.Container(col={"xs": 12, "sm": 6}, content=ref_field),
                    ]),
                    notes_field,
                ]),
            ),
            actions=[
                ft.TextButton("Cancel", on_click=lambda _e: self.page.pop_dialog()),
                ft.FilledButton("Record transaction", on_click=submit, style=ft.ButtonStyle(bgcolor=c["accent"], color=c["on_accent"])),
            ],
        ))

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

        self.page.show_dialog(ft.AlertDialog(
            modal=True,
            bgcolor=c["card"],
            title=ft.Text("Create account", color=c["text"]),
            content=ft.Container(
                width=440,
                content=ft.Column(tight=True, spacing=10, controls=[name_field, email_field, phone_field, pw_field, role_drop]),
            ),
            actions=[
                ft.TextButton("Cancel", on_click=lambda _e: self.page.pop_dialog()),
                ft.FilledButton("Create account", on_click=submit, style=ft.ButtonStyle(bgcolor=c["accent"], color=c["on_accent"])),
            ],
        ))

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

        def submit(_e: ft.ControlEvent) -> None:
            try:
                self.api.update_user(
                    int(user["id"]),
                    {"role": role_drop.value, "is_active": bool(active_switch.value)},
                )
            except ApiError as exc:
                self.show_message(str(exc))
                return
            self.page.pop_dialog()
            self.load_users(force=True)
            self.show_message("Account updated.")
            self.refresh()

        self.page.show_dialog(ft.AlertDialog(
            modal=True,
            bgcolor=c["card"],
            title=ft.Text(f"Manage · {user.get('full_name', '')}", color=c["text"]),
            content=ft.Container(
                width=380,
                content=ft.Column(tight=True, spacing=10, controls=[
                    ft.Text(user.get("email", ""), size=11, color=c["muted"]),
                    role_drop,
                    active_switch,
                ]),
            ),
            actions=[
                ft.TextButton("Cancel", on_click=lambda _e: self.page.pop_dialog()),
                ft.FilledButton("Save", on_click=submit, style=ft.ButtonStyle(bgcolor=c["accent"], color=c["on_accent"])),
            ],
        ))


def main(page: ft.Page) -> None:
    """Run the full application; the role of the account picks the workspace."""
    from app import DriveEaseApp

    DriveEaseApp().start(page)


if __name__ == "__main__":
    ft.run(main)

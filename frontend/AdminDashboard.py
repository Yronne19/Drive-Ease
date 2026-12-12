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
        reservations = self.reservations
        active = [item for item in reservations if item.get("status") == "on_rent"]
        completed = [item for item in reservations if item.get("status") == "completed"]
        collected = sum(float(item.get("total_price") or 0) for item in completed)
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
        self.page.show_dialog(ft.AlertDialog(
            modal=True,
            bgcolor=self.c["card"],
            title=ft.Text("Create a booking", color=self.c["text"]),
            content=ft.Text(
                "Customers create their own reservations from the client workspace. "
                "The desk can also book for a customer once the staff booking form is added to the API.",
                size=11,
                color=self.c["muted"],
            ),
            actions=[ft.FilledButton("Close", on_click=lambda _e: self.page.pop_dialog())],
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
        query = self.search_text.strip().lower()
        cars = [
            car for car in self.cars
            if not query
            or query in str(car.get("brand", "")).lower()
            or query in str(car.get("model", "")).lower()
            or query in str(car.get("plate_number", "")).lower()
        ]
        rows = [self._car_row(car) for car in cars]
        self._mount(self._screen("Fleet management", [
            self._heading(
                "Fleet management",
                "Add, update and retire vehicles in the rental fleet.",
                "＋ Add vehicle",
                lambda _e: self._car_dialog(),
            ),
            self._metric_cards([
                ("Vehicles", str(len(self.cars)), "Total in the fleet", None),
                ("Available", str(sum(1 for car in self.cars if car.get("is_available"))), "Ready to rent", c["positive_text"]),
                ("Rented", str(sum(1 for car in self.cars if not car.get("is_available"))), "Not bookable now", c["warning_text"]),
                ("Categories", str(len({str(car.get("category", "")) for car in self.cars})), "Body types in the fleet", None),
            ]),
            self._surface(ft.Column(spacing=12, controls=[
                self._card_title("Vehicles", subtitle="Every change is saved to the backend."),
                ft.Row(controls=[self._search_box("Search by brand, model or plate", self._set_search)]),
                self._table(
                    ("Vehicle", "Plate", "Category", "Price / day", "Availability", "Actions"),
                    rows,
                    (15, 10, 10, 10, 10, 15),
                    empty_text="No vehicles match this search.",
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
            price = float(fields["price_per_day"].value or 0)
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

    # ---------- transactions ----------

    def _transaction_status(self, reservation: dict[str, Any]) -> str:
        status = str(reservation.get("status", ""))
        if status == "completed":
            return "paid"
        if status == "cancelled":
            return "refunded"
        return "pending"

    def transactions(self) -> None:
        c = self.c
        self.load_reservations(force=True)
        items = self._sorted_reservations()
        paid = [item for item in items if self._transaction_status(item) == "paid"]
        pending = [item for item in items if self._transaction_status(item) == "pending"]
        refunded = [item for item in items if self._transaction_status(item) == "refunded"]
        collected = sum(float(item.get("total_price") or 0) for item in paid)
        outstanding = sum(float(item.get("total_price") or 0) for item in pending)
        refunds = sum(float(item.get("total_price") or 0) for item in refunded)
        selected = self.transaction_filter
        visible = {
            "all": items,
            "paid": paid,
            "pending": pending,
            "refunded": refunded,
        }.get(selected, items)
        rows = [self._transaction_row(item) for item in visible]

        self._mount(self._screen("Transactions", [
            self._heading(
                "Transactions",
                "Keep cash flow on track, down to the last detail.",
                "＋ Record payment",
                lambda _e: self._record_payment_info(),
            ),
            self._metric_cards([
                ("Total collected", self._money(collected), "From completed rentals", c["positive_text"]),
                ("Pending payments", self._money(outstanding), f"{len(pending)} unpaid reservations", c["warning_text"]),
                ("Refunds issued", self._money(refunds), f"{len(refunded)} cancelled rentals", c["danger_text"]),
                ("Net revenue", self._money(collected - refunds), "After refunds", None),
            ]),
            self._surface(ft.Column(spacing=12, controls=[
                self._tabs(
                    (("all", "All transactions"), ("paid", "Paid"), ("pending", "Pending"), ("refunded", "Refunded")),
                    selected,
                    self._set_transaction_filter,
                ),
                ft.Row(controls=[self._search_box("Search by reference, customer or vehicle", self._set_search)]),
                self._table(
                    ("Transaction", "Customer", "Vehicle", "Recorded", "Amount", "Status"),
                    rows,
                    (12, 16, 12, 10, 8, 8),
                    empty_text="No transactions in this view.",
                ),
            ])),
        ]))

    def _transaction_row(self, reservation: dict[str, Any]) -> list[ft.Control]:
        return [
            self._text(reservation.get("reference", "—"), bold=True, color=self.c["primary"]),
            self._customer_cell(reservation),
            self._text(self._car_name(reservation)),
            self._text(self._date_text(reservation.get("created_at")), muted=True),
            self._text(self._money(reservation.get("total_price")), bold=True),
            self._status_pill(self._transaction_status(reservation)),
        ]

    def _set_transaction_filter(self, key: str) -> None:
        self.transaction_filter = key
        self.refresh()

    def _record_payment_info(self) -> None:
        c = self.c
        self.page.show_dialog(ft.AlertDialog(
            modal=True,
            bgcolor=c["card"],
            title=ft.Text("Record a payment", color=c["text"]),
            content=ft.Column(tight=True, spacing=8, controls=[
                ft.Text(
                    "DriveEase has no payment gateway yet. This screen reads the payment state from each reservation.",
                    size=11,
                    color=c["muted"],
                ),
                ft.Text(
                    "When the payments API is ready, this button will post the amount and method to the backend.",
                    size=11,
                    color=c["muted"],
                ),
            ]),
            actions=[ft.FilledButton("Close", on_click=lambda _e: self.page.pop_dialog())],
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
        revenue = sum(float(item.get("total_price") or 0) for item in completed)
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
            self._text(self._money(reservation.get("total_price")), bold=True),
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
                    "Start date", "End date", "Days", "Total", "Status",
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
                        item.get("total_price", 0),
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
                "Every account that can open this workspace.",
            ),
            self._metric_cards([
                ("Accounts", str(len(self.users)), "All registered accounts", None),
                ("Admins", str(counts["admin"]), "Full workspace access", None),
                ("Staff", str(counts["staff"]), "Operations access", None),
                ("Customers", str(counts["customer"]), "Client accounts", None),
            ]),
            self._surface(ft.Column(spacing=12, controls=[
                self._card_title("Accounts", subtitle="Roles are managed by the backend account service."),
                ft.Row(controls=[self._search_box("Search by name, email or role", self._set_search)]),
                self._table(
                    ("Name", "Email", "Phone", "Role", "Status", "Joined"),
                    rows,
                    (14, 19, 10, 8, 7, 10),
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
        ]


def main(page: ft.Page) -> None:
    """Run the full application; the role of the account picks the workspace."""
    from app import DriveEaseApp

    DriveEaseApp().start(page)


if __name__ == "__main__":
    ft.run(main)

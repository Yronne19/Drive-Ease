"""Staff workspace for the DriveEase car rental system.

Daily operations: hand over keys, receive returns and keep fleet availability
correct. Every row comes from the FastAPI backend, not from sample data.
"""

from __future__ import annotations

import datetime
from typing import Any

import flet as ft

from pages.console_page import ConsoleShell
from services.api_client import ApiError


class StaffDashboard(ConsoleShell):
    """Workspace for the staff who run the rental desk."""

    TITLE = "DriveEase | Staff Dashboard"
    NAV = (
        ("overview", "Overview", ft.Icons.GRID_VIEW),
        ("reservations", "Reservations", ft.Icons.CALENDAR_MONTH),
        ("checkin", "Check-in & returns", ft.Icons.LOGIN),
        ("fleet", "Fleet availability", ft.Icons.DIRECTIONS_CAR_FILLED),
        ("browse", "Browse cars", ft.Icons.SEARCH),
        ("history", "Rental history", ft.Icons.HISTORY),
        ("team", "Team & access", ft.Icons.GROUP),
        ("settings", "Settings", ft.Icons.SETTINGS_OUTLINED),
    )

    def screen_builders(self):
        return {
            "overview": self.overview,
            "reservations": self.reservations_screen,
            "checkin": self.checkin,
            "fleet": self.fleet_screen,
            "browse": self.browse_screen,
            "history": self.history,
            "team": self.team_screen,
            "settings": self.settings,
        }

    # ---------- overview ----------

    def _pickups(self) -> list[dict[str, Any]]:
        today = datetime.date.today().isoformat()
        return [
            item for item in self.reservations
            if item.get("status") == "confirmed" and str(item.get("start_date", "")) <= today
        ]

    def _returns(self) -> list[dict[str, Any]]:
        today = datetime.date.today().isoformat()
        return [
            item for item in self.reservations
            if item.get("status") == "on_rent" and str(item.get("end_date", "")) <= today
        ]

    def overview(self) -> None:
        c = self.c
        self.load_reservations(force=True)
        self.load_cars(force=True)
        today = datetime.date.today().isoformat()
        pickups_today = [
            item for item in self.reservations
            if item.get("status") == "confirmed" and str(item.get("start_date")) == today
        ]
        returns_today = [
            item for item in self.reservations
            if item.get("status") == "on_rent" and str(item.get("end_date")) == today
        ]
        on_rent = [item for item in self.reservations if item.get("status") == "on_rent"]
        available = [car for car in self.cars if car.get("is_available")]

        self._mount(self._screen("Overview", [
            self._heading(
                "Front desk",
                f"Today at a glance · {datetime.date.today().strftime('%B %d, %Y')}.",
                "Open check-in",
                lambda _e: self.navigate("checkin"),
            ),
            self._metric_cards([
                ("Pickups today", str(len(pickups_today)), "Keys to hand over", c["warning_text"]),
                ("Returns today", str(len(returns_today)), "Vehicles due back", c["warning_text"]),
                ("Available cars", f"{len(available)} / {len(self.cars)}", "Ready to rent", c["positive_text"]),
                ("On rent", str(len(on_rent)), "Currently with customers", None),
            ]),
            self._columns(
                self._surface(ft.Column(spacing=10, controls=[
                    self._card_title(
                        "Today's schedule",
                        action=ft.TextButton("All reservations", on_click=lambda _e: self.navigate("reservations")),
                        subtitle="Handovers, returns and active rentals.",
                    ),
                    self._schedule_table(pickups_today, returns_today),
                ])),
                self._surface(ft.Column(spacing=12, controls=[
                    self._card_title("Desk checklist", subtitle="Before the next customer arrives."),
                    self._check_line("Confirm vehicle is clean and fuelled"),
                    self._check_line("Check the licence and deposit"),
                    self._check_line("Record the odometer and fuel level"),
                    self._check_line("Hand over the keys and walk the car"),
                    ft.Divider(height=1, color=c["border"]),
                    ft.Text(
                        "Availability updates from the fleet screen as soon as a car is returned.",
                        size=9,
                        color=c["muted"],
                    ),
                ])),
                8,
                4,
            ),
            self._surface(ft.Column(spacing=10, controls=[
                self._card_title(
                    "Needs attention",
                    subtitle="Pickups that are due or overdue.",
                ),
                self._reservations_table(self._pickups(), empty_text="No pickups are waiting."),
            ])),
        ]))

    def _check_line(self, text: str) -> ft.Row:
        return ft.Row(spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
            ft.Icon(ft.Icons.CHECK_CIRCLE_OUTLINE, size=13, color=self.c["primary"]),
            ft.Text(text, size=9.5, color=self.c["text"]),
        ])

    def _schedule_table(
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
                self._reservation_action(item),
            ])
        for item in returns:
            rows.append([
                self._text(item.get("dropoff_time") or "—"),
                self._customer_cell(item),
                self._text(self._car_name(item)),
                self._text("Return", color=self.c["warning_text"]),
                self._reservation_action(item),
            ])
        return self._table(
            ("Time", "Customer", "Vehicle", "Activity", "Actions"),
            rows,
            (6, 16, 13, 8, 14),
            empty_text="No pickups or returns are scheduled for today.",
        )

    def _reservation_action(self, reservation: dict[str, Any]) -> ft.Row:
        c = self.c
        status = str(reservation.get("status", ""))
        if status == "confirmed":
            return ft.Row(controls=[ft.TextButton(
                "Hand over keys",
                height=24,
                on_click=lambda _e, item=reservation: self._checkout_dialog(item),
                style=ft.ButtonStyle(color=c["primary"], padding=ft.Padding.symmetric(horizontal=4)),
            )])
        if status == "on_rent":
            return ft.Row(controls=[ft.TextButton(
                "Receive return",
                height=24,
                on_click=lambda _e, item=reservation: self._return_dialog(item),
                style=ft.ButtonStyle(color=c["primary"], padding=ft.Padding.symmetric(horizontal=4)),
            )])
        return ft.Row(controls=[ft.Text("—", size=9, color=c["muted"])])

    # ---------- reservations ----------

    def reservations_screen(self) -> None:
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
                "Every booking, including walk-in guest reservations.",
                "＋ New booking",
                lambda _e: self._new_booking_info(),
            ),
            self._surface(ft.Column(spacing=12, controls=[
                self._tabs(options, selected, self._set_reservation_filter),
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

    # ---------- check-in and returns ----------

    def checkin(self) -> None:
        c = self.c
        self.load_reservations(force=True)
        pickups = self._pickups()
        returns = self._returns()
        self._mount(self._screen("Check-in & returns", [
            self._heading(
                "Check-in & returns",
                "Hand over the keys and receive every vehicle back.",
                "＋ Walk-in booking",
                lambda _e: self._new_booking_info(),
            ),
            self._metric_cards([
                ("Pickups waiting", str(len(pickups)), "Confirmed reservations at or past pickup", c["warning_text"]),
                ("Returns waiting", str(len(returns)), "Rentals at or past the return date", c["warning_text"]),
                ("On rent", str(sum(1 for item in self.reservations if item.get("status") == "on_rent")), "Cars with customers", None),
                ("Completed", str(sum(1 for item in self.reservations if item.get("status") == "completed")), "Closed rentals", c["positive_text"]),
            ]),
            self._surface(ft.Column(spacing=10, controls=[
                self._card_title("Pickups to hand over", subtitle="The customer signs, then the rental starts."),
                self._reservations_table(pickups, empty_text="No pickups are waiting."),
            ])),
            self._surface(ft.Column(spacing=10, controls=[
                self._card_title("Returns to process", subtitle="Check the car, then close the rental."),
                self._reservations_table(returns, empty_text="No returns are waiting."),
            ])),
        ]))

    # ---------- fleet ----------

    def fleet_screen(self) -> None:
        c = self.c
        self.load_cars(force=True)
        self.load_maintenance(force=True)
        self.load_reservations(force=True)
        query = self.search_text.strip().lower()
        cars = [
            car for car in self.cars
            if not query
            or query in str(car.get("brand", "")).lower()
            or query in str(car.get("model", "")).lower()
            or query in str(car.get("plate_number", "")).lower()
        ]
        rows = []
        for car in cars:
            available = bool(car.get("is_available", True))
            rows.append([
                ft.Column(spacing=1, controls=[
                    self._text(f"{car.get('brand', '')} {car.get('model', '')}".strip(), bold=True),
                    self._text(f"{car.get('category', '—')} · {car.get('transmission', '—')}", size=8.5, muted=True),
                ]),
                self._text(car.get("plate_number", "—")),
                self._text(f"{self._money(car.get('price_per_day'))} / day"),
                self._status_pill(self._car_status(car)),
                ft.Switch(
                    value=available,
                    active_color=c["primary"],
                    on_change=lambda e, item=car: self._toggle_car(item, e),
                ),
            ])
        self._mount(self._screen("Fleet availability", [
            self._heading(
                "Fleet availability",
                "Switch a car off when it is in the shop or already out.",
            ),
            self._surface(ft.Column(spacing=12, controls=[
                self._card_title("Vehicles", subtitle="Every change is saved to the backend."),
                ft.Row(controls=[self._search_box("Search by brand, model or plate", self._set_search)]),
                self._table(
                    ("Vehicle", "Plate", "Price / day", "Status", "Available for booking"),
                    rows,
                    (16, 10, 10, 9, 12),
                    empty_text="No vehicles match this search.",
                ),
            ])),
        ]))

    # ---------- team & access (password reset only) ----------

    def team_screen(self) -> None:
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
        rows = [self._staff_team_row(user) for user in users]
        counts = {
            "staff": sum(1 for user in self.users if user.get("role") == "staff"),
            "customer": sum(1 for user in self.users if user.get("role") == "customer"),
        }
        self._mount(self._screen("Team & access", [
            self._heading(
                "Team & access",
                "Help customers reset a forgotten password. You cannot change account roles.",
            ),
            self._metric_cards([
                ("Accounts", str(len(self.users)), "All registered accounts", None),
                ("Staff", str(counts["staff"]), "Operations access", None),
                ("Customers", str(counts["customer"]), "Client accounts", None),
                ("Role changes", "Admin only", "Roles stay locked for staff", c["muted"]),
            ]),
            self._surface(ft.Column(spacing=12, controls=[
                self._card_title("Accounts", subtitle="Select Manage on a customer account to set a new password."),
                ft.Row(controls=[self._search_box("Search by name, email or role", self._set_search)]),
                self._table(
                    ("Name", "Email", "Phone", "Role", "Status", "Joined", "Actions"),
                    rows,
                    (14, 18, 10, 8, 7, 10, 8),
                    empty_text="No accounts match this search.",
                ),
            ])),
        ]))

    def _staff_team_row(self, user: dict[str, Any]) -> list[ft.Control]:
        is_customer = str(user.get("role", "")).lower() == "customer"
        action: ft.Control
        if is_customer:
            action = ft.TextButton(
                "Reset password",
                height=24,
                on_click=lambda _e, u=user: self._reset_customer_password_dialog(u),
                style=ft.ButtonStyle(color=self.c["primary"], padding=ft.Padding.symmetric(horizontal=4)),
            )
        else:
            action = self._text("—", muted=True)
        return [
            self._text(user.get("full_name", "—"), bold=True),
            self._text(user.get("email", "—")),
            self._text(user.get("phone") or "—", muted=True),
            self._text(str(user.get("role", "—")).title()),
            self._status_pill("active" if user.get("is_active") else "inactive"),
            self._text(self._date_text(user.get("created_at")), muted=True),
            action,
        ]

    def _reset_customer_password_dialog(self, user: dict[str, Any]) -> None:
        c = self.c
        new_pw = self._field("New password (min 8 chars)", "", password=True, can_reveal_password=True)
        confirm_pw = self._field("Confirm new password", "", password=True, can_reveal_password=True)

        def submit(_e: ft.ControlEvent) -> None:
            first = new_pw.value or ""
            second = confirm_pw.value or ""
            if len(first) < 8:
                self.show_message("New password must be at least 8 characters.")
                return
            if first != second:
                self.show_message("New passwords do not match.")
                return
            try:
                self.api.reset_user_password(int(user["id"]), first)
            except ApiError as exc:
                self.show_message(str(exc))
                return
            self.page.pop_dialog()
            self.show_message(f"Password reset for {user.get('full_name', 'customer')}.")

        self._form_dialog(
            icon=ft.Icons.LOCK_RESET,
            title="Reset customer password",
            subtitle="Staff can reset customer passwords only.",
            sections=[
                ft.Container(
                    padding=12,
                    bgcolor=c["soft"],
                    border_radius=10,
                    content=ft.Column(spacing=2, controls=[
                        ft.Text(user.get("full_name", ""), size=12, weight=ft.FontWeight.W_600, color=c["text"]),
                        ft.Text(str(user.get("email", "")), size=10.5, color=c["muted"]),
                        ft.Text("Role: Customer (locked)", size=9.5, color=c["muted"]),
                    ]),
                ),
                new_pw,
                confirm_pw,
            ],
            submit_label="Reset password",
            submit=submit,
            width=370,
        )


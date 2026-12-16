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
from utils.formatters import money_value, parse_money_input


class StaffDashboard(ConsoleShell):
    """Workspace for the staff who run the rental desk."""

    TITLE = "DriveEase | Staff Dashboard"
    NAV = (
        ("overview", "Overview", ft.Icons.GRID_VIEW),
        ("reservations", "Reservations", ft.Icons.CALENDAR_MONTH),
        ("checkin", "Check-in & returns", ft.Icons.LOGIN),
        ("fleet", "Fleet availability", ft.Icons.DIRECTIONS_CAR_FILLED),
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
            "checkin": self.checkin,
            "fleet": self.fleet_screen,
            "browse": self.browse_screen,
            "transactions": self.transactions,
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
                    self._check_line("Record the fuel level"),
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
            total_qty = int(car.get("quantity") or 1)
            raw_units = car.get("available_units")
            if raw_units is None:
                raw_units = total_qty if available else 0
            rows.append([
                ft.Column(spacing=1, controls=[
                    self._text(f"{car.get('brand', '')} {car.get('model', '')}".strip(), bold=True),
                    self._text(
                        f"{', '.join(car.get('categories') or [car.get('category', '—')])} · "
                        f"{car.get('transmission', '—')} · Qty: {total_qty}",
                        size=8.5, muted=True,
                    ),
                ]),
                self._text(car.get("plate_number", "—")),
                self._text(f"{self._money(car.get('price_per_day'))} / day"),
                self._text(f"{max(0, int(raw_units))}/{total_qty}", bold=True),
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
                    ("Vehicle", "Plate", "Price / day", "Availability", "Status", "Available for booking"),
                    rows,
                    (16, 10, 10, 9, 9, 12),
                    empty_text="No vehicles match this search.",
                ),
            ])),
        ]))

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
                "Payment ledger across Cash, GCash, and Credit Card.",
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
        eligible = list(self._sorted_reservations())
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

    # ---------- team & access (password reset only) ----------

    def team_screen(self) -> None:
        c = self.c
        self.load_users(force=True)
        query = self.search_text.strip().lower()
        users = [
            user for user in self.users
            if not query
            or query in str(user.get("full_name", "")).lower()
            or query in str(user.get("username", "")).lower()
            or query in str(user.get("email", "")).lower()
            or query in str(user.get("phone", "")).lower()
            or query in str(user.get("role", "")).lower()
        ]
        rows = [self._staff_team_row(user) for user in users]
        counts = {
            "staff": sum(1 for user in self.users if user.get("role") == "staff"),
            "customer": sum(1 for user in self.users if user.get("role") == "customer"),
        }
        active_count = sum(1 for user in self.users if self._user_status_key(user) == "active")
        self._mount(self._screen("Team & access", [
            self._heading(
                "Team & access",
                "View accounts and help customers reset a forgotten password. Role and status changes are admin only.",
            ),
            self._metric_cards([
                ("Accounts", str(len(self.users)), f"{active_count} active", None),
                ("Staff", str(counts["staff"]), "Operations access", None),
                ("Customers", str(counts["customer"]), "Client accounts", None),
                ("Role changes", "Admin only", "Roles stay locked for staff", c["muted"]),
            ]),
            self._surface(ft.Column(spacing=12, controls=[
                self._card_title("Accounts", subtitle="Sharing the same account table as the admin workspace. Select Reset password on a customer account."),
                ft.Row(controls=[self._search_box("Search by name, username, email, phone or role", self._set_search)]),
                self._table(
                    ("Name", "Email", "Contact", "Role", "Status", "Joined", "Actions"),
                    rows,
                    (15, 18, 10, 8, 8, 9, 15),
                    empty_text="No accounts match this search.",
                ),
            ])),
        ]))

    def _staff_team_row(self, user: dict[str, Any]) -> list[ft.Control]:
        c = self.c
        is_customer = str(user.get("role", "")).lower() == "customer"
        action: ft.Control
        if is_customer:
            action = ft.TextButton(
                content=ft.Text("Reset password", size=9.5, color=c["primary"], weight=ft.FontWeight.W_600),
                height=24,
                on_click=lambda _e, u=user: self._reset_customer_password_dialog(u),
                style=ft.ButtonStyle(padding=ft.Padding.symmetric(horizontal=4)),
            )
        else:
            action = self._text("—", muted=True)
        username = str(user.get("username") or "").strip()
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
            action,
        ]

    def _reset_customer_password_dialog(self, user: dict[str, Any]) -> None:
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
            self.show_message(f"Password reset for {user.get('full_name', 'customer')}.")

        self._form_dialog(
            icon=ft.Icons.LOCK_RESET,
            title="Reset customer password",
            subtitle="Staff can reset customer passwords only.",
            sections=[
                self._account_info_card(user, "Customer role is locked for staff accounts."),
                self._form_section("New password", [new_pw, confirm_pw], ft.Icons.LOCK_RESET),
                error_text,
            ],
            submit_label="Reset password",
            submit=submit,
            width=420,
        )


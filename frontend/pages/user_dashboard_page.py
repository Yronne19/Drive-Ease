"""Responsive, backend-backed customer dashboard."""

from __future__ import annotations

import datetime
from typing import Any, Callable

import flet as ft

from utils.notify import close_dialog, show_snack
from components.dialogs import confirm_payment, payment_account_label

from assets.styles import AppTheme
from components.datetime_fields import DateField
from components.state import BrowseFilters
from components.browser import CarBrowser
from components.sidebar import Sidebar
from pages.reservation_page import ReservationPage
from pages.settings_panel import SettingsPanel
from services.api_client import ApiClient, ApiError
from utils.formatters import money_value, parse_money_input


class UserDashboard(SettingsPanel):
    TITLE = "DriveEase | Client Dashboard"

    def __init__(
        self,
        page: ft.Page,
        api: ApiClient | None = None,
        current_user: dict[str, Any] | None = None,
        theme: AppTheme | None = None,
        initial_screen: str = "overview",
        on_logout: Callable[[], None] | None = None,
    ) -> None:
        self.page = page
        self.api = api or ApiClient()
        self.current_user = current_user or {}
        self.theme = theme or AppTheme()
        self.current_screen = initial_screen
        self.on_logout = on_logout
        self.content_area = ft.Container(
            expand=True,
            padding=0,
            bgcolor=self.theme.palette.page_bg,
        )
        self.reservation_page: ReservationPage | None = None
        self.cars: list[dict[str, Any]] = []
        self.reservations_data: list[dict[str, Any]] = []
        self.overview_data: dict[str, Any] = {}
        self.compact = (self.page.width or 1200) < 920
        self.car_search: ft.TextField | None = None
        self.car_from_date: ft.TextField | None = None
        self.car_to_date: ft.TextField | None = None
        self.browse_state = BrowseFilters()
        self._init_settings()

        self.root = ft.Row(
            expand=True,
            spacing=0,
            controls=[ft.Container(), self.content_area],
        )
        self.page.add(self.root)
        self.page.on_resize = self._handle_resize
        self.apply_theme()
        self.refresh_screen()

    @property
    def is_dark(self) -> bool:
        return self.theme.is_dark

    @property
    def c(self) -> dict[str, str]:
        p = self.theme.palette
        return {
            "page": p.page_bg,
            "card": p.card_bg,
            "soft": p.soft,
            "summary": p.summary_bg,
            "border": p.border,
            "text": p.text,
            "muted": p.muted,
            "primary": p.primary,
            "accent": p.accent,
            "on_accent": p.on_accent,
            "positive": "#E8F2E5",
            "positive_text": "#3F754B",
            "warning": "#FFF1D7",
            "warning_text": "#9B6A10",
            "blue_soft": "#E8EEF8",
            "blue_text": "#416AA4",
            "danger_soft": "#FCE8E4",
            "danger_text": "#B45D4A",
        }

    def apply_theme(self) -> None:
        self.theme.apply(self.page)
        self.root.controls = [self.build_sidebar(), self.content_area]

    def build_sidebar(self) -> ft.Container:
        return Sidebar(
            self.theme.palette,
            selected=self.selected_navigation(),
            is_dark=self.is_dark,
            on_toggle_theme=self.toggle_theme,
            on_navigate=self.handle_navigation,
            current_user=self.current_user,
            on_support=self._open_support_dialog,
            profile_picture_url=self.api.resolve_image_url(self.current_user.get("profile_picture_url")),
            on_profile=lambda _event: self.settings(),
            on_logout=lambda _event: self._end_session(),
        ).build()

    def toggle_theme(self, _event: ft.ControlEvent | None = None) -> None:
        if self.reservation_page is not None:
            self.reservation_page.read_draft()
        self.theme.toggle()
        self.apply_theme()
        self.refresh_screen()

    def _handle_resize(self, _event: ft.ControlEvent | None = None) -> None:
        self._sync_dialog_size()
        compact = (self.page.width or 1200) < 920
        if compact != self.compact:
            if self.reservation_page is not None:
                self.reservation_page.read_draft()
            self.compact = compact
            self.refresh_screen()

    def refresh_screen(self) -> None:
        screens: dict[str, Callable[[], None]] = {
            "overview": self.overview,
            "reservations": self.reservations,
            "reservation": self.show_reservation,
            "cars": self.browse_cars,
            "transactions": self.transactions,
            "settings": self.settings,
        }
        try:
            screens.get(self.current_screen, self.overview)()
        except Exception as exc:  # Keep a UI error visible instead of a blank page.
            self._render_error(exc)

    def selected_navigation(self) -> str:
        return {
            "overview": "Overview",
            "reservations": "My reservations",
            "reservation": "Create reservation",
            "cars": "Browse cars",
            "transactions": "Transactions",
            "settings": "Settings",
        }.get(self.current_screen, "Overview")

    def handle_navigation(self, label: str) -> None:
        actions = {
            "Overview": self.overview,
            "Create reservation": self.show_reservation,
            "My reservations": self.reservations,
            "Browse cars": self.browse_cars,
            "Transactions": self.transactions,
            "Settings": self.settings,
        }
        actions.get(label, lambda: None)()

    def set_screen(self, name: str) -> None:
        self.current_screen = name
        self.root.controls = [self.build_sidebar(), self.content_area]

    def _mount_content(self, content: ft.Control) -> None:
        """Replace the mounted content control, not only its nested property."""
        self.content_area = ft.Container(
            expand=True,
            padding=0,
            bgcolor=self.theme.palette.page_bg,
            content=content,
        )
        self.root.controls = [self.build_sidebar(), self.content_area]

    def _render_error(self, error: Exception) -> None:
        self._mount_content(ft.Container(
            expand=True,
            padding=32,
            alignment=ft.Alignment(0, 0),
            content=ft.Column(
                tight=True,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=10,
                controls=[
                    ft.Icon(ft.Icons.ERROR_OUTLINE, size=38, color=self.c["danger_text"]),
                    ft.Text("This page could not be rendered.", size=18, weight=ft.FontWeight.BOLD, color=self.c["text"]),
                    ft.Text(str(error), size=11, color=self.c["muted"], text_align=ft.TextAlign.CENTER),
                    ft.FilledButton("Reload page", on_click=lambda _e: self.refresh_screen()),
                ],
            ),
        ))
        self.page.update()

    # ---------- shared layout ----------

    def _topbar(self, section: str) -> ft.Container:
        c = self.c
        controls: list[ft.Control] = [
            ft.Row(
                spacing=8,
                expand=True,
                controls=[
                    ft.Text("DriveEase", size=10, color=c["muted"]),
                    ft.Text("/", size=10, color=c["border"]),
                    ft.Text(section, size=10, weight=ft.FontWeight.W_600, color=c["text"]),
                ],
            )
        ]
        if not self.compact:
            controls.extend([
                # ft.Container(
                #     width=190,
                #     height=32,
                #     padding=ft.Padding.symmetric(horizontal=9),
                #     bgcolor=c["soft"],
                #     border_radius=8,
                #     on_click=lambda _e: self.browse_cars(),
                #     content=ft.Row(
                #         spacing=6,
                #         controls=[
                #             ft.Icon(ft.Icons.SEARCH, size=13, color=c["muted"]),
                #             ft.Text("Browse cars", size=9, color=c["muted"], expand=True),
                #         ],
                #     ),
                # ),
                ft.IconButton(
                    icon=ft.Icons.HELP_OUTLINE,
                    icon_color=c["muted"],
                    icon_size=16,
                    tooltip="Rental guide & support",
                    on_click=self._open_support_dialog,
                ),
                ft.IconButton(
                    icon=ft.Icons.NOTIFICATIONS_NONE,
                    icon_color=c["muted"],
                    icon_size=16,
                    tooltip="Notifications",
                    on_click=self._open_notifications_dialog,
                ),
            ])
        return ft.Container(
            height=56,
            padding=ft.Padding.symmetric(horizontal=16 if self.compact else 26),
            bgcolor=c["card"],
            content=ft.Row(vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=controls),
        )

    def _open_support_dialog(self, _event: ft.ControlEvent | None = None) -> None:
        c = self.c
        self.page.show_dialog(ft.AlertDialog(
            modal=True,
            bgcolor=c["card"],
            title=ft.Text("DriveEase PH Support", color=c["text"]),
            content=ft.Column(
                tight=True,
                spacing=8,
                controls=[
                    ft.Text("Pick-up & return point: Tagum City, Davao del Norte.", size=11, color=c["text"]),
                    ft.Text("Requirements at pickup: Valid LTO driver's license, and ₱5,000.00 refundable security deposit.", size=11, color=c["muted"]),
                    ft.Text("Payments: GCash, Credit / Debit card (online demo), or Cash at the desk.", size=11, color=c["muted"]),
                    ft.Text("Support hotline: (02) 8555-0199 · support@driveease.ph", size=11, weight=ft.FontWeight.W_600, color=c["primary"]),
                ],
            ),
            actions=[ft.FilledButton("Close", on_click=lambda _e: close_dialog(self.page))],
        ))

    def _open_notifications_dialog(self, _event: ft.ControlEvent | None = None) -> None:
        c = self.c
        self._load_reservations()
        today = datetime.date.today().isoformat()
        notices: list[ft.Control] = []
        for item in self.reservations_data:
            if item.get("status") == "cancelled":
                continue
            bal = money_value(item.get("balance_due") or 0)
            if bal > 0:
                notices.append(ft.Text(
                    f"• {item.get('reference')}: Balance of {self._money(bal)} due ({item.get('payment_status', 'unpaid')}).",
                    size=11,
                    color=c["warning_text"],
                ))
            if item.get("status") == "confirmed" and str(item.get("start_date", "")) >= today:
                notices.append(ft.Text(
                    f"• {item.get('reference')}: Upcoming pickup on {self._date_text(item.get('start_date'))} at Tagum City.",
                    size=11,
                    color=c["text"],
                ))
        if not notices:
            notices.append(ft.Text("You are all caught up — no pending alerts.", size=11, color=c["muted"]))
        self.page.show_dialog(ft.AlertDialog(
            modal=True,
            scrollable=True,
            bgcolor=c["card"],
            title=ft.Text("Notifications", color=c["text"]),
            content=ft.Container(width=self._dialog_width(420), content=ft.Column(tight=True, spacing=8, controls=notices[:8])),
            actions=[
                ft.TextButton("View reservations", on_click=lambda _e: (close_dialog(self.page), self.reservations())),
                ft.FilledButton("Close", on_click=lambda _e: close_dialog(self.page)),
            ],
        ))

    def _screen(self, section: str, controls: list[ft.Control]) -> ft.Column:
        # Keep the header fixed and give only the page body a scroll owner.
        # This prevents Flet from reserving an empty viewport above the page.
        return ft.Column(
            expand=True,
            spacing=0,
            controls=[
                self._topbar(section),
                ft.Container(
                    expand=True,
                    padding=ft.Padding.symmetric(
                        horizontal=14 if self.compact else 26,
                        vertical=16 if self.compact else 22,
                    ),
                    bgcolor=self.c["page"],
                    content=ft.ListView(
                        expand=True,
                        spacing=16,
                        controls=controls,
                    ),
                ),
            ],
        )

    def _heading(self, title: str, subtitle: str, action_label: str = "", action: Callable | None = None) -> ft.Row:
        c = self.c
        action_control: ft.Control = ft.Container()
        if action_label:
            action_control = ft.FilledButton(
                action_label,
                on_click=action,
                height=34,
                style=ft.ButtonStyle(
                    bgcolor=c["accent"],
                    color=c["on_accent"],
                    shape=ft.RoundedRectangleBorder(radius=7),
                    padding=ft.Padding.symmetric(horizontal=12),
                ),
            )
        return ft.Row(
            spacing=12,
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Column(spacing=4, expand=True, controls=[
                    ft.Text(title, size=24 if not self.compact else 20, weight=ft.FontWeight.BOLD, color=c["text"]),
                    ft.Text(subtitle, size=10, color=c["muted"]),
                ]),
                action_control,
            ],
        )

    def _metric_cards(self, values: list[tuple[str, str, str, str | None]]) -> ft.ResponsiveRow:
        c = self.c
        controls = []
        for label, value, note, note_color in values:
            controls.append(ft.Container(
                col={"xs": 12, "sm": 6, "md": 3},
                padding=14,
                bgcolor=c["card"],
                border_radius=10,
                content=ft.Column(spacing=5, controls=[
                    ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[
                        ft.Text(label, size=10, color=c["muted"]),
                        ft.Container(width=14, height=3, bgcolor=c["accent"], border_radius=2),
                    ]),
                    ft.Text(value, size=23, weight=ft.FontWeight.BOLD, color=c["text"]),
                    ft.Text(note, size=9, color=note_color or c["muted"]),
                ]),
            ))
        return ft.ResponsiveRow(spacing=10, run_spacing=10, controls=controls)

    def _surface(self, content: ft.Control, padding: int = 16) -> ft.Container:
        return ft.Container(padding=padding, bgcolor=self.c["card"], border_radius=10, content=content)

    # ---------- API loading ----------

    def _load_overview(self) -> bool:
        try:
            self.overview_data = self.api.get_overview()
            return True
        except ApiError as exc:
            self.overview_data = {}
            self.show_message(str(exc))
            return False

    def _load_reservations(self) -> bool:
        try:
            self.reservations_data = self.api.list_reservations()
            return True
        except ApiError as exc:
            self.reservations_data = []
            self.show_message(str(exc))
            return False

    def _load_cars(
        self,
        search: str = "",
        available_only: bool = False,
        available_from: str | None = None,
        available_to: str | None = None,
    ) -> bool:
        try:
            self.cars = self.api.list_cars(
                search=search,
                available_only=available_only,
                available_from=available_from,
                available_to=available_to,
            )
            return True
        except ApiError as exc:
            self.cars = []
            self.show_message(str(exc))
            return False

    # ---------- overview ----------

    def overview(self, _event: ft.ControlEvent | None = None) -> None:
        self.set_screen("overview")
        self._load_overview()
        if not self.reservations_data:
            self._load_reservations()
        data = self.overview_data
        upcoming = data.get("upcoming_reservations", [])
        active = data.get("active_reservation")
        active_label = self._car_name(active) if active else "None"
        next_date = self._date_text(upcoming[0].get("start_date")) if upcoming else "No upcoming pickup"
        upcoming_cards = [self._reservation_card(item, compact=True) for item in upcoming[:5]]
        self._mount_content(self._screen(
            "Overview",
            [
                self._heading(
                    "Your next drive starts here.",
                    f"Welcome back, {self.current_user.get('full_name', 'member')}.",
                    "＋ Create reservation",
                    self.show_reservation,
                ),
                self._metric_cards([
                    ("Upcoming trips", str(data.get("upcoming_trips", 0)), f"Next pickup: {next_date}", self.c["positive_text"]),
                    ("Active reservation", "1" if active else "0", active_label, self.c["positive_text"]),
                    ("Cars available", str(data.get("cars_available", 0)), "Ready to book", None),
                    ("Reward points", str(data.get("reward_points", 0)), "Available rewards", None),
                ]),
                self._activity_summary(data),
                self._surface(ft.Column(spacing=8, controls=[
                    ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[
                        ft.Text("Upcoming reservations", size=15, weight=ft.FontWeight.BOLD, color=self.c["text"]),
                        ft.TextButton("View all →", on_click=self.reservations),
                    ]),
                    ft.Column(spacing=8, controls=upcoming_cards or [ft.Text("No upcoming reservations yet.", size=11, color=self.c["muted"])]),
                ])),
            ],
        ))
        self.page.update()

    def _activity_summary(self, data: dict[str, Any]) -> ft.ResponsiveRow:
        completed = sum(1 for item in self.reservations_data if item.get("status") == "completed")
        return ft.ResponsiveRow(spacing=12, run_spacing=12, controls=[
            ft.Container(col={"xs": 12, "md": 6}, content=self._surface(ft.Column(spacing=7, controls=[
                ft.Text("Your rental summary", size=15, weight=ft.FontWeight.BOLD, color=self.c["text"]),
                ft.Text("Live totals from your account.", size=10, color=self.c["muted"]),
                ft.Text(f"{data.get('upcoming_trips', 0)} upcoming trips", size=12, color=self.c["text"]),
                ft.Text(f"{completed} completed trips", size=12, color=self.c["text"]),
            ]))),
            ft.Container(col={"xs": 12, "md": 6}, content=self._surface(ft.Column(spacing=7, controls=[
                ft.Text("Booking tips", size=15, weight=ft.FontWeight.BOLD, color=self.c["text"]),
                ft.Text("Choose your dates first, then reserve an available vehicle.", size=10, color=self.c["muted"]),
                ft.Text("Your final total is calculated securely by the backend.", size=10, color=self.c["muted"]),
            ]))),
        ])

    # ---------- reservations ----------

    def reservations(self, _event: ft.ControlEvent | None = None) -> None:
        self.set_screen("reservations")
        self._load_reservations()
        today = datetime.date.today().isoformat()
        upcoming = [r for r in self.reservations_data if r.get("status") != "cancelled" and str(r.get("start_date", "")) >= today]
        active = [r for r in self.reservations_data if r.get("status") == "on_rent"]
        completed = [r for r in self.reservations_data if r.get("status") == "completed"]
        cards = [self._reservation_card(item) for item in self.reservations_data]
        self._mount_content(self._screen(
            "My reservations",
            [
                self._heading("My reservations", "Your upcoming and past drives in one place.", "＋ Create reservation", self.show_reservation),
                self._metric_cards([
                    ("All reservations", str(len(self.reservations_data)), "Your total bookings", None),
                    ("Upcoming", str(len(upcoming)), "Ready for your next trip", None),
                    ("Active", str(len(active)), "Currently on the road", None),
                    ("Completed", str(len(completed)), "Past trips", None),
                ]),
                self._surface(ft.Column(spacing=8, controls=cards or [ft.Text("No reservations yet. Create your first booking.", size=11, color=self.c["muted"])])),
            ],
        ))
        self.page.update()

    def _confirm_cancel(self, reservation_id: int) -> None:
        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("Cancel reservation?", color=self.c["text"]),
            content=ft.Text(
                "This booking will be marked as cancelled and kept in your history.",
                color=self.c["muted"],
            ),
            actions=[
                ft.TextButton("Keep reservation", on_click=lambda _e: close_dialog(self.page)),
                ft.FilledButton(
                    "Cancel reservation",
                    on_click=lambda _e: self._cancel_reservation(reservation_id),
                    style=ft.ButtonStyle(bgcolor=self.c["danger_text"], color="#FFFFFF"),
                ),
            ],
        )
        self.page.show_dialog(dialog)

    def _cancel_reservation(self, reservation_id: int) -> None:
        try:
            self.api.cancel_reservation(reservation_id)
            close_dialog(self.page)
            self.show_message("Reservation cancelled.")
            self.reservations_data = self.api.list_reservations()
            self.refresh_screen()
        except ApiError as exc:
            close_dialog(self.page)
            self.show_message(str(exc))

    def _reservation_card(self, reservation: dict[str, Any], compact: bool = False) -> ft.Container:
        car_name = self._car_name(reservation)
        raw_status = str(reservation.get("status", "confirmed"))
        status = raw_status.replace("_", " ").title()
        raw_pay_status = str(reservation.get("payment_status", "unpaid"))
        pay_status = raw_pay_status.replace("_", " ").title()
        grand_total = money_value(reservation.get("grand_total") or reservation.get("total_price") or 0)
        amount_paid = money_value(reservation.get("amount_paid") or 0)
        balance_due = max(0, grand_total - amount_paid)
        late_fee = money_value(reservation.get("late_fee") or 0)
        damage_fee = money_value(reservation.get("damage_fee") or 0)
        c = self.c
        today_iso = datetime.date.today().isoformat()
        is_future_confirmed = raw_status == "confirmed" and str(reservation.get("start_date", "")) > today_iso
        can_cancel = raw_status == "confirmed" and raw_pay_status != "paid"
        can_pay = not compact and raw_status != "cancelled" and balance_due > 0

        card_controls: list[ft.Control] = [
            ft.Row(spacing=8, controls=[
                ft.Text(reservation.get("reference", "Reservation"), size=10, weight=ft.FontWeight.BOLD, color=c["primary"], expand=True),
                self._status_pill(pay_status),
                self._status_pill(status),
            ]),
            ft.Text(car_name, size=14, weight=ft.FontWeight.BOLD, color=c["text"]),
            ft.Text(f"{self._date_text(reservation.get('start_date'))} – {self._date_text(reservation.get('end_date'))}", size=10, color=c["muted"]),
            ft.Row(spacing=16, controls=[
                ft.Text(f"Pick-up: Tagum City · {reservation.get('pickup_time') or '09:00 AM'}", size=10, color=c["text"], expand=True),
                ft.Text(self._money(grand_total), size=12, weight=ft.FontWeight.BOLD, color=c["text"]),
            ]),
        ]
        if not compact:
            extras = []
            if late_fee > 0:
                extras.append(f"Late fee: {self._money(late_fee)}")
            if damage_fee > 0:
                extras.append(f"Damage/Fuel: {self._money(damage_fee)}")
            summary_line = f"Paid: {self._money(amount_paid)} · Balance: {self._money(balance_due)}"
            if extras:
                summary_line += f" ({', '.join(extras)})"
            card_controls.append(ft.Text(summary_line, size=9.5, color=c["muted"]))

            action_buttons: list[ft.Control] = []
            action_buttons.append(ft.TextButton(
                "Receipt",
                on_click=lambda _e, item=reservation: self._receipt_dialog(item),
                style=ft.ButtonStyle(color=c["primary"]),
            ))
            if can_pay:
                action_buttons.append(ft.FilledButton(
                    "Pay now",
                    height=28,
                    on_click=lambda _e, item=reservation: self._pay_dialog(item),
                    style=ft.ButtonStyle(bgcolor=c["accent"], color=c["on_accent"], padding=ft.Padding.symmetric(horizontal=10)),
                ))
            if is_future_confirmed:
                if raw_pay_status != "paid":
                    action_buttons.append(ft.TextButton(
                        "Edit",
                        on_click=lambda _e, item=reservation: self._edit_reservation_dialog(item),
                        style=ft.ButtonStyle(color=c["primary"]),
                    ))
            if can_cancel:
                action_buttons.append(ft.TextButton(
                    "Cancel reservation",
                    on_click=lambda _e, rid=int(reservation["id"]): self._confirm_cancel(rid),
                    style=ft.ButtonStyle(color=c["danger_text"]),
                ))
            if action_buttons:
                card_controls.append(ft.Row(alignment=ft.MainAxisAlignment.END, spacing=6, controls=action_buttons))
        elif can_cancel:
            card_controls.append(ft.Row(
                alignment=ft.MainAxisAlignment.END,
                controls=[ft.TextButton(
                    "Cancel reservation",
                    on_click=lambda _e, rid=int(reservation["id"]): self._confirm_cancel(rid),
                    style=ft.ButtonStyle(color=c["danger_text"]),
                )],
            ))

        return ft.Container(
            padding=12,
            bgcolor=c["soft"] if compact else c["card"],
            border=ft.Border.all(1, c["border"]) if not compact else None,
            border_radius=9,
            content=ft.Column(spacing=7, controls=card_controls),
        )

    def _pay_dialog(self, reservation: dict[str, Any]) -> None:
        """Static online payment (GCash or card, demo) for the full balance."""
        c = self.c
        grand_total = money_value(reservation.get("grand_total") or reservation.get("total_price") or 0)
        paid = money_value(reservation.get("amount_paid") or 0)
        remaining = max(0, grand_total - paid)
        error_text = ft.Text("", size=10, color=c["danger_text"])
        method = ft.Dropdown(
            expand=True,
            label="Payment method",
            value="gcash",
            options=[
                ft.dropdown.Option("gcash", "GCash"),
                ft.dropdown.Option("card", "Credit / Debit card"),
            ],
            text_size=12,
            height=52,
            border=ft.InputBorder.NONE,
            border_radius=8,
            filled=True,
            fill_color=c["soft"],
        )
        phone_field = self._field("GCash mobile number", "09XX XXX XXXX")
        card_number = self._field("Card number", "4242 4242 4242 4242")
        card_name = self._field("Name on card", "JUAN DELA CRUZ")
        card_expiry = self._field("Expiry (MM/YY)", "12/28")
        card_cvv = self._field("CVV", "123")
        fields = ft.Column(tight=True, spacing=10, horizontal_alignment=ft.CrossAxisAlignment.STRETCH, controls=[phone_field])

        def refresh_fields(event: ft.ControlEvent | None = None) -> None:
            selected = getattr(event, "data", None)
            if selected:
                method.value = selected
            if (method.value or "gcash") == "card":
                fields.controls = [card_number, card_name, card_expiry, card_cvv]
            else:
                fields.controls = [phone_field]
            error_text.value = ""
            try:
                if fields.page is not None:
                    fields.update()
            except RuntimeError:
                # Called before the dialog is shown; the values render on open.
                pass

        method.on_select = refresh_fields

        def show_error(message: str) -> None:
            error_text.value = message
            try:
                if error_text.page is not None:
                    error_text.update()
            except RuntimeError:
                pass

        def submit(_e: ft.ControlEvent) -> None:
            method_value = method.value or "gcash"
            payload: dict[str, Any] = {"reservation_id": int(reservation["id"]), "method": method_value}
            if method_value == "card":
                number = "".join(ch for ch in (card_number.value or "") if ch.isdigit())
                if not (13 <= len(number) <= 19):
                    show_error("Enter a valid card number (13 to 19 digits).")
                    return
                if not (card_name.value or "").strip():
                    show_error("Enter the name on the card.")
                    return
                expiry = (card_expiry.value or "").strip()
                month = expiry.split("/")[0] if "/" in expiry else ""
                if not (len(expiry) == 5 and expiry[2] == "/" and month.isdigit() and 1 <= int(month) <= 12 and expiry[3:].isdigit()):
                    show_error("Enter the card expiry date as MM/YY.")
                    return
                cvv = "".join(ch for ch in (card_cvv.value or "") if ch.isdigit())
                if len(cvv) not in (3, 4):
                    show_error("Enter the 3-digit CVV.")
                    return
                payload.update({
                    "card_number": number,
                    "card_name": (card_name.value or "").strip(),
                    "card_expiry": expiry,
                    "card_cvv": cvv,
                })
            else:
                phone = "".join(ch for ch in (phone_field.value or "") if ch.isdigit())
                if not (len(phone) == 11 and phone.startswith("09")):
                    show_error("Enter a valid GCash mobile number (09XXXXXXXXX).")
                    return
                payload["gcash_phone"] = phone

            def send_payment() -> None:
                try:
                    self.api.pay_online(payload)
                except ApiError as exc:
                    show_error(str(exc))
                    return
                close_dialog(self.page)
                self.show_message("Payment successful. Your receipt is ready.")
                self.reservations_data = self.api.list_reservations()
                self.refresh_screen()
                # Keep the booking dict in sync so the receipt shows the new balance.
                for item in self.reservations_data:
                    if item.get("id") == reservation.get("id"):
                        self._receipt_dialog(item)
                        break

            confirm_payment(
                self.page,
                amount_text=self._money(remaining),
                account_text=payment_account_label(payload),
                colors={
                    "card": c["card"], "text": c["text"], "muted": c["muted"],
                    "accent": c["accent"], "on_accent": c["on_accent"],
                },
                on_confirm=send_payment,
            )

        refresh_fields()
        self.page.show_dialog(ft.AlertDialog(
            modal=True,
            scrollable=True,
            bgcolor=c["card"],
            shape=ft.RoundedRectangleBorder(radius=18),
            title=ft.Text(f"Pay reservation {reservation.get('reference', '')}", color=c["text"], weight=ft.FontWeight.BOLD),
            content=ft.Container(
                width=self._dialog_width(430),
                content=ft.Column(tight=True, spacing=10, horizontal_alignment=ft.CrossAxisAlignment.STRETCH, controls=[
                    ft.Container(
                        padding=10, bgcolor=c["soft"], border_radius=10,
                        content=ft.Text("Demo payment only. No real payment gateway is used and no money is charged.", size=10, color=c["muted"]),
                    ),
                    ft.Text(f"Amount due: {self._money(remaining)}", size=12, weight=ft.FontWeight.BOLD, color=c["primary"]),
                    method,
                    fields,
                    error_text,
                ]),
            ),
            actions=[
                ft.TextButton("Cancel", on_click=lambda _e: close_dialog(self.page)),
                ft.FilledButton(f"Pay {self._money(remaining)}", on_click=submit, style=ft.ButtonStyle(bgcolor=c["accent"], color=c["on_accent"])),
            ],
        ))

    def _receipt_dialog(self, reservation: dict[str, Any]) -> None:
        """Show the itemized receipt of a reservation from the backend."""
        c = self.c
        try:
            receipt = self.api.get_receipt(int(reservation["id"]))
        except ApiError as exc:
            self.show_message(str(exc))
            return

        def row(label: str, value: str, bold: bool = False, color: str | None = None) -> ft.Row:
            return ft.Row(
                vertical_alignment=ft.CrossAxisAlignment.START,
                controls=[
                    ft.Text(label, size=11, color=c["muted"], width=132),
                    ft.Text(
                        value,
                        size=11 if not bold else 12,
                        weight=ft.FontWeight.BOLD if bold else ft.FontWeight.NORMAL,
                        color=color or c["text"],
                        expand=True,
                    ),
                ],
            )

        is_cancelled = str(receipt.get("status", "")).lower() == "cancelled"
        badge_text = "CANCELLED" if is_cancelled else str(receipt.get("payment_status", "unpaid")).upper()
        badge_color = (
            c["danger_text"] if is_cancelled
            else (c["primary"] if receipt.get("payment_status") == "paid" else c["warning_text"])
        )
        lines: list[ft.Control] = [
            ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[
                ft.Text("OFFICIAL RECEIPT", size=10, weight=ft.FontWeight.BOLD, color=c["muted"]),
                ft.Text(badge_text, size=9, weight=ft.FontWeight.BOLD, color=badge_color),
            ]),
            row("Receipt no.", str(receipt.get("reference", "")), True, c["primary"]),
            row("Issued", str(receipt.get("issued_at") or "—").replace("T", " ")[:16]),
            ft.Divider(height=1, color=c["border"]),
            row("Customer", str(receipt.get("customer_name") or "—")),
            row("Vehicle", f"{receipt.get('car_name', '')} · {receipt.get('plate_number', '')}"),
            row("Pick-up", f"{receipt.get('pickup_city', 'Tagum City, Davao del Norte')}\n{receipt.get('start_date')} · {receipt.get('pickup_time') or '—'}"),
            row("Return", f"{receipt.get('pickup_city', 'Tagum City, Davao del Norte')}\n{receipt.get('end_date')} · {receipt.get('dropoff_time') or '—'}"),
            ft.Divider(height=1, color=c["border"]),
            row(f"Base rental ({receipt.get('days', 1)} × {self._money(receipt.get('daily_rate', 0))})", self._money(receipt.get("base_amount", 0))),
            row("Add-ons", self._money(receipt.get("addons_amount", 0))),
            row("VAT (12%)", self._money(receipt.get("vat", 0))),
            row("Total amount", self._money(receipt.get("total_price", 0)), True),
        ]
        if receipt.get("late_fee"):
            lines.append(row("Late fee", self._money(receipt.get("late_fee", 0))))
        if receipt.get("damage_fee"):
            lines.append(row("Damage / fuel fee", self._money(receipt.get("damage_fee", 0))))
        payments = receipt.get("payments") or []
        if payments:
            lines.append(ft.Divider(height=1, color=c["border"]))
            for p in payments:
                method_label = str(p.get("method", "")).replace("_", " ").upper()
                ref = str(p.get("transaction_reference") or "—")
                kind = str(p.get("payment_type") or "rental")
                kind_label = {
                    "deposit": "Deposit",
                    "refund": "Refund",
                    "late_fee": "Late fee",
                    "damage_fee": "Damage fee",
                }.get(kind, "Payment")
                sign = "−" if kind == "refund" else ""
                lines.append(row(
                    f"{kind_label} · {method_label}",
                    f"{sign}{self._money(p.get('amount', 0))} · {ref}",
                ))
        if is_cancelled:
            lines.append(row("Status", "Cancelled · no payment due", True, c["danger_text"]))
        else:
            lines.append(row(
                "Balance due",
                self._money(receipt.get("balance_due", 0)),
                True,
                c["warning_text"] if receipt.get("balance_due") else c["primary"],
            ))
        self.page.show_dialog(ft.AlertDialog(
            modal=True,
            scrollable=True,
            bgcolor=c["card"],
            shape=ft.RoundedRectangleBorder(radius=18),
            title=ft.Row(spacing=8, controls=[
                ft.Icon(ft.Icons.RECEIPT_LONG_OUTLINED, color=c["primary"], size=22),
                ft.Text(f"Receipt {receipt.get('reference', '')}", color=c["text"], weight=ft.FontWeight.BOLD),
            ]),
            content=ft.Container(
                width=self._dialog_width(440),
                padding=14,
                bgcolor=c["soft"],
                border=ft.Border.all(1, c["border"]),
                border_radius=12,
                content=ft.Column(tight=True, spacing=7, controls=lines),
            ),
            actions=[ft.FilledButton("Close", on_click=lambda _e: close_dialog(self.page), style=ft.ButtonStyle(bgcolor=c["accent"], color=c["on_accent"]))],
        ))

    def _edit_reservation_dialog(self, reservation: dict[str, Any]) -> None:
        c = self.c
        start_field = DateField(
            c, "Pick-up date", str(reservation.get("start_date", "")),
            date_format="%Y-%m-%d", plain=True,
        )
        end_field = DateField(
            c, "Return date", str(reservation.get("end_date", "")),
            date_format="%Y-%m-%d", plain=True,
        )
        note_field = self._field("Internal note", str(reservation.get("internal_note") or ""))

        def submit(_e: ft.ControlEvent) -> None:
            try:
                self.api.update_reservation(
                    int(reservation["id"]),
                    {
                        "start_date": (start_field.value or "").strip(),
                        "end_date": (end_field.value or "").strip(),
                        "internal_note": (note_field.value or "").strip() or None,
                    },
                )
            except ApiError as exc:
                self.show_message(str(exc))
                return
            close_dialog(self.page)
            self.show_message("Reservation updated.")
            self.reservations_data = self.api.list_reservations()
            self.refresh_screen()

        self.page.show_dialog(ft.AlertDialog(
            modal=True,
            bgcolor=c["card"],
            title=ft.Text(f"Edit {reservation.get('reference', 'Reservation')}", color=c["text"]),
            content=ft.Container(
                width=self._dialog_width(440),
                content=ft.Column(tight=True, spacing=10, horizontal_alignment=ft.CrossAxisAlignment.STRETCH, controls=[start_field, end_field, note_field]),
            ),
            actions=[
                ft.TextButton("Cancel", on_click=lambda _e: close_dialog(self.page)),
                ft.FilledButton("Save changes", on_click=submit, style=ft.ButtonStyle(bgcolor=c["accent"], color=c["on_accent"])),
            ],
        ))

    # ---------- browse cars ----------

    def browse_cars(self, _event: ft.ControlEvent | None = None) -> None:
        self.set_screen("cars")
        search = self.car_search.value if self.car_search is not None else ""
        from_val = (self.car_from_date.value or "").strip() if self.car_from_date is not None else ""
        to_val = (self.car_to_date.value or "").strip() if self.car_to_date is not None else ""
        has_dates = bool(from_val and to_val)
        self.browse_state.query = search.strip().lower()
        self.browse_state.paginator.current = 1
        self._load_cars(
            search or "",
            available_only=has_dates,
            available_from=from_val if has_dates else None,
            available_to=to_val if has_dates else None,
        )
        border_style = {
            ft.ControlState.DEFAULT: ft.OutlineInputBorder(
                border_radius=9,
                side=ft.BorderSide(color=self.c["border"]),
            ),
            ft.ControlState.FOCUSED: ft.OutlineInputBorder(
                border_radius=9,
                side=ft.BorderSide(color=self.c["primary"]),
            ),
        }
        self.car_search = ft.TextField(
            hint_text="Search by brand, model, or category",
            value=search,
            prefix_icon=ft.Icons.SEARCH,
            height=46,
            on_submit=lambda _e: self.browse_cars(),
            border=border_style,
        )
        self.car_from_date = DateField(
            self.c, "From date", from_val,
            date_format="%Y-%m-%d", plain=True,
            height=46, min_date=datetime.date.today(),
        )
        self.car_to_date = DateField(
            self.c, "To date", to_val,
            date_format="%Y-%m-%d", plain=True,
            height=46, min_date=datetime.date.today(),
        )
        self._render_browse_cars()

    def _render_browse_cars(self) -> None:
        p = self.theme.palette
        from_val = (self.car_from_date.value or "").strip() if self.car_from_date else ""
        to_val = (self.car_to_date.value or "").strip() if self.car_to_date else ""
        controls: list[ft.Control] = [
            self._heading("Browse cars", "Find the perfect vehicle for your next trip."),
            ft.ResponsiveRow(
                spacing=8,
                run_spacing=8,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Container(col={"xs": 12, "md": 6}, content=self.car_search),
                    ft.Container(col={"xs": 6, "md": 2.4}, content=self.car_from_date),
                    ft.Container(col={"xs": 6, "md": 2.4}, content=self.car_to_date),
                    ft.Container(
                        col={"xs": 12, "md": 1.2},
                        content=ft.FilledButton(
                            "Search",
                            height=46,
                            expand=True,
                            on_click=lambda _e: self.browse_cars(),
                        ),
                    ),
                ],
            ),
        ]
        if not (from_val and to_val):
            controls.append(ft.Text("Choose dates to check live availability.", size=10, color=p.muted))
        controls.append(CarBrowser(
            palette=p,
            cars=self._customer_cars(),
            state=self.browse_state,
            page=self.page,
            on_change=self._render_browse_cars,
            on_reset=self._reset_browse_filters,
            on_book=self._book_car,
            resolve_image_url=self.api.resolve_image_url,
            format_price=self._money,
        ).build())
        self._mount_content(self._screen("Browse cars", controls))
        self.page.update()

    def _customer_cars(self) -> list[dict[str, Any]]:
        """Only show cars that have storage photos.

        Six old test rows (Toyota Corolla, Honda CR-V, Hyundai Tucson) have
        no storage photos and keep old reservation history. They stay in the
        database, but customers do not see them in the fleet.
        """
        return [car for car in self.cars if car.get("image_gallery")]

    def _reset_browse_filters(self) -> None:
        self.browse_state.reset()
        if self.car_search is not None:
            self.car_search.value = ""
        if self.car_from_date is not None:
            self.car_from_date.value = ""
        if self.car_to_date is not None:
            self.car_to_date.value = ""
        self._load_cars()
        self._render_browse_cars()

    def _book_car(self, car: dict[str, Any]) -> None:
        name = f"{car.get('brand', '')} {car.get('model', '')}".strip()
        draft = self.reservation_page.read_draft() if self.reservation_page is not None else None
        if draft is None:
            from utils.models import ReservationDraft

            draft = ReservationDraft(vehicle_name=name, vehicle_id=int(car["id"]))
        else:
            draft.vehicle_name, draft.vehicle_id = name, int(car["id"])
        self.show_reservation(draft=draft)

    # ---------- create reservation ----------

    def show_reservation(self, _event: ft.ControlEvent | None = None, draft=None) -> None:
        try:
            self.set_screen("reservation")
            if not self.cars:
                self._load_cars()
            if draft is None:
                draft = self.reservation_page.read_draft() if self.reservation_page is not None else None
            self.reservation_page = ReservationPage(
                self.page,
                self.theme,
                draft=draft,
                api=self.api,
                current_user=self.current_user,
                cars=self._customer_cars(),
                on_created=self._reservation_created,
            )
            self._mount_content(self._screen(
                "Create reservation",
                [
                    self._heading("Create reservation", "A few details. One great journey."),
                    self.reservation_page.build_content(),
                ],
            ))
            self.reservation_page.recalculate()
        except Exception as exc:
            self._render_error(exc)

    def _reservation_created(self, reservation: dict[str, Any]) -> None:
        self.reservations_data.insert(0, reservation)

    # ---------- transactions ----------

    TRANSACTION_FILTERS = (
        ("all", "All"),
        ("payments", "Payments"),
        ("deposit", "Deposits"),
        ("refund", "Refunds"),
    )
    PAYMENT_TYPE_LABELS = {
        "rental": "Payment",
        "deposit": "Deposit",
        "refund": "Refund",
        "late_fee": "Late fee",
        "damage_fee": "Damage fee",
    }
    PAYMENT_METHOD_LABELS = {
        "cash": "Cash",
        "gcash": "GCash",
        "maya": "Maya",
        "bank_transfer": "Bank transfer",
        "card": "Card",
    }

    def transactions(self, _event: ft.ControlEvent | None = None) -> None:
        """Every payment, deposit and refund on the customer's bookings."""
        self.set_screen("transactions")
        c = self.c
        try:
            payments = self.api.list_payments()
            summary = self.api.get_payment_summary()
        except ApiError as exc:
            payments, summary = [], {}
            self.show_message(str(exc))

        selected = getattr(self, "transaction_filter", "all")
        if selected == "payments":
            shown = [p for p in payments if p.get("payment_type") not in ("deposit", "refund")]
        elif selected != "all":
            shown = [p for p in payments if p.get("payment_type") == selected]
        else:
            shown = payments

        paid = sum(
            money_value(p.get("amount") or 0)
            for p in payments
            if p.get("payment_type") not in ("deposit", "refund")
        )
        rows = [self._transaction_card(p) for p in shown]
        empty = "No transactions yet." if not payments else "No transactions of this type."

        self._mount_content(self._screen("Transactions", [
            self._heading("Transactions", "Every payment, deposit and refund on your bookings."),
            self._metric_cards([
                ("Total paid", self._money(paid), f"{len(payments)} transaction(s)", c["positive_text"]),
                ("Balance due", self._money(summary.get("pending_balance") or 0), "Still to pay on your bookings", c["warning_text"]),
                ("Deposits held", self._money(summary.get("deposits_held") or 0), "Returned after the rental", None),
                ("Refunded", self._money(summary.get("total_refunded") or 0), "Sent back to you", c["danger_text"]),
            ]),
            self._surface(ft.Column(spacing=10, controls=[
                self._transaction_filter_row(selected),
                ft.Column(spacing=8, controls=rows or [ft.Text(empty, size=11, color=c["muted"])]),
            ])),
        ]))
        self.page.update()

    def _transaction_filter_row(self, selected: str) -> ft.Row:
        c = self.c

        def choose(key: str) -> Callable[[ft.ControlEvent], None]:
            def handler(_event: ft.ControlEvent) -> None:
                self.transaction_filter = key
                self.transactions()
            return handler

        chips = []
        for key, label in self.TRANSACTION_FILTERS:
            active = key == selected
            chips.append(ft.Container(
                padding=ft.Padding.symmetric(horizontal=12, vertical=6),
                border_radius=16,
                bgcolor=c["accent"] if active else c["soft"],
                on_click=choose(key),
                content=ft.Text(
                    label,
                    size=11,
                    weight=ft.FontWeight.BOLD if active else ft.FontWeight.NORMAL,
                    color=c["on_accent"] if active else c["text"],
                ),
            ))
        return ft.Row(spacing=8, wrap=True, controls=chips)

    def _transaction_card(self, payment: dict[str, Any]) -> ft.Container:
        c = self.c
        kind = str(payment.get("payment_type") or "rental")
        kind_label = self.PAYMENT_TYPE_LABELS.get(kind, "Payment")
        method = str(payment.get("method") or "")
        method_label = self.PAYMENT_METHOD_LABELS.get(method, method.replace("_", " ").title() or "—")
        reservation = payment.get("reservation") or {}
        is_refund = kind == "refund"
        amount = f"{'−' if is_refund else ''}{self._money(payment.get('amount') or 0)}"
        # created_at is local (Philippine) time; paid_at is stored in UTC.
        when = str(payment.get("created_at") or payment.get("paid_at") or "")
        when_text = self._date_text(when[:10]) if when else "—"
        if len(when) >= 16:
            try:
                when_text += " · " + datetime.datetime.fromisoformat(when[:19]).strftime("%I:%M %p")
            except ValueError:
                pass

        def open_receipt(_event: ft.ControlEvent) -> None:
            if reservation.get("id"):
                self._receipt_dialog(reservation)

        return ft.Container(
            padding=14,
            border_radius=10,
            border=ft.Border.all(1, c["border"]),
            content=ft.ResponsiveRow(
                spacing=10,
                run_spacing=6,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Column(col={"xs": 12, "md": 5}, spacing=3, controls=[
                        ft.Text(
                            str(payment.get("transaction_reference") or f"PAY-{payment.get('id')}"),
                            size=11, weight=ft.FontWeight.BOLD, color=c["primary"],
                        ),
                        ft.Text(
                            f"{payment.get('reservation_reference') or '—'} · {self._car_name(reservation) if reservation else '—'}",
                            size=12, weight=ft.FontWeight.W_600, color=c["text"],
                        ),
                        ft.Text(f"{when_text} · {method_label}", size=10, color=c["muted"]),
                    ]),
                    ft.Row(col={"xs": 6, "md": 3}, spacing=6, controls=[
                        self._status_pill("Refunded" if is_refund else kind_label),
                        self._status_pill(str(payment.get("status") or "paid").title()),
                    ]),
                    ft.Text(
                        amount,
                        col={"xs": 6, "md": 2},
                        size=14,
                        weight=ft.FontWeight.BOLD,
                        color=c["danger_text"] if is_refund else c["text"],
                        text_align=ft.TextAlign.RIGHT,
                    ),
                    ft.Row(
                        col={"xs": 12, "md": 2},
                        alignment=ft.MainAxisAlignment.END,
                        controls=[ft.TextButton("Receipt", on_click=open_receipt, disabled=not reservation.get("id"))],
                    ),
                ],
            ),
        )

    # ---------- settings ----------

    def settings(self, _event: ft.ControlEvent | None = None) -> None:
        self.set_screen("settings")
        SettingsPanel.settings(self, _event)

    # ---------- helpers ----------

    def _car_name(self, reservation: dict[str, Any] | None) -> str:
        if not reservation:
            return "None"
        car = reservation.get("car") or {}
        return f"{car.get('brand', '')} {car.get('model', '')}".strip() or "Reserved car"

    @staticmethod
    def _date_text(value: Any) -> str:
        if not value:
            return "—"
        try:
            return datetime.date.fromisoformat(str(value)).strftime("%b %d, %Y")
        except ValueError:
            return str(value)

    def _status_pill(self, status: str) -> ft.Container:
        c = self.c
        styles = {
            "Confirmed": (c["positive"], c["positive_text"]),
            "On Rent": (c["blue_soft"], c["blue_text"]),
            "Completed": (c["positive"], c["positive_text"]),
            "Cancelled": (c["danger_soft"], c["danger_text"]),
            "Paid": (c["positive"], c["positive_text"]),
            "Partial": (c["warning"], c["warning_text"]),
            "Unpaid": (c["danger_soft"], c["danger_text"]),
            "Refunded": (c["blue_soft"], c["blue_text"]),
        }
        background, foreground = styles.get(status, (c["soft"], c["muted"]))
        return ft.Container(padding=ft.Padding.symmetric(horizontal=8, vertical=4), bgcolor=background, border_radius=5, content=ft.Text(status, size=8, color=foreground))

    def show_message(self, message: str) -> None:
        show_snack(self.page, message)


DriveEaseDashboard = UserDashboard

"""Responsive, backend-backed customer dashboard."""

from __future__ import annotations

import datetime
from typing import Any, Callable

import flet as ft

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
        self.payments_data: list[dict[str, Any]] = []
        self.transaction_filter = "all"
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
            "transactions": self.transactions,
            "cars": self.browse_cars,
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
            "transactions": "Transactions",
            "cars": "Browse cars",
            "settings": "Settings",
        }.get(self.current_screen, "Overview")

    def handle_navigation(self, label: str) -> None:
        actions = {
            "Overview": self.overview,
            "Create reservation": self.show_reservation,
            "My reservations": self.reservations,
            "Transactions": self.transactions,
            "Browse cars": self.browse_cars,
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
        name = self.current_user.get("full_name", "DriveEase member")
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
        user_menu = ft.PopupMenuButton(
            tooltip="Open profile menu",
            menu_position=ft.PopupMenuPosition.UNDER,
            popup_animation_style=ft.AnimationStyle(
                duration=220,
                reverse_duration=180,
                curve=ft.AnimationCurve.EASE_OUT,
                reverse_curve=ft.AnimationCurve.EASE_IN,
            ),
            bgcolor=c["card"],
            shape=ft.RoundedRectangleBorder(radius=12),
            content=ft.Container(
                padding=ft.Padding.symmetric(horizontal=8, vertical=4),
                bgcolor=c["soft"],
                border_radius=20,
                content=ft.Row(
                    tight=True,
                    spacing=6,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        self._profile_avatar(11),
                        ft.Text(name, size=10, weight=ft.FontWeight.W_600, color=c["text"]),
                        ft.Icon(ft.Icons.ARROW_DROP_DOWN, size=16, color=c["muted"]),
                    ],
                ),
            ),
            items=[
                ft.PopupMenuItem(
                    content="Profile & Settings",
                    icon=ft.Icons.PERSON_OUTLINE,
                    on_click=lambda _e: self.settings(),
                ),
                ft.PopupMenuItem(
                    content="My reservations",
                    icon=ft.Icons.CALENDAR_MONTH,
                    on_click=lambda _e: self.reservations(),
                ),
                ft.PopupMenuItem(
                    content="Log out",
                    icon=ft.Icons.LOGOUT,
                    on_click=lambda _e: self._end_session(),
                ),
            ],
        )
        controls.append(user_menu)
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
                    ft.Text("Payments: GCash, Credit Card (online demo), or Cash at the desk.", size=11, color=c["muted"]),
                    ft.Text("Support hotline: (02) 8555-0199 · support@driveease.ph", size=11, weight=ft.FontWeight.W_600, color=c["primary"]),
                ],
            ),
            actions=[ft.FilledButton("Close", on_click=lambda _e: self.page.pop_dialog())],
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
                ft.TextButton("View reservations", on_click=lambda _e: (self.page.pop_dialog(), self.reservations())),
                ft.FilledButton("Close", on_click=lambda _e: self.page.pop_dialog()),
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

    def _load_payments(self) -> bool:
        try:
            self.payments_data = self.api.list_payments() or []
            return True
        except ApiError as exc:
            self.payments_data = []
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
                ft.TextButton("Keep reservation", on_click=lambda _e: self.page.pop_dialog()),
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
            self.page.pop_dialog()
            self.show_message("Reservation cancelled.")
            self.reservations_data = self.api.list_reservations()
            self.refresh_screen()
        except ApiError as exc:
            self.page.pop_dialog()
            self.show_message(str(exc))

    def _reservation_card(self, reservation: dict[str, Any], compact: bool = False) -> ft.Container:
        car_name = self._car_name(reservation)
        raw_status = str(reservation.get("status", "confirmed"))
        status = raw_status.replace("_", " ").title()
        pay_status = str(reservation.get("payment_status", "unpaid")).replace("_", " ").title()
        grand_total = money_value(reservation.get("grand_total") or reservation.get("total_price") or 0)
        amount_paid = money_value(reservation.get("amount_paid") or 0)
        balance_due = max(0, grand_total - amount_paid)
        late_fee = money_value(reservation.get("late_fee") or 0)
        fuel_fee = money_value(reservation.get("fuel_fee") or 0)
        damage_fee = money_value(reservation.get("damage_fee") or 0)
        c = self.c
        today_iso = datetime.date.today().isoformat()
        is_future_confirmed = raw_status == "confirmed" and str(reservation.get("start_date", "")) > today_iso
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
            if fuel_fee > 0:
                extras.append(f"Fuel charge: {self._money(fuel_fee)}")
            if damage_fee > 0:
                extras.append(f"Other fees: {self._money(damage_fee)}")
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
                action_buttons.append(ft.TextButton(
                    "Edit",
                    on_click=lambda _e, item=reservation: self._edit_reservation_dialog(item),
                    style=ft.ButtonStyle(color=c["primary"]),
                ))
                action_buttons.append(ft.TextButton(
                    "Cancel reservation",
                    on_click=lambda _e, rid=int(reservation["id"]): self._confirm_cancel(rid),
                    style=ft.ButtonStyle(color=c["danger_text"]),
                ))
            if action_buttons:
                card_controls.append(ft.Row(alignment=ft.MainAxisAlignment.END, spacing=6, controls=action_buttons))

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
            label="Payment method",
            value="gcash",
            options=[
                ft.dropdown.Option("gcash", "GCash"),
                ft.dropdown.Option("card", "Credit Card"),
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
        fields = ft.Column(tight=True, spacing=10, controls=[phone_field])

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
            try:
                self.api.pay_online(payload)
            except ApiError as exc:
                show_error(str(exc))
                return
            self.page.pop_dialog()
            self.show_message("Payment successful. Your receipt is ready.")
            self.reservations_data = self.api.list_reservations()
            self.refresh_screen()
            # Keep the booking dict in sync so the receipt shows the new balance.
            for item in self.reservations_data:
                if item.get("id") == reservation.get("id"):
                    self._receipt_dialog(item)
                    break

        refresh_fields()
        self.page.show_dialog(ft.AlertDialog(
            modal=True,
            scrollable=True,
            bgcolor=c["card"],
            shape=ft.RoundedRectangleBorder(radius=18),
            title=ft.Text(f"Pay reservation {reservation.get('reference', '')}", color=c["text"], weight=ft.FontWeight.BOLD),
            content=ft.Container(
                width=self._dialog_width(430),
                content=ft.Column(tight=True, spacing=10, controls=[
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
                ft.TextButton("Cancel", on_click=lambda _e: self.page.pop_dialog()),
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
        late_minutes = int(receipt.get("late_minutes") or 0)
        if receipt.get("late_fee"):
            label = f"Late fee ({late_minutes} min)" if late_minutes else "Late fee"
            lines.append(row(label, self._money(receipt.get("late_fee", 0))))
        if receipt.get("fuel_fee"):
            lines.append(row("Fuel charge", self._money(receipt.get("fuel_fee", 0))))
        if receipt.get("damage_fee"):
            lines.append(row("Other / damage fees", self._money(receipt.get("damage_fee", 0))))
        if receipt.get("deposit_collected"):
            lines.append(ft.Divider(height=1, color=c["border"]))
            lines.append(row("Security deposit", self._money(receipt.get("deposit_collected", 0))))
            if receipt.get("deposit_deducted"):
                lines.append(row("Deposit deducted", self._money(receipt.get("deposit_deducted", 0))))
            if receipt.get("deposit_refunded"):
                lines.append(row("Deposit refunded", self._money(receipt.get("deposit_refunded", 0))))
            if receipt.get("additional_payment"):
                lines.append(row("Additional payment", self._money(receipt.get("additional_payment", 0))))
        payments = receipt.get("payments") or []
        if payments:
            lines.append(ft.Divider(height=1, color=c["border"]))
            for p in payments:
                method_label = str(p.get("method", "")).replace("_", " ").upper()
                ref = str(p.get("transaction_reference") or "—")
                lines.append(row(f"Payment · {method_label}", f"{self._money(p.get('amount', 0))} · {ref}"))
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
            actions=[ft.FilledButton("Close", on_click=lambda _e: self.page.pop_dialog(), style=ft.ButtonStyle(bgcolor=c["accent"], color=c["on_accent"]))],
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
            self.page.pop_dialog()
            self.show_message("Reservation updated.")
            self.reservations_data = self.api.list_reservations()
            self.refresh_screen()

        self.page.show_dialog(ft.AlertDialog(
            modal=True,
            bgcolor=c["card"],
            title=ft.Text(f"Edit {reservation.get('reference', 'Reservation')}", color=c["text"]),
            content=ft.Container(
                width=self._dialog_width(440),
                content=ft.Column(tight=True, spacing=10, controls=[start_field, end_field, note_field]),
            ),
            actions=[
                ft.TextButton("Cancel", on_click=lambda _e: self.page.pop_dialog()),
                ft.FilledButton("Save changes", on_click=submit, style=ft.ButtonStyle(bgcolor=c["accent"], color=c["on_accent"])),
            ],
        ))

    # ---------- transactions ----------

    def transactions(self, _event: ft.ControlEvent | None = None) -> None:
        self.set_screen("transactions")
        self._load_reservations()
        self._load_payments()
        c = self.c
        items = sorted(
            self.reservations_data,
            key=lambda item: (str(item.get("created_at") or ""), int(item.get("id") or 0)),
            reverse=True,
        )
        current_items = [
            item for item in items
            if str(item.get("status", "")) in {"confirmed", "on_rent"}
        ]
        completed_items = [
            item for item in items
            if str(item.get("status", "")) == "completed"
        ]
        selected = getattr(self, "transaction_filter", "all")
        visible = {
            "all": items,
            "current": current_items,
            "completed": completed_items,
        }.get(selected, items)
        visible_ids = {int(item.get("id") or 0) for item in visible}
        payments = sorted(
            self.payments_data,
            key=lambda item: (
                str(item.get("paid_at") or item.get("created_at") or ""),
                int(item.get("id") or 0),
            ),
            reverse=True,
        )
        if selected != "all":
            payments = [
                payment for payment in payments
                if int(payment.get("reservation_id") or 0) in visible_ids
            ]
        active_items = [
            item for item in items
            if str(item.get("status", "")) != "cancelled"
        ]
        total_paid = sum(money_value(item.get("amount_paid") or 0) for item in active_items)
        outstanding = sum(
            max(
                0,
                money_value(item.get("grand_total") or item.get("total_price") or 0)
                - money_value(item.get("amount_paid") or 0),
            )
            for item in active_items
        )
        cards = [self._reservation_card(item) for item in visible]
        payment_rows = [self._transaction_payment_row(payment) for payment in payments]
        self._mount_content(self._screen(
            "Transactions",
            [
                self._heading(
                    "Transactions",
                    "Your current bookings, completed trips, and full payment history.",
                    "＋ Create reservation",
                    self.show_reservation,
                ),
                self._metric_cards([
                    ("Current transactions", str(len(current_items)), "Active or upcoming bookings", c["positive_text"]),
                    ("Completed transactions", str(len(completed_items)), "Finished rentals", None),
                    ("Total paid", self._money(total_paid), "Across your bookings", c["positive_text"]),
                    ("Outstanding balance", self._money(outstanding), "Balance still due", c["warning_text"] if outstanding else None),
                ]),
                self._surface(ft.Column(spacing=12, controls=[
                    self._tabs(
                        (
                            ("all", "All transactions"),
                            ("current", "Current"),
                            ("completed", "Completed"),
                        ),
                        selected,
                        self._set_transaction_filter,
                    ),
                    ft.Column(spacing=8, controls=cards or [
                        ft.Text(
                            "No transactions in this view yet.",
                            size=11,
                            color=c["muted"],
                        )
                    ]),
                ])),
                self._surface(ft.Column(spacing=10, controls=[
                    ft.Column(spacing=2, controls=[
                        ft.Text("Payment history", size=15, weight=ft.FontWeight.BOLD, color=c["text"]),
                        ft.Text("Every payment recorded on your bookings.", size=10, color=c["muted"]),
                    ]),
                    ft.Column(spacing=8, controls=payment_rows or [
                        ft.Text("No payments recorded yet.", size=11, color=c["muted"])
                    ]),
                ])),
            ],
        ))
        self.page.update()

    def _set_transaction_filter(self, key: str) -> None:
        self.transaction_filter = key
        self.transactions()

    def _transaction_payment_row(self, payment: dict[str, Any]) -> ft.Container:
        c = self.c
        method_labels = {
            "cash": "Cash",
            "gcash": "GCash",
            "card": "Credit Card",
        }
        method = method_labels.get(
            str(payment.get("method", "")).lower(),
            str(payment.get("method", "—")).title(),
        )
        type_label = str(payment.get("payment_type", "rental")).replace("_", " ").title()
        status_label = str(payment.get("status", "paid")).replace("_", " ").title()
        when = str(payment.get("paid_at") or payment.get("created_at") or "").replace("T", " ")[:16] or "—"
        reference = str(payment.get("transaction_reference") or f"PAY-{payment.get('id')}")
        booking = str(payment.get("reservation_reference") or f"#{payment.get('reservation_id')}")
        car = str(payment.get("car_name") or "—")
        details = ft.Column(spacing=2, expand=True, controls=[
            ft.Row(spacing=6, wrap=True, controls=[
                ft.Text(reference, size=10.5, weight=ft.FontWeight.BOLD, color=c["primary"]),
                self._status_pill(type_label),
                self._status_pill(status_label),
            ]),
            ft.Text(f"{booking} · {car}", size=10, color=c["text"]),
            ft.Text(f"{method} · {when}", size=9, color=c["muted"]),
        ])
        return ft.Container(
            padding=10,
            bgcolor=c["soft"],
            border=ft.Border.all(1, c["border"]),
            border_radius=9,
            content=ft.Row(
                spacing=10,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    details,
                    ft.Text(
                        self._money(payment.get("amount")),
                        size=12,
                        weight=ft.FontWeight.BOLD,
                        color=c["text"],
                    ),
                ],
            ),
        )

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
        search_width = max(180, min(420, int((self.page.width or 1200) - 300)))
        self.car_search = ft.TextField(
            hint_text="Search by brand, model, or category",
            value=search,
            prefix_icon=ft.Icons.SEARCH,
            width=search_width,
            height=46,
            on_submit=lambda _e: self.browse_cars(),
            border=border_style,
        )
        self.car_from_date = DateField(
            self.c, "From date", from_val,
            date_format="%Y-%m-%d", plain=True,
            width=165, height=46, min_date=datetime.date.today(),
        )
        self.car_to_date = DateField(
            self.c, "To date", to_val,
            date_format="%Y-%m-%d", plain=True,
            width=165, height=46, min_date=datetime.date.today(),
        )
        self._render_browse_cars()

    def _render_browse_cars(self) -> None:
        p = self.theme.palette
        from_val = (self.car_from_date.value or "").strip() if self.car_from_date else ""
        to_val = (self.car_to_date.value or "").strip() if self.car_to_date else ""
        controls: list[ft.Control] = [
            self._heading("Browse cars", "Find the perfect vehicle for your next trip."),
            ft.Row(
                spacing=8,
                wrap=True,
                controls=[
                    self.car_search,
                    self.car_from_date,
                    self.car_to_date,
                    ft.FilledButton("Search", on_click=lambda _e: self.browse_cars()),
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
        self.page.snack_bar = ft.SnackBar(ft.Text(message))
        self.page.snack_bar.open = True
        self.page.update()


DriveEaseDashboard = UserDashboard

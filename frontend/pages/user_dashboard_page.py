"""Responsive, backend-backed customer dashboard."""

from __future__ import annotations

import datetime
from typing import Any, Callable

import flet as ft

from assets.styles import AppTheme
from components.sidebar import Sidebar
from pages.reservation_page import ReservationPage
from services.api_client import ApiClient, ApiError


class UserDashboard:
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
        ).build()

    def toggle_theme(self, _event: ft.ControlEvent | None = None) -> None:
        if self.reservation_page is not None:
            self.reservation_page.read_draft()
        self.theme.toggle()
        self.apply_theme()
        self.refresh_screen()

    def _handle_resize(self, _event: ft.ControlEvent | None = None) -> None:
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
            "settings": "Settings",
        }.get(self.current_screen, "Overview")

    def handle_navigation(self, label: str) -> None:
        actions = {
            "Overview": self.overview,
            "Create reservation": self.show_reservation,
            "My reservations": self.reservations,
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
                ft.Container(
                    width=190,
                    height=32,
                    padding=ft.Padding.symmetric(horizontal=9),
                    bgcolor=c["soft"],
                    border_radius=8,
                    content=ft.Row(
                        spacing=6,
                        controls=[
                            ft.Icon(ft.Icons.SEARCH, size=13, color=c["muted"]),
                            ft.Text("Browse cars", size=9, color=c["muted"], expand=True),
                        ],
                    ),
                ),
                ft.IconButton(icon=ft.Icons.HELP_OUTLINE, icon_color=c["muted"], icon_size=16, tooltip="Help"),
                ft.IconButton(icon=ft.Icons.NOTIFICATIONS_NONE, icon_color=c["muted"], icon_size=16, tooltip="Notifications"),
            ])
        controls.append(ft.Text(name, size=10, weight=ft.FontWeight.W_600, color=c["text"]))
        return ft.Container(
            height=56,
            padding=ft.Padding.symmetric(horizontal=16 if self.compact else 26),
            bgcolor=c["card"],
            content=ft.Row(vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=controls),
        )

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

    def _load_cars(self, search: str = "") -> bool:
        try:
            self.cars = self.api.list_cars(search=search, available_only=False)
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
        status = str(reservation.get("status", "confirmed")).replace("_", " ").title()
        c = self.c
        can_cancel = (
            not compact
            and status == "Confirmed"
            and str(reservation.get("start_date", "")) >= datetime.date.today().isoformat()
        )
        card_controls: list[ft.Control] = [
            ft.Row(spacing=8, controls=[
                ft.Text(reservation.get("reference", "Reservation"), size=10, weight=ft.FontWeight.BOLD, color=c["primary"], expand=True),
                self._status_pill(status),
            ]),
            ft.Text(car_name, size=14, weight=ft.FontWeight.BOLD, color=c["text"]),
            ft.Text(f"{self._date_text(reservation.get('start_date'))} – {self._date_text(reservation.get('end_date'))}", size=10, color=c["muted"]),
            ft.Row(spacing=16, controls=[
                ft.Text(f"{reservation.get('pickup_location', '')} → {reservation.get('dropoff_location', '')}", size=10, color=c["text"], expand=True),
                ft.Text(f"${float(reservation.get('total_price', 0)):,.2f}", size=12, weight=ft.FontWeight.BOLD, color=c["text"]),
            ]),
        ]
        if can_cancel:
            card_controls.append(
                ft.Row(
                    alignment=ft.MainAxisAlignment.END,
                    controls=[ft.TextButton(
                        "Cancel reservation",
                        on_click=lambda _e, rid=int(reservation["id"]): self._confirm_cancel(rid),
                        style=ft.ButtonStyle(color=c["danger_text"]),
                    )],
                )
            )
        return ft.Container(
            padding=12,
            bgcolor=c["soft"] if compact else c["card"],
            border=ft.Border.all(1, c["border"]) if not compact else None,
            border_radius=9,
            content=ft.Column(spacing=7, controls=card_controls),
        )

    # ---------- browse cars ----------

    def browse_cars(self, _event: ft.ControlEvent | None = None) -> None:
        self.set_screen("cars")
        search = self.car_search.value if self.car_search is not None else ""
        self._load_cars(search or "")
        self.car_search = ft.TextField(
            hint_text="Search by brand, model, or category",
            value=search,
            prefix_icon=ft.Icons.SEARCH,
            expand=True,
            height=42,
            on_submit=lambda _e: self.browse_cars(),
            border={
                ft.ControlState.DEFAULT: ft.OutlineInputBorder(
                    border_radius=9,
                    side=ft.BorderSide(color=self.c["border"]),
                ),
                ft.ControlState.FOCUSED: ft.OutlineInputBorder(
                    border_radius=9,
                    side=ft.BorderSide(color=self.c["primary"]),
                ),
            },
        )
        cards = [self._car_card(car) for car in self.cars]
        self._mount_content(self._screen(
            "Browse cars",
            [
                self._heading("Find your next drive.", "Live fleet availability from the backend."),
                ft.Row(spacing=8, controls=[self.car_search, ft.FilledButton("Search", on_click=lambda _e: self.browse_cars())]),
                ft.ResponsiveRow(spacing=12, run_spacing=12, controls=cards or [
                    ft.Container(col={"xs": 12}, content=ft.Text("No cars found. Add fleet vehicles from a staff account.", size=11, color=self.c["muted"]))
                ]),
            ],
        ))
        self.page.update()

    def _car_card(self, car: dict[str, Any]) -> ft.Container:
        c = self.c
        available = bool(car.get("is_available", True))
        name = f"{car.get('brand', '')} {car.get('model', '')}".strip()
        button = ft.FilledButton(
            "Book this car",
            on_click=lambda _e, selected=car: self._book_car(selected),
            disabled=not available,
            height=34,
            style=ft.ButtonStyle(bgcolor=c["accent"], color=c["on_accent"]),
        )
        return ft.Container(
            col={"xs": 12, "sm": 6, "md": 4},
            padding=16,
            bgcolor=c["card"],
            border=ft.Border.all(1, c["border"]),
            border_radius=11,
            content=ft.Column(spacing=8, controls=[
                ft.Container(height=100, alignment=ft.Alignment(0, 0), bgcolor=c["soft"], border_radius=9, content=ft.Icon(ft.Icons.DIRECTIONS_CAR_FILLED, size=48, color=c["primary"])),
                ft.Row(controls=[ft.Text(name, size=15, weight=ft.FontWeight.BOLD, color=c["text"], expand=True), ft.Text(f"★ {car.get('rating', 0)}", size=10, color=c["muted"])]),
                ft.Text(f"{car.get('category', 'Car')} · {car.get('transmission', 'Automatic')} · {car.get('seats', 5)} seats", size=10, color=c["muted"]),
                ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[ft.Text(f"${float(car.get('price_per_day', 0)):,.2f} / day", size=13, weight=ft.FontWeight.BOLD, color=c["primary"]), button]),
            ]),
        )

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
                cars=self.cars,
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
        user = self.current_user
        profile = self._surface(ft.Column(spacing=10, controls=[
            ft.Text("Account profile", size=16, weight=ft.FontWeight.BOLD, color=self.c["text"]),
            ft.Text("Name", size=10, color=self.c["muted"]),
            ft.Text(user.get("full_name", "—"), size=13, color=self.c["text"]),
            ft.Text("Email", size=10, color=self.c["muted"]),
            ft.Text(user.get("email", "—"), size=13, color=self.c["text"]),
            ft.Text("Phone", size=10, color=self.c["muted"]),
            ft.Text(user.get("phone") or "Not provided", size=13, color=self.c["text"]),
            ft.Text("Account status", size=10, color=self.c["muted"]),
            ft.Text("Active", size=13, color=self.c["positive_text"]),
        ]))
        security = self._surface(ft.Column(spacing=10, controls=[
            ft.Text("Session", size=16, weight=ft.FontWeight.BOLD, color=self.c["text"]),
            ft.Text("Sign out from this DriveEase account on this device.", size=11, color=self.c["muted"]),
            ft.FilledButton(
                "Log out",
                icon=ft.Icons.LOGOUT,
                on_click=lambda _e: self.on_logout() if self.on_logout else self.api.logout(),
                style=ft.ButtonStyle(bgcolor=self.c["danger_text"], color="#FFFFFF"),
            ),
        ]))
        self._mount_content(self._screen(
            "Settings",
            [
                self._heading("Settings", "Manage your account and current session."),
                ft.ResponsiveRow(spacing=12, run_spacing=12, controls=[
                    ft.Container(col={"xs": 12, "md": 7}, content=profile),
                    ft.Container(col={"xs": 12, "md": 5}, content=security),
                ]),
            ],
        ))
        self.page.update()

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
        }
        background, foreground = styles.get(status, (c["soft"], c["muted"]))
        return ft.Container(padding=ft.Padding.symmetric(horizontal=8, vertical=4), bgcolor=background, border_radius=5, content=ft.Text(status, size=8, color=foreground))

    def show_message(self, message: str) -> None:
        self.page.snack_bar = ft.SnackBar(ft.Text(message))
        self.page.snack_bar.open = True
        self.page.update()


DriveEaseDashboard = UserDashboard

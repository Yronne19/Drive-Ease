"""Shared operations console behind the admin and staff dashboards.

The shell owns the sidebar, the top bar, the data from the backend API and the
building blocks that every operations screen uses. ``AdminDashboard`` and
``StaffDashboard`` only add their own navigation and screens.
"""

from __future__ import annotations

import datetime
from typing import Any, Callable

import flet as ft

from assets.styles import AppTheme
from pages.settings_panel import SettingsPanel
from services.api_client import ApiClient, ApiError
from utils.formatters import money_value, parse_money_input


class ConsoleShell(SettingsPanel):
    """Sidebar, top bar and shared pieces of an operations workspace."""

    TITLE = "DriveEase | Workspace"
    NAV: tuple[tuple[str, str, str], ...] = ()

    RESERVATION_HEADERS = (
        "Reservation",
        "Customer",
        "Vehicle",
        "Rental period",
        "Total",
        "Status",
        "Actions",
    )
    RESERVATION_FLEX = (11, 15, 13, 13, 8, 9, 14)

    def __init__(
        self,
        page: ft.Page,
        api: ApiClient | None = None,
        current_user: dict[str, Any] | None = None,
        theme: AppTheme | None = None,
        initial_screen: str | None = None,
        on_logout: Callable[[], None] | None = None,
    ) -> None:
        self.page = page
        self.api = api or ApiClient()
        self.current_user = current_user or {}
        self.theme = theme or AppTheme()
        self.on_logout = on_logout
        self.current_screen = initial_screen or (self.NAV[0][0] if self.NAV else "settings")
        self.compact = self._available_width() < 860

        self.reservations: list[dict[str, Any]] = []
        self.cars: list[dict[str, Any]] = []
        self.users: list[dict[str, Any]] = []
        self.payments: list[dict[str, Any]] = []
        self.payment_summary: dict[str, Any] = {}
        self.maintenance_records: list[dict[str, Any]] = []

        self._init_settings()

        self.reservation_filter = "all"
        self.history_filter = "all"
        self.transaction_filter = "all"
        self.search_text = ""

        self.content_area = ft.Container(
            expand=True,
            bgcolor=self.theme.palette.page_bg,
        )
        self.root = ft.Row(
            expand=True,
            spacing=0,
            controls=[self._sidebar(), self.content_area],
        )
        self.page.add(self.root)
        self.page.on_resize = self._handle_resize
        self.theme.apply(self.page)
        self.refresh()

    # ---------- theme and colours ----------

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

    def toggle_theme(self, _event: ft.ControlEvent | None = None) -> None:
        self.theme.toggle()
        self.theme.apply(self.page)
        self.refresh()

    def _handle_resize(self, _event: ft.ControlEvent | None = None) -> None:
        compact = self._available_width() < 860
        if compact != self.compact:
            self.compact = compact
            self.refresh()

    # ---------- screen switching ----------

    def screen_builders(self) -> dict[str, Callable[[], None]]:
        """Return the screen methods of this workspace."""
        return {"settings": self.settings}

    def refresh(self) -> None:
        """Draw the sidebar and the active screen again."""
        builders = self.screen_builders()
        builder = builders.get(self.current_screen) or builders.get(self.NAV[0][0])
        try:
            if builder is not None:
                builder()
        except Exception as exc:  # Keep a visible error instead of a blank page.
            self._render_error(exc)
        self.page.update()

    def navigate(self, key: str) -> None:
        self.current_screen = key
        self.search_text = ""
        self.refresh()

    def _screen_title(self, key: str) -> str:
        for item_key, label, _icon in self.NAV:
            if item_key == key:
                return label
        return key.title()

    def _available_width(self) -> int:
        """Width left beside the fixed 220 px sidebar."""
        return max(320, int((self.page.width or 1200) - 220))

    def _mount(self, content: ft.Control) -> None:
        self.content_area = ft.Container(
            expand=True,
            padding=0,
            bgcolor=self.c["page"],
            content=content,
        )
        self.root.controls = [self._sidebar(), self.content_area]

    def _render_error(self, error: Exception) -> None:
        c = self.c
        self._mount(ft.Container(
            expand=True,
            alignment=ft.Alignment(0, 0),
            padding=40,
            content=ft.Column(
                tight=True,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=10,
                controls=[
                    ft.Icon(ft.Icons.ERROR_OUTLINE, size=38, color=c["danger_text"]),
                    ft.Text("This page could not be loaded.", size=18, weight=ft.FontWeight.BOLD, color=c["text"]),
                    ft.Text(str(error), size=11, color=c["muted"], text_align=ft.TextAlign.CENTER),
                    ft.FilledButton("Try again", on_click=lambda _e: self.refresh()),
                ],
            ),
        ))

    # ---------- sidebar and top bar ----------

    def _initials(self) -> str:
        name = self.current_user.get("full_name", "DriveEase member")
        return "".join(part[0] for part in name.split()[:2]).upper() or "DE"

    def _role_label(self) -> str:
        role = str(self.current_user.get("role", "")).strip()
        return {"admin": "Administrator", "staff": "Operations staff"}.get(role, "Workspace member")

    def _nav_item(self, key: str, label: str, icon: str) -> ft.Container:
        p = self.theme.palette
        selected = key == self.current_screen
        return ft.Container(
            padding=ft.Padding.symmetric(horizontal=10, vertical=7),
            border_radius=7,
            bgcolor=p.sidebar_selected if selected else None,
            on_click=lambda _e, item=key: self.navigate(item),
            content=ft.Row(
                spacing=10,
                controls=[
                    ft.Icon(icon, size=16, color=p.accent if selected else p.sidebar_muted),
                    ft.Text(
                        label,
                        size=11.5,
                        color=p.sidebar_text if selected else p.sidebar_muted,
                        weight=ft.FontWeight.W_600 if selected else ft.FontWeight.NORMAL,
                        no_wrap=True,
                    ),
                ],
            ),
        )

    def _sidebar(self) -> ft.Container:
        p = self.theme.palette
        nav = [self._nav_item(key, label, icon) for key, label, icon in self.NAV]
        return ft.Container(
            width=220,
            padding=ft.Padding.symmetric(horizontal=12, vertical=18),
            bgcolor=p.sidebar_bg,
            content=ft.Column(
                expand=True,
                spacing=10,
                controls=[
                    ft.Column(
                        spacing=2,
                        controls=[
                            ft.Text("Drive Ease", size=22, weight=ft.FontWeight.BOLD, color=p.sidebar_text),
                            ft.Text("CAR RENTAL MANAGER", size=7, weight=ft.FontWeight.W_600, color=p.sidebar_muted),
                        ],
                    ),
                    ft.Text("WORKSPACE", size=8, weight=ft.FontWeight.W_600, color=p.sidebar_muted),
                    ft.Column(spacing=3, controls=nav),
                    ft.Container(expand=True),
                    ft.Container(
                        padding=10,
                        bgcolor=p.sidebar_selected,
                        border_radius=9,
                        content=ft.Column(
                            spacing=3,
                            controls=[
                                ft.Text("A little less admin.", size=11, weight=ft.FontWeight.BOLD, color=p.sidebar_text),
                                ft.Text("A lot more open road.", size=9.5, color=p.sidebar_muted),
                                ft.TextButton(
                                    "Explore your plan ↗",
                                    on_click=lambda _e: self.show_message("Plan details are managed on your DriveEase account."),
                                    style=ft.ButtonStyle(color=p.accent, padding=ft.Padding.only(top=4, left=0)),
                                ),
                            ],
                        ),
                    ),
                    ft.Container(
                        padding=ft.Padding.only(top=8),
                        border=ft.Border.only(top=ft.BorderSide(1, p.sidebar_border)),
                        content=ft.Row(
                            spacing=8,
                            controls=[
                                self._profile_avatar(14),
                                ft.Column(
                                    spacing=1,
                                    expand=True,
                                    controls=[
                                        ft.Text(
                                            self.current_user.get("full_name", "DriveEase member"),
                                            size=10,
                                            weight=ft.FontWeight.W_600,
                                            color=p.sidebar_text,
                                            no_wrap=True,
                                            overflow=ft.TextOverflow.ELLIPSIS,
                                        ),
                                        ft.Text(self._role_label(), size=8.5, color=p.sidebar_muted, no_wrap=True),
                                    ],
                                ),
                                ft.IconButton(
                                    icon=ft.Icons.LOGOUT,
                                    icon_size=14,
                                    icon_color=p.sidebar_muted,
                                    tooltip="Log out",
                                    on_click=self._logout,
                                ),
                            ],
                        ),
                    ),
                ],
            ),
        )

    def _topbar(self, section: str) -> ft.Container:
        c = self.c
        return ft.Container(
            height=54,
            padding=ft.Padding.symmetric(horizontal=26 if not self.compact else 14),
            bgcolor=c["card"],
            border=ft.Border.only(bottom=ft.BorderSide(1, c["border"])),
            content=ft.Row(
                spacing=8,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Text("Workspace", size=10, color=c["muted"]),
                    ft.Text("/", size=10, color=c["border"]),
                    ft.Text(section, size=10, weight=ft.FontWeight.W_600, color=c["text"]),
                    ft.Container(expand=True),
                    ft.IconButton(
                        icon=ft.Icons.HELP_OUTLINE,
                        icon_size=15,
                        icon_color=c["muted"],
                        tooltip="Help",
                        on_click=lambda _e: self.show_message("Support: support@driveease.com"),
                    ),
                    ft.IconButton(
                        icon=ft.Icons.NOTIFICATIONS_NONE,
                        icon_size=15,
                        icon_color=c["muted"],
                        tooltip="Notifications",
                        on_click=lambda _e: self.show_message("No new notifications."),
                    ),
                    ft.Container(width=1, height=18, bgcolor=c["border"]),
                    # ft.Container(
                    #     padding=ft.Padding.symmetric(horizontal=8, vertical=4),
                    #     bgcolor=c["soft"],
                    #     border_radius=6,
                    #     content=ft.Row(
                    #         tight=True,
                    #         spacing=4,
                    #         controls=[
                    #             ft.Text("HQ", size=9, weight=ft.FontWeight.W_600, color=c["text"]),
                    #             ft.Icon(ft.Icons.ARROW_DROP_DOWN, size=13, color=c["muted"]),
                    #         ],
                    #     ),
                    # ),
                    ft.PopupMenuButton(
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
                            border_radius=18,
                            content=ft.Row(
                                tight=True,
                                spacing=5,
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                controls=[
                                    self._profile_avatar(12),
                                    ft.Icon(ft.Icons.ARROW_DROP_DOWN, size=16, color=c["muted"]),
                                ],
                            ),
                        ),
                        items=[
                            ft.PopupMenuItem(
                                content="Profile & Settings",
                                icon=ft.Icons.PERSON_OUTLINE,
                                on_click=lambda _e: self.navigate("settings"),
                            ),
                            ft.PopupMenuItem(
                                content="Reservations",
                                icon=ft.Icons.CALENDAR_MONTH,
                                on_click=lambda _e: self.navigate("reservations"),
                            ),
                            ft.PopupMenuItem(
                                content="Log out",
                                icon=ft.Icons.LOGOUT,
                                on_click=lambda _e: self._logout(),
                            ),
                        ],
                    ),
                    ft.IconButton(
                        icon=ft.Icons.LIGHT_MODE_OUTLINED if self.is_dark else ft.Icons.DARK_MODE_OUTLINED,
                        icon_size=15,
                        icon_color=c["muted"],
                        tooltip="Toggle theme",
                        on_click=self.toggle_theme,
                    ),
                ],
            ),
        )

    def _screen(self, section: str, controls: list[ft.Control]) -> ft.Column:
        return ft.Column(
            expand=True,
            spacing=0,
            controls=[
                self._topbar(section),
                ft.Container(
                    expand=True,
                    bgcolor=self.c["page"],
                    padding=ft.Padding.symmetric(
                        horizontal=14 if self.compact else 26,
                        vertical=14 if self.compact else 20,
                    ),
                    content=ft.ListView(
                        expand=True,
                        spacing=14,
                        controls=controls,
                    ),
                ),
            ],
        )

    # ---------- shared building blocks ----------

    def _heading(
        self,
        title: str,
        subtitle: str,
        action_label: str = "",
        action: Callable | None = None,
    ) -> ft.Row:
        c = self.c
        action_control: ft.Control = ft.Container()
        if action_label:
            action_control = ft.FilledButton(
                action_label,
                on_click=action,
                height=33,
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
                ft.Column(
                    spacing=3,
                    expand=True,
                    controls=[
                        ft.Text(title, size=22 if not self.compact else 19, weight=ft.FontWeight.BOLD, color=c["text"]),
                        ft.Text(subtitle, size=10, color=c["muted"]),
                    ],
                ),
                action_control,
            ],
        )

    def _metric_cards(self, values: list[tuple[str, str, str, str | None]]) -> ft.Control:
        c = self.c
        controls = []
        for label, value, note, note_color in values:
            controls.append(ft.Container(
                expand=1,
                padding=14,
                bgcolor=c["card"],
                border=ft.Border.all(1, c["border"]),
                border_radius=10,
                content=ft.Column(spacing=5, controls=[
                    ft.Text(label, size=9.5, color=c["muted"]),
                    ft.Text(value, size=21, weight=ft.FontWeight.BOLD, color=c["text"]),
                    ft.Text(note, size=9, color=note_color or c["muted"]),
                ]),
            ))
        if self.compact:
            for card in controls:
                card.expand = None
            return ft.Column(
                spacing=10,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                controls=controls,
            )
        return ft.Row(spacing=10, controls=controls)

    def _surface(self, content: ft.Control, padding: int = 16) -> ft.Container:
        return ft.Container(
            padding=padding,
            bgcolor=self.c["card"],
            border=ft.Border.all(1, self.c["border"]),
            border_radius=10,
            content=content,
        )

    def _text(
        self,
        value: Any,
        size: float = 10.5,
        bold: bool = False,
        color: str | None = None,
        muted: bool = False,
    ) -> ft.Text:
        return ft.Text(
            str(value),
            size=size,
            weight=ft.FontWeight.W_600 if bold else None,
            color=color or (self.c["muted"] if muted else self.c["text"]),
            no_wrap=True,
            overflow=ft.TextOverflow.ELLIPSIS,
        )

    def _table(
        self,
        headers: tuple[str, ...],
        rows: list[list[ft.Control]],
        flexes: tuple[float, ...],
        empty_text: str = "Nothing to show yet.",
    ) -> ft.Column:
        c = self.c
        if self.compact:
            return self._compact_table(headers, rows, flexes, empty_text)

        def cell(content: ft.Control, flex: float) -> ft.Container:
            return ft.Container(expand=flex, content=content)

        header = ft.Container(
            padding=ft.Padding.symmetric(vertical=8, horizontal=4),
            border=ft.Border.only(bottom=ft.BorderSide(1, c["border"])),
            content=ft.Row(
                spacing=10,
                controls=[
                    cell(ft.Text(header_text.upper(), size=8, weight=ft.FontWeight.W_600, color=c["muted"], no_wrap=True), flex)
                    for header_text, flex in zip(headers, flexes)
                ],
            ),
        )
        if not rows:
            body: list[ft.Control] = [ft.Container(
                padding=ft.Padding.symmetric(vertical=24),
                content=ft.Text(empty_text, size=10.5, color=c["muted"]),
            )]
        else:
            body = [
                ft.Container(
                    padding=ft.Padding.symmetric(vertical=9, horizontal=4),
                    border=ft.Border.only(bottom=ft.BorderSide(1, c["border"])),
                    content=ft.Row(
                        spacing=10,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[cell(value, flex) for value, flex in zip(row, flexes)],
                    ),
                )
                for row in rows
            ]
        return ft.Column(spacing=0, controls=[header, *body])

    def _compact_table(
        self,
        headers: tuple[str, ...],
        rows: list[list[ft.Control]],
        flexes: tuple[float, ...],
        empty_text: str,
    ) -> ft.Column:
        """Keep every column readable on a narrow window; the card scrolls."""
        c = self.c
        total = sum(flexes) or 1
        widths = [max(58, int(920 * flex / total)) for flex in flexes]
        table_width = sum(widths) + 10 * (len(widths) - 1)

        def cells(values: list[ft.Control]) -> list[ft.Control]:
            return [
                ft.Container(width=width, content=value)
                for value, width in zip(values, widths)
            ]

        header = ft.Container(
            padding=ft.Padding.symmetric(vertical=8, horizontal=4),
            border=ft.Border.only(bottom=ft.BorderSide(1, c["border"])),
            content=ft.Row(
                spacing=10,
                controls=cells([
                    ft.Text(text.upper(), size=8, weight=ft.FontWeight.W_600, color=c["muted"], no_wrap=True)
                    for text in headers
                ]),
            ),
        )
        if not rows:
            body: list[ft.Control] = [ft.Container(
                padding=ft.Padding.symmetric(vertical=24),
                content=ft.Text(empty_text, size=10.5, color=c["muted"]),
            )]
        else:
            body = [
                ft.Container(
                    padding=ft.Padding.symmetric(vertical=9, horizontal=4),
                    border=ft.Border.only(bottom=ft.BorderSide(1, c["border"])),
                    content=ft.Row(
                        spacing=10,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=cells(row),
                    ),
                )
                for row in rows
            ]
        table = ft.Column(spacing=0, width=table_width, controls=[header, *body])
        return ft.Column(
            spacing=0,
            controls=[ft.Row(scroll=ft.ScrollMode.AUTO, controls=[table])],
        )

    def _search_box(self, hint: str, on_submit: Callable | None = None, width: int | None = 230) -> ft.TextField:
        c = self.c
        return ft.TextField(
            hint_text=hint,
            value=self.search_text,
            prefix_icon=ft.Icons.SEARCH,
            height=34,
            width=width,
            text_size=10,
            content_padding=ft.Padding.symmetric(horizontal=8, vertical=6),
            border=ft.InputBorder.NONE,
            border_radius=7,
            filled=True,
            fill_color=c["soft"],
            on_submit=on_submit,
        )

    def _status_pill(self, status: str) -> ft.Container:
        c = self.c
        key = str(status).lower()
        styles = {
            "confirmed": (c["blue_soft"], c["blue_text"], "Confirmed"),
            "on_rent": (c["warning"], c["warning_text"], "On rent"),
            "completed": (c["positive"], c["positive_text"], "Completed"),
            "cancelled": (c["danger_soft"], c["danger_text"], "Cancelled"),
            "paid": (c["positive"], c["positive_text"], "Paid"),
            "partial": (c["warning"], c["warning_text"], "Partial"),
            "unpaid": (c["danger_soft"], c["danger_text"], "Unpaid"),
            "pending": (c["warning"], c["warning_text"], "Pending"),
            "refunded": (c["blue_soft"], c["blue_text"], "Refunded"),
            "rental": (c["blue_soft"], c["blue_text"], "Rental"),
            "deposit": (c["warning"], c["warning_text"], "Deposit"),
            "late_fee": (c["danger_soft"], c["danger_text"], "Late fee"),
            "damage_fee": (c["danger_soft"], c["danger_text"], "Damage fee"),
            "refund": (c["danger_soft"], c["danger_text"], "Refund"),
            "open": (c["warning"], c["warning_text"], "Open"),
            "in_progress": (c["blue_soft"], c["blue_text"], "In progress"),
            "active": (c["positive"], c["positive_text"], "Active"),
            "inactive": (c["danger_soft"], c["danger_text"], "Inactive"),
            "late": (c["danger_soft"], c["danger_text"], "Late return"),
            "available": (c["positive"], c["positive_text"], "Available"),
            "rented": (c["warning"], c["warning_text"], "Rented"),
        }
        background, foreground, label = styles.get(
            key,
            (c["soft"], c["muted"], str(status).replace("_", " ").title() or "—"),
        )
        return ft.Container(
            padding=ft.Padding.symmetric(horizontal=7, vertical=3),
            bgcolor=background,
            border_radius=5,
            content=ft.Text(label, size=8, color=foreground, no_wrap=True),
        )

    # ---------- data ----------

    def load_reservations(self, force: bool = False) -> list[dict[str, Any]]:
        if force or not self.reservations:
            self.reservations = self.api.list_reservations() or []
        return self.reservations

    def load_cars(self, force: bool = False) -> list[dict[str, Any]]:
        if force or not self.cars:
            self.cars = self.api.list_cars() or []
        return self.cars

    def load_users(self, force: bool = False) -> list[dict[str, Any]]:
        if force or not self.users:
            self.users = self.api.list_users() or []
        return self.users

    def load_payments(self, force: bool = False) -> list[dict[str, Any]]:
        if force or not self.payments:
            self.payments = self.api.list_payments() or []
        return self.payments

    def load_payment_summary(self, force: bool = False) -> dict[str, Any]:
        if force or not self.payment_summary:
            self.payment_summary = self.api.get_payment_summary() or {}
        return self.payment_summary

    def load_maintenance(self, force: bool = False) -> list[dict[str, Any]]:
        if force or not self.maintenance_records:
            self.maintenance_records = self.api.list_maintenance() or []
        return self.maintenance_records

    # ---------- formatting ----------

    @staticmethod
    def _date_text(value: Any) -> str:
        if not value:
            return "—"
        try:
            return datetime.date.fromisoformat(str(value)[:10]).strftime("%b %d, %Y")
        except ValueError:
            return str(value)

    def _period(self, reservation: dict[str, Any]) -> str:
        return (
            f"{self._date_text(reservation.get('start_date'))} – "
            f"{self._date_text(reservation.get('end_date'))}"
        )

    @staticmethod
    def _days(reservation: dict[str, Any]) -> int:
        try:
            start = datetime.date.fromisoformat(str(reservation.get("start_date"))[:10])
            end = datetime.date.fromisoformat(str(reservation.get("end_date"))[:10])
            return max(1, (end - start).days)
        except ValueError:
            return 1

    def _customer_name(self, reservation: dict[str, Any]) -> str:
        customer = reservation.get("customer") or {}
        return customer.get("full_name") or reservation.get("driver_name") or "Guest"

    def _customer_email(self, reservation: dict[str, Any]) -> str:
        return (reservation.get("customer") or {}).get("email", "")

    def _car_name(self, reservation: dict[str, Any]) -> str:
        car = reservation.get("car") or {}
        return f"{car.get('brand', '')} {car.get('model', '')}".strip() or "—"

    def _sorted_reservations(self, reservations: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
        items = list(self.reservations if reservations is None else reservations)
        return sorted(
            items,
            key=lambda item: (str(item.get("created_at") or ""), int(item.get("id") or 0)),
            reverse=True,
        )

    def _search_reservations(self, reservations: list[dict[str, Any]]) -> list[dict[str, Any]]:
        query = self.search_text.strip().lower()
        if not query:
            return reservations
        return [
            item for item in reservations
            if query in str(item.get("reference", "")).lower()
            or query in self._customer_name(item).lower()
            or query in self._customer_email(item).lower()
            or query in self._car_name(item).lower()
        ]

    # ---------- reservation table ----------

    def _customer_cell(self, reservation: dict[str, Any]) -> ft.Column:
        return ft.Column(
            spacing=1,
            controls=[
                self._text(self._customer_name(reservation), bold=True),
                self._text(self._customer_email(reservation), size=8.5, muted=True),
            ],
        )

    def _action_buttons(self, reservation: dict[str, Any], allow_cancel: bool = True) -> ft.Row:
        c = self.c
        status = str(reservation.get("status", ""))
        buttons: list[ft.Control] = []
        if status == "confirmed":
            buttons.append(ft.TextButton(
                "Check-out" if self.compact else "Hand over",
                height=24,
                tooltip="Vehicle handover & check-out",
                on_click=lambda _e, item=reservation: self._checkout_dialog(item),
                style=ft.ButtonStyle(color=c["primary"], padding=ft.Padding.symmetric(horizontal=4)),
            ))
            if allow_cancel:
                buttons.append(ft.TextButton(
                    "Cancel",
                    height=24,
                    on_click=lambda _e, item=reservation: self._confirm_status(item, "cancelled"),
                    style=ft.ButtonStyle(color=c["danger_text"], padding=ft.Padding.symmetric(horizontal=4)),
                ))
        elif status == "on_rent":
            buttons.append(ft.TextButton(
                "Return" if self.compact else "Receive return",
                height=24,
                tooltip="Return inspection & settlement",
                on_click=lambda _e, item=reservation: self._return_dialog(item),
                style=ft.ButtonStyle(color=c["primary"], padding=ft.Padding.symmetric(horizontal=4)),
            ))
        if not buttons:
            buttons.append(ft.Text("—", size=9, color=c["muted"]))
        return ft.Row(spacing=2, controls=buttons)

    def _reservation_rows(
        self,
        reservations: list[dict[str, Any]],
        allow_cancel: bool = True,
    ) -> list[list[ft.Control]]:
        rows: list[list[ft.Control]] = []
        for item in reservations:
            grand_total = money_value(item.get("grand_total") or item.get("total_price") or 0)
            pay_status = str(item.get("payment_status", "unpaid")).replace("_", " ").title()
            rows.append([
                self._text(item.get("reference", "—"), bold=True, color=self.c["primary"]),
                self._customer_cell(item),
                self._text(self._car_name(item)),
                self._text(self._period(item), muted=True),
                ft.Column(spacing=1, controls=[
                    self._text(self._money(grand_total), bold=True),
                    self._text(pay_status, size=8.5, muted=True),
                ]),
                self._status_pill(str(item.get("status", ""))),
                self._action_buttons(item, allow_cancel=allow_cancel),
            ])
        return rows

    def _reservations_table(
        self,
        reservations: list[dict[str, Any]],
        empty_text: str = "No reservations match this view.",
        allow_cancel: bool = True,
    ) -> ft.Column:
        return self._table(
            self.RESERVATION_HEADERS,
            self._reservation_rows(self._search_reservations(reservations), allow_cancel=allow_cancel),
            self.RESERVATION_FLEX,
            empty_text=empty_text,
        )

    def _change_status(self, reservation: dict[str, Any], status: str) -> None:
        try:
            self.api.update_reservation(int(reservation["id"]), {"status": status})
        except ApiError as exc:
            self.show_message(str(exc))
            return
        self.load_reservations(force=True)
        label = {"on_rent": "on rent", "completed": "completed", "cancelled": "cancelled"}.get(status, status)
        self.show_message(f"{reservation.get('reference', 'Reservation')} is now {label}.")
        self.refresh()

    def _confirm_status(self, reservation: dict[str, Any], status: str) -> None:
        c = self.c
        self.page.show_dialog(ft.AlertDialog(
            modal=True,
            bgcolor=c["card"],
            title=ft.Text("Cancel this reservation?", color=c["text"]),
            content=ft.Text(
                f"{reservation.get('reference', 'Reservation')} for {self._customer_name(reservation)} "
                "will be marked as cancelled and kept in the rental history.",
                size=11,
                color=c["muted"],
            ),
            actions=[
                ft.TextButton("Keep reservation", on_click=lambda _e: self.page.pop_dialog()),
                ft.FilledButton(
                    "Cancel reservation",
                    on_click=lambda _e: self._cancel_after_confirm(reservation, status),
                    style=ft.ButtonStyle(bgcolor=c["danger_text"], color="#FFFFFF"),
                ),
            ],
        ))

    def _cancel_after_confirm(self, reservation: dict[str, Any], status: str) -> None:
        self.page.pop_dialog()
        self._change_status(reservation, status)

    def _checkout_dialog(self, reservation: dict[str, Any]) -> None:
        from utils.models import FUEL_LEVELS, PAYMENT_METHODS

        c = self.c
        grand_total = money_value(reservation.get("grand_total") or reservation.get("total_price") or 0)
        already_paid = money_value(reservation.get("amount_paid") or 0)
        remaining = max(0, grand_total - already_paid)

        license_field = self._field("Driver's license no. (LTO)", str(reservation.get("driver_license_no") or ""))
        odo_field = self._field("Odometer out (km)", "0")
        fuel_drop = ft.Dropdown(
            label="Fuel level out",
            value="Full",
            options=[ft.dropdown.Option(level) for level in FUEL_LEVELS],
            text_size=12, height=52, border=ft.InputBorder.NONE, border_radius=8, filled=True, fill_color=c["soft"],
        )
        deposit_field = self._field("Security deposit (PHP)", "5000.00")
        deposit_method = ft.Dropdown(
            label="Deposit method",
            value="cash",
            options=[ft.dropdown.Option(k, lbl) for k, lbl in PAYMENT_METHODS],
            text_size=12, height=52, border=ft.InputBorder.NONE, border_radius=8, filled=True, fill_color=c["soft"],
        )
        pay_field = self._field("Collect rental payment (PHP)", str(remaining) if remaining > 0 else "0")
        pay_method = ft.Dropdown(
            label="Payment method",
            value="gcash",
            options=[ft.dropdown.Option(k, lbl) for k, lbl in PAYMENT_METHODS],
            text_size=12, height=52, border=ft.InputBorder.NONE, border_radius=8, filled=True, fill_color=c["soft"],
        )
        note_field = self._field("Handover notes (optional)", str(reservation.get("internal_note") or ""))

        def submit(_e: ft.ControlEvent) -> None:
            lic = (license_field.value or "").strip()
            if len(lic) < 4:
                self.show_message("Enter the driver's LTO license number (min 4 characters).")
                return
            try:
                odo_out = int(odo_field.value or 0)
                dep_amt = parse_money_input(deposit_field.value)
                pay_amt = parse_money_input(pay_field.value)
                if dep_amt is None or pay_amt is None:
                    raise ValueError
            except ValueError:
                self.show_message("Odometer, deposit, and payment must be numbers.")
                return
            try:
                self.api.checkout_reservation(
                    int(reservation["id"]),
                    {
                        "driver_license_no": lic,
                        "odometer_out": odo_out,
                        "fuel_out": fuel_drop.value or "Full",
                        "deposit_amount": dep_amt,
                        "deposit_method": deposit_method.value or "cash",
                        "initial_payment_amount": pay_amt,
                        "initial_payment_method": pay_method.value or "cash",
                        "internal_note": (note_field.value or "").strip() or None,
                    },
                )
            except ApiError as exc:
                self.show_message(str(exc))
                return
            self.page.pop_dialog()
            self.load_reservations(force=True)
            self.load_cars(force=True)
            self.show_message(f"{reservation.get('reference', 'Reservation')} checked out. Vehicle handed over.")
            self.refresh()

        self.page.show_dialog(ft.AlertDialog(
            modal=True,
            bgcolor=c["card"],
            title=ft.Text(f"Vehicle handover · {reservation.get('reference', '')}", color=c["text"]),
            content=ft.Container(
                width=520,
                content=ft.Column(tight=True, spacing=10, controls=[
                    ft.Text(f"{self._customer_name(reservation)} · {self._car_name(reservation)}", size=11, weight=ft.FontWeight.W_600, color=c["primary"]),
                    ft.Text(f"Balance due: {self._money(remaining)}", size=10, color=c["muted"]),
                    ft.ResponsiveRow(spacing=10, controls=[
                        ft.Container(col={"xs": 12, "sm": 6}, content=license_field),
                        ft.Container(col={"xs": 12, "sm": 3}, content=odo_field),
                        ft.Container(col={"xs": 12, "sm": 3}, content=fuel_drop),
                        ft.Container(col={"xs": 12, "sm": 6}, content=deposit_field),
                        ft.Container(col={"xs": 12, "sm": 6}, content=deposit_method),
                        ft.Container(col={"xs": 12, "sm": 6}, content=pay_field),
                        ft.Container(col={"xs": 12, "sm": 6}, content=pay_method),
                        ft.Container(col={"xs": 12}, content=note_field),
                    ]),
                ]),
            ),
            actions=[
                ft.TextButton("Cancel", on_click=lambda _e: self.page.pop_dialog()),
                ft.FilledButton("Confirm handover", on_click=submit, style=ft.ButtonStyle(bgcolor=c["accent"], color=c["on_accent"])),
            ],
        ))

    def _return_dialog(self, reservation: dict[str, Any]) -> None:
        from utils.models import FUEL_LEVELS, PAYMENT_METHODS

        c = self.c
        today_iso = datetime.date.today().isoformat()
        car = reservation.get("car") or {}
        daily_rate = money_value(car.get("price_per_day") or 0)
        end_str = str(reservation.get("end_date") or today_iso)[:10]
        try:
            overdue_days = max(0, (datetime.date.today() - datetime.date.fromisoformat(end_str)).days)
        except ValueError:
            overdue_days = 0
        est_late = overdue_days * daily_rate
        grand_total = money_value(reservation.get("grand_total") or reservation.get("total_price") or 0) + est_late
        paid = money_value(reservation.get("amount_paid") or 0)
        est_balance = max(0, grand_total - paid)

        odo_out = int(reservation.get("odometer_out") or 0)
        date_field = self._field("Actual return date (YYYY-MM-DD)", today_iso)
        odo_field = self._field(f"Odometer in (out: {odo_out} km)", str(odo_out))
        fuel_drop = ft.Dropdown(
            label="Fuel level in",
            value=str(reservation.get("fuel_out") or "Full"),
            options=[ft.dropdown.Option(level) for level in FUEL_LEVELS],
            text_size=12, height=52, border=ft.InputBorder.NONE, border_radius=8, filled=True, fill_color=c["soft"],
        )
        damage_field = self._field("Damage fee (PHP)", "0.00")
        fuel_fee_field = self._field("Fuel surcharge (PHP)", "0.00")
        settle_field = self._field("Collect settlement (PHP)", str(est_balance))
        settle_method = ft.Dropdown(
            label="Settlement method",
            value="cash",
            options=[ft.dropdown.Option(k, lbl) for k, lbl in PAYMENT_METHODS],
            text_size=12, height=52, border=ft.InputBorder.NONE, border_radius=8, filled=True, fill_color=c["soft"],
        )
        refund_dep = ft.Checkbox(label="Refund held security deposit upon return", value=True)
        note_field = self._field("Return inspection notes", "")

        def submit(_e: ft.ControlEvent) -> None:
            try:
                odo_in = int(odo_field.value or 0)
                dmg = parse_money_input(damage_field.value)
                fuel_fee = parse_money_input(fuel_fee_field.value)
                settle = parse_money_input(settle_field.value)
                if dmg is None or fuel_fee is None or settle is None:
                    raise ValueError
            except ValueError:
                self.show_message("Odometer and fee/payment fields must be valid numbers.")
                return
            try:
                self.api.return_reservation(
                    int(reservation["id"]),
                    {
                        "actual_return_date": (date_field.value or "").strip() or today_iso,
                        "odometer_in": odo_in,
                        "fuel_in": fuel_drop.value or "Full",
                        "damage_fee": dmg,
                        "fuel_fee": fuel_fee,
                        "settlement_amount": settle,
                        "settlement_method": settle_method.value or "cash",
                        "refund_deposit": bool(refund_dep.value),
                        "internal_note": (note_field.value or "").strip() or None,
                    },
                )
            except ApiError as exc:
                self.show_message(str(exc))
                return
            self.page.pop_dialog()
            self.load_reservations(force=True)
            self.load_cars(force=True)
            self.show_message(f"{reservation.get('reference', 'Reservation')} returned and settled.")
            self.refresh()

        self.page.show_dialog(ft.AlertDialog(
            modal=True,
            bgcolor=c["card"],
            title=ft.Text(f"Return & settlement · {reservation.get('reference', '')}", color=c["text"]),
            content=ft.Container(
                width=540,
                content=ft.Column(tight=True, spacing=10, controls=[
                    ft.Text(
                        f"Overdue days: {overdue_days} (est. late fee: {self._money(est_late)}) · Est. balance due: {self._money(est_balance)}",
                        size=10.5,
                        weight=ft.FontWeight.W_600,
                        color=c["warning_text"] if overdue_days else c["primary"],
                    ),
                    ft.ResponsiveRow(spacing=10, controls=[
                        ft.Container(col={"xs": 12, "sm": 4}, content=date_field),
                        ft.Container(col={"xs": 12, "sm": 4}, content=odo_field),
                        ft.Container(col={"xs": 12, "sm": 4}, content=fuel_drop),
                        ft.Container(col={"xs": 12, "sm": 6}, content=damage_field),
                        ft.Container(col={"xs": 12, "sm": 6}, content=fuel_fee_field),
                        ft.Container(col={"xs": 12, "sm": 6}, content=settle_field),
                        ft.Container(col={"xs": 12, "sm": 6}, content=settle_method),
                        ft.Container(col={"xs": 12}, content=refund_dep),
                        ft.Container(col={"xs": 12}, content=note_field),
                    ]),
                ]),
            ),
            actions=[
                ft.TextButton("Cancel", on_click=lambda _e: self.page.pop_dialog()),
                ft.FilledButton("Complete return", on_click=submit, style=ft.ButtonStyle(bgcolor=c["accent"], color=c["on_accent"])),
            ],
        ))

    def _toggle_car(self, car: dict[str, Any], event: ft.ControlEvent) -> None:
        """Switch a vehicle between available and unavailable."""
        available = bool(getattr(event, "data", False) in (True, "true", "True"))
        try:
            self.api.update_car(int(car["id"]), {"is_available": available})
        except ApiError as exc:
            self.show_message(str(exc))
            self.refresh()
            return
        car["is_available"] = available
        name = f"{car.get('brand', '')} {car.get('model', '')}".strip()
        self.refresh()
        self.show_message(f"{name} is now {'available' if available else 'unavailable'}.")

    # ---------- messages ----------

    def show_message(self, message: str) -> None:
        self.page.snack_bar = ft.SnackBar(ft.Text(message))
        self.page.snack_bar.open = True
        self.page.update()

    def _logout(self, _event: ft.ControlEvent | None = None) -> None:
        if self.on_logout is not None:
            self.on_logout()
        else:
            self.api.logout()

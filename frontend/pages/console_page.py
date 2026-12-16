"""Shared operations console behind the admin and staff dashboards.

The shell owns the sidebar, the top bar, the data from the backend API and the
building blocks that every operations screen uses. ``AdminDashboard`` and
``StaffDashboard`` only add their own navigation and screens.
"""

from __future__ import annotations

import csv
import datetime
import math
from pathlib import Path
from typing import Any, Callable

import flet as ft

from assets.styles import AppTheme
from components.browser import CarBrowser
from components.datetime_fields import DateField, TimeField, parse_date
from components.inputs import StyledTextField
from components.reservation_form import (
    ERROR_COLOR,
    PHONE_PREFIX,
    format_license,
    license_error,
    phone_error,
)
from components.state import BrowseFilters
from components.widgets import status_badge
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
        self.browse_state = BrowseFilters()
        self.car_image_picker = ft.FilePicker()
        self.page.services.append(self.car_image_picker)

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
        self._sync_dialog_size()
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
                        padding=ft.Padding.only(top=12),
                        border=ft.Border.only(top=ft.BorderSide(1, p.sidebar_border)),
                        content=ft.Row(
                            spacing=8,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            controls=[
                                ft.CircleAvatar(
                                    radius=14,
                                    bgcolor=p.sidebar_selected,
                                    color=p.sidebar_text,
                                    foreground_image_src=self.api.resolve_image_url(
                                        self.current_user.get("profile_picture_url")
                                    ),
                                    content=ft.Text(
                                        self._initials(), size=9, weight=ft.FontWeight.BOLD
                                    ),
                                ),
                                ft.Container(
                                    expand=True,
                                    on_click=lambda _e: self.navigate("settings"),
                                    content=ft.Column(
                                        spacing=1,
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
                                ),
                                ft.IconButton(
                                    icon=ft.Icons.LOGOUT,
                                    icon_size=14,
                                    icon_color=p.sidebar_muted,
                                    tooltip="Log out",
                                    on_click=self._logout,
                                ),
                                ft.IconButton(
                                    icon=ft.Icons.DARK_MODE_OUTLINED if not self.is_dark else ft.Icons.LIGHT_MODE_OUTLINED,
                                    icon_size=15,
                                    icon_color=p.sidebar_muted,
                                    tooltip="Toggle theme",
                                    on_click=self.toggle_theme,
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
                            border_radius=20,
                            content=ft.Row(
                                tight=True,
                                spacing=6,
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                controls=[
                                    self._profile_avatar(11),
                                    *(
                                        [ft.Text(
                                            str(self.current_user.get("full_name", "DriveEase member")),
                                            size=10,
                                            weight=ft.FontWeight.W_600,
                                            color=c["text"],
                                        )]
                                        if not self.compact
                                        else []
                                    ),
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
            "maintenance": (c["blue_soft"], c["blue_text"], "Maintenance"),
            "unavailable": (c["soft"], c["muted"], "Unavailable"),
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

    def _car_status(self, car: dict[str, Any]) -> str:
        """Return available, rented, maintenance or unavailable for a car."""
        status = str(car.get("status") or "").strip().lower()
        available = bool(car.get("is_available", True))
        if status in {"rented", "maintenance", "unavailable"}:
            return status
        if status == "available" and available:
            return "available"
        if available:
            return "available"
        car_id = car.get("id")
        if any(
            int(record.get("car_id") or 0) == int(car_id or 0)
            and str(record.get("status", "")) != "completed"
            for record in self.maintenance_records
        ):
            return "maintenance"
        if any(
            int((item.get("car_id") or 0)) == int(car_id or 0)
            and item.get("status") == "on_rent"
            for item in self.reservations
        ):
            return "rented"
        return "unavailable"

    # ---------- dialog helpers ----------

    def _dialog_title(self, icon: str, title: str, subtitle: str = "") -> ft.Row:
        c = self.c
        parts: list[ft.Control] = []
        if icon:
            parts.append(ft.Container(
                width=38, height=38, border_radius=10, bgcolor=c["soft"],
                alignment=ft.Alignment(0, 0),
                content=ft.Icon(icon, size=19, color=c["primary"]),
            ))
        texts = [ft.Text(title, size=15.5, weight=ft.FontWeight.BOLD, color=c["text"])]
        if subtitle:
            texts.append(ft.Text(subtitle, size=10, color=c["muted"], no_wrap=False))
        parts.append(ft.Column(spacing=1, tight=True, expand=True, controls=texts))
        return ft.Row(
            spacing=11,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=parts,
        )

    def _form_section(
        self,
        title: str,
        controls: list[ft.Control],
        icon: str | None = None,
    ) -> ft.Column:
        c = self.c
        header: list[ft.Control] = []
        if icon:
            header.append(ft.Icon(icon, size=13, color=c["muted"]))
        header.append(ft.Text(title.upper(), size=8.5, weight=ft.FontWeight.W_600, color=c["muted"]))
        return ft.Column(spacing=8, controls=[
            ft.Row(spacing=5, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=header),
            *controls,
        ])

    def _form_row(self, *controls: ft.Control) -> ft.ResponsiveRow:
        return ft.ResponsiveRow(spacing=10, run_spacing=10, controls=[
            ft.Container(col={"xs": 12, "sm": 6}, content=control) for control in controls
        ])

    def _form_dialog(
        self,
        icon: str,
        title: str,
        subtitle: str,
        sections: list[ft.Control],
        submit_label: str,
        submit: Callable,
        width: int = 420,
    ) -> None:
        c = self.c
        dialog = ft.AlertDialog(
            modal=True,
            scrollable=True,
            bgcolor=c["card"],
            shape=ft.RoundedRectangleBorder(radius=16),
            title=self._dialog_title(icon, title, subtitle),
            content=ft.Container(
                width=self._dialog_width(width),
                content=ft.Column(tight=True, spacing=16, controls=sections),
            ),
            actions=[
                ft.TextButton("Cancel", on_click=lambda _e: self.page.pop_dialog()),
                ft.FilledButton(
                    submit_label,
                    on_click=submit,
                    style=ft.ButtonStyle(
                        bgcolor=c["accent"],
                        color=c["on_accent"],
                        shape=ft.RoundedRectangleBorder(radius=8),
                        padding=ft.Padding.symmetric(horizontal=16, vertical=10),
                    ),
                ),
            ],
        )
        self._dialog_widths[id(dialog)] = width
        self.page.show_dialog(dialog)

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
        grand_total = money_value(reservation.get("grand_total") or reservation.get("total_price") or 0)
        paid = money_value(reservation.get("amount_paid") or 0)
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
        if status in {"confirmed", "on_rent"}:
            buttons.insert(0, ft.TextButton(
                "Edit",
                height=24,
                tooltip="Edit reservation details",
                on_click=lambda _e, item=reservation: self._edit_reservation_dialog(item),
                style=ft.ButtonStyle(color=c["warning_text"], padding=ft.Padding.symmetric(horizontal=4)),
            ))
        if status != "cancelled" and grand_total - paid > 0:
            buttons.append(ft.TextButton(
                "Pay",
                height=24,
                tooltip="Collect payment online (GCash or card)",
                on_click=lambda _e, item=reservation: self._pay_online_dialog(item),
                style=ft.ButtonStyle(color=c["primary"], padding=ft.Padding.symmetric(horizontal=4)),
            ))
        buttons.append(ft.TextButton(
            "Receipt",
            height=24,
            tooltip="View itemized receipt",
            on_click=lambda _e, item=reservation: self._receipt_dialog(item),
            style=ft.ButtonStyle(color=c["primary"], padding=ft.Padding.symmetric(horizontal=4)),
        ))
        if not buttons:
            buttons.append(ft.Text("—", size=9, color=c["muted"]))
        return ft.Row(spacing=2, wrap=True, run_spacing=0, controls=buttons)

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
            scrollable=True,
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
        pickup_time = TimeField(c, "Pick-up time", str(reservation.get("pickup_time") or ""), plain=True)
        dropoff_time = TimeField(c, "Return time", str(reservation.get("dropoff_time") or ""), plain=True)
        note_field = self._field("Internal note (optional)", str(reservation.get("internal_note") or ""))

        def submit(_e: ft.ControlEvent) -> None:
            payload: dict[str, Any] = {}
            start = (start_field.value or "").strip()
            end = (end_field.value or "").strip()
            if not start or not end:
                self.show_message("Enter the pick-up and return dates.")
                return
            if start != str(reservation.get("start_date", "")):
                payload["start_date"] = start
            if end != str(reservation.get("end_date", "")):
                payload["end_date"] = end
            ptime = (pickup_time.value or "").strip() or None
            if ptime != (reservation.get("pickup_time") or None):
                payload["pickup_time"] = ptime
            dtime = (dropoff_time.value or "").strip() or None
            if dtime != (reservation.get("dropoff_time") or None):
                payload["dropoff_time"] = dtime
            note = (note_field.value or "").strip() or None
            if note != (reservation.get("internal_note") or None):
                payload["internal_note"] = note
            if not payload:
                self.show_message("No changes to save.")
                return
            try:
                self.api.update_reservation(int(reservation["id"]), payload)
            except ApiError as exc:
                self.show_message(str(exc))
                return
            self.page.pop_dialog()
            self.load_reservations(force=True)
            self.show_message(f"{reservation.get('reference', 'Reservation')} updated.")
            self.refresh()

        self._form_dialog(
            icon=ft.Icons.EDIT_CALENDAR,
            title=f"Edit reservation · {reservation.get('reference', '')}",
            subtitle=f"{self._customer_name(reservation)} · {self._car_name(reservation)}",
            sections=[
                self._form_section("Rental dates", [
                    self._form_row(start_field, end_field),
                    self._form_row(pickup_time, dropoff_time),
                ], ft.Icons.CALENDAR_MONTH_OUTLINED),
                self._form_section("Internal note", [note_field], ft.Icons.STICKY_NOTE_2_OUTLINED),
            ],
            submit_label="Save changes",
            submit=submit,
            width=470,
        )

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
            scrollable=True,
            bgcolor=c["card"],
            title=ft.Text(f"Vehicle handover · {reservation.get('reference', '')}", color=c["text"]),
            content=ft.Container(
                width=self._dialog_width(520),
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
        from utils.models import FUEL_CHARGES, FUEL_LEVELS, PAYMENT_METHODS

        c = self.c
        today_iso = datetime.date.today().isoformat()
        end_str = str(reservation.get("end_date") or today_iso)[:10]
        end_time = str(reservation.get("dropoff_time") or "11:59 PM")
        scheduled_end = self._end_datetime(end_str, end_time)
        overdue_hours = self._late_hours(datetime.datetime.now(), scheduled_end)
        late_rate = 200
        base_total = money_value(reservation.get("grand_total") or reservation.get("total_price") or 0)
        paid = money_value(reservation.get("amount_paid") or 0)
        odo_out = int(reservation.get("odometer_out") or 0)

        fuel_drop = ft.Dropdown(
            label="Fuel level in",
            value=str(reservation.get("fuel_out") or "Full"),
            options=[ft.dropdown.Option(level) for level in FUEL_LEVELS],
            text_size=12, height=52, border=ft.InputBorder.NONE, border_radius=8, filled=True, fill_color=c["soft"],
            on_select=lambda _e: recalc(),
        )
        settle_field = self._field("Total settlement (PHP)", "0.00", read_only=True)
        settle_method = ft.Dropdown(
            label="Settlement method",
            value="cash",
            options=[ft.dropdown.Option(k, lbl) for k, lbl in PAYMENT_METHODS],
            text_size=12, height=52, border=ft.InputBorder.NONE, border_radius=8, filled=True, fill_color=c["soft"],
        )
        refund_dep = ft.Checkbox(label="Refund held security deposit upon return", value=True)
        late_check = ft.Checkbox(label="Late return", value=overdue_hours > 0)
        late_rate_field = self._field("Late return fee/s (per hour)", str(late_rate), read_only=True)
        fuel_fee_field = self._field("Fuel surcharge (PHP)", "0.00", read_only=True)
        note_field = self._field("Return inspection notes", "")
        date_field = DateField(
            c, "Actual return date", today_iso,
            date_format="%Y-%m-%d", plain=True,
            on_change=lambda: recalc(),
        )
        summary = ft.Text("", size=10.5, weight=ft.FontWeight.W_600)

        def current_late_hours() -> int:
            try:
                picked = datetime.date.fromisoformat((date_field.value or "").strip() or today_iso)
            except ValueError:
                picked = datetime.date.today()
            now = datetime.datetime.now()
            if picked == now.date():
                actual = now
            else:
                actual = datetime.datetime.combine(picked, datetime.time(23, 59))
            return self._late_hours(actual, scheduled_end)

        def recalc() -> None:
            fuel_fee = FUEL_CHARGES.get(str(fuel_drop.value or "Full"), 0)
            fuel_fee_field.value = f"{fuel_fee:.2f}"
            hours = current_late_hours() if late_check.value else 0
            late_fee = hours * late_rate
            total = max(0, base_total + fuel_fee + late_fee - paid)
            settle_field.value = f"{total:.2f}"
            late_checked = bool(late_check.value)
            late_rate_field.read_only = True
            late_rate_field.opacity = 1.0 if late_checked else 0.5
            late_rate_field.text_style = ft.TextStyle(
                size=12, color=c["text"] if late_checked else c["muted"]
            )
            late_rate_field.label_style = ft.TextStyle(
                size=10, color=c["muted"]
            )
            if late_checked:
                summary.value = (
                    f"Late hours: {hours} (late fee: {self._money(late_fee)}) · "
                    f"Total settlement: {self._money(total)}"
                )
            else:
                summary.value = f"On-time return · Total settlement: {self._money(total)}"
            summary.color = c["warning_text"] if hours else c["primary"]
            try:
                self.page.update()
            except RuntimeError:
                pass

        late_check.on_change = lambda _e: recalc()
        recalc()

        def submit(_e: ft.ControlEvent) -> None:
            fuel_fee = FUEL_CHARGES.get(str(fuel_drop.value or "Full"), 0)
            hours = current_late_hours() if late_check.value else 0
            late_fee = hours * late_rate
            total = max(0, base_total + fuel_fee + late_fee - paid)
            try:
                self.api.return_reservation(
                    int(reservation["id"]),
                    {
                        "actual_return_date": (date_field.value or "").strip() or today_iso,
                        "odometer_in": odo_out,
                        "fuel_in": fuel_drop.value or "Full",
                        "damage_fee": 0,
                        "fuel_fee": fuel_fee,
                        "late_return": bool(late_check.value),
                        "late_hours": hours,
                        "settlement_amount": total,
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
            scrollable=True,
            bgcolor=c["card"],
            title=ft.Text(f"Return & settlement · {reservation.get('reference', '')}", color=c["text"]),
            content=ft.Container(
                width=self._dialog_width(540),
                content=ft.Column(tight=True, spacing=10, controls=[
                    summary,
                    ft.ResponsiveRow(spacing=10, controls=[
                        ft.Container(col={"xs": 12, "sm": 6}, content=date_field),
                        ft.Container(col={"xs": 12, "sm": 6}, content=fuel_drop),
                        ft.Container(col={"xs": 12}, content=late_check),
                        ft.Container(col={"xs": 12, "sm": 6}, content=late_rate_field),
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

    # ---------- receipt ----------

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
                    ft.Text(label, size=11, color=c["muted"], width=126),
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
            for payment in payments:
                method_label = str(payment.get("method", "")).replace("_", " ").upper()
                ref = str(payment.get("transaction_reference") or "—")
                lines.append(row(
                    f"Payment · {method_label}",
                    f"{self._money(payment.get('amount', 0))} · {ref}",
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
            actions=[ft.FilledButton(
                "Close",
                on_click=lambda _e: self.page.pop_dialog(),
                style=ft.ButtonStyle(bgcolor=c["accent"], color=c["on_accent"]),
            )],
        ))

    # ---------- static online payment (GCash or card, no gateway) ----------

    def _pay_online_dialog(self, reservation: dict[str, Any]) -> None:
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
        phone_field.value = ""
        card_number = self._field("Card number", "4242 4242 4242 4242")
        card_number.value = ""
        card_name = self._field("Name on card", "JUAN DELA CRUZ")
        card_name.value = ""
        card_expiry = self._field("Expiry (MM/YY)", "12/28")
        card_expiry.value = ""
        card_cvc = self._field("CVC", "123")
        card_cvc.value = ""
        fields = ft.Column(tight=True, spacing=10, controls=[phone_field])

        def refresh_fields(event: ft.ControlEvent | None = None) -> None:
            selected = getattr(event, "data", None)
            if selected:
                method.value = selected
            if (method.value or "gcash") == "card":
                fields.controls = [
                    card_number,
                    card_name,
                    ft.Row(spacing=10, controls=[
                        ft.Container(expand=True, content=card_expiry),
                        ft.Container(expand=True, content=card_cvc),
                    ]),
                ]
            else:
                fields.controls = [phone_field]
            error_text.value = ""
            try:
                if fields.page is not None:
                    fields.update()
            except RuntimeError:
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
                cvc = "".join(ch for ch in (card_cvc.value or "") if ch.isdigit())
                if len(cvc) not in (3, 4):
                    show_error("Enter the 3-digit CVC.")
                    return
                payload.update({
                    "card_number": number,
                    "card_name": (card_name.value or "").strip(),
                    "card_expiry": expiry,
                    "card_cvv": cvc,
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
            self.load_reservations(force=True)
            self.load_payments(force=True) if hasattr(self, "payments") else None
            self.refresh()
            self.show_message("Payment successful. Receipt is ready.")
            updated = next(
                (item for item in self.reservations if item.get("id") == reservation.get("id")),
                reservation,
            )
            self._receipt_dialog(updated)

        self.page.show_dialog(ft.AlertDialog(
            modal=True,
            scrollable=True,
            bgcolor=c["card"],
            shape=ft.RoundedRectangleBorder(radius=18),
            title=ft.Text(f"Pay {reservation.get('reference', '')}", color=c["text"], weight=ft.FontWeight.BOLD),
            content=ft.Container(
                width=self._dialog_width(430),
                content=ft.Column(tight=True, spacing=10, controls=[
                    ft.Container(
                        padding=10,
                        bgcolor=c["soft"],
                        border_radius=10,
                        content=ft.Text(
                            "Demo payment only. No real payment gateway is used and no money is charged.",
                            size=10,
                            color=c["muted"],
                        ),
                    ),
                    ft.Text(f"Amount due: {self._money(remaining)}", size=12, weight=ft.FontWeight.BOLD, color=c["primary"]),
                    method,
                    fields,
                    error_text,
                ]),
            ),
            actions=[
                ft.TextButton("Cancel", on_click=lambda _e: self.page.pop_dialog()),
                ft.FilledButton(
                    f"Pay {self._money(remaining)}",
                    on_click=submit,
                    style=ft.ButtonStyle(bgcolor=c["accent"], color=c["on_accent"]),
                ),
            ],
        ))

    # ---------- create booking (existing customer or walk-in guest) ----------

    def _outlined(self, label: str, value: str = "", **kwargs: Any) -> StyledTextField:
        """Outlined field with a floating label, like the reservation form."""
        return StyledTextField(self.theme.palette, label=label, value=value, **kwargs)

    @staticmethod
    def _display_license(value: str) -> str:
        """Format a saved license number as Q00-00-000000 when possible."""
        text = (value or "").strip().upper()
        formatted = format_license(text)
        return formatted or text

    def _license_field(self, label: str, value: str = "") -> tuple[ft.TextField, ft.Text]:
        """Return the license field and the red error text under it."""
        field = self._outlined(
            label,
            self._display_license(value),
            hint_text="Q00-00-000000",
            prefix_icon=ft.Icons.BADGE_OUTLINED,
        )
        error = ft.Text("", size=10, color=ERROR_COLOR)

        def handle(_e: ft.ControlEvent | None = None) -> None:
            raw = (field.value or "").strip().upper()
            # Stop at 13 characters (Q00-00-000000) even when the format is wrong.
            masked = format_license(raw) or raw[:13]
            field.value = masked
            error.value = license_error(masked) or ""
            try:
                field.update()
                error.update()
            except RuntimeError:
                pass

        field.on_change = handle
        return field, error

    def _phone_field(self, label: str) -> tuple[ft.TextField, ft.Text]:
        """Return the mobile field (with +639 prefix) and the red error text."""
        field = self._outlined(
            label,
            prefix=ft.Text(PHONE_PREFIX, size=14, color=self.theme.palette.text),
            hint_text="9XXXXXXXX",
            keyboard_type=ft.KeyboardType.PHONE,
        )
        field.value = ""
        error = ft.Text("", size=10, color=ERROR_COLOR)

        def handle(_e: ft.ControlEvent | None = None) -> None:
            raw = field.value or ""
            digits = "".join(ch for ch in raw if ch.isdigit())[:9]
            field.value = digits
            phone = f"{PHONE_PREFIX}{digits}" if digits else ""
            error.value = phone_error(phone) or ""
            try:
                field.update()
                error.update()
            except RuntimeError:
                pass

        field.on_change = handle
        return field, error

    @staticmethod
    def _end_datetime(date_text: str, time_text: str) -> datetime.datetime:
        """Combine a reservation end date and time into one moment."""
        try:
            day = datetime.date.fromisoformat(date_text[:10])
        except ValueError:
            day = datetime.date.today()
        clock: datetime.time | None = None
        for fmt in ("%I:%M %p", "%H:%M", "%I:%M%p"):
            try:
                clock = datetime.datetime.strptime(time_text.strip().upper(), fmt).time()
                break
            except ValueError:
                continue
        return datetime.datetime.combine(day, clock or datetime.time(23, 59))

    @staticmethod
    def _late_hours(actual: datetime.datetime, scheduled_end: datetime.datetime) -> int:
        """Whole hours late, rounded up. Zero when not late."""
        if actual <= scheduled_end:
            return 0
        seconds = (actual - scheduled_end).total_seconds()
        return max(1, math.ceil(seconds / 3600))

    def _vehicle_picker(
        self,
        cars: list[dict[str, Any]],
        selected_id: Any,
        on_pick: Callable[[dict[str, Any]], None] | None = None,
    ) -> tuple[ft.Control, Callable[[], str]]:
        """Reservation-style vehicle selector: summary card plus a choice dialog."""
        p = self.theme.palette
        state = {"id": str(selected_id)}
        button = ft.Container(
            ink=True,
            border_radius=12,
            padding=ft.Padding.symmetric(horizontal=12, vertical=10),
        )
        hint = ft.Text("", size=10, weight=ft.FontWeight.W_600)

        def car_name(car: dict[str, Any]) -> str:
            return f"{car.get('brand', '')} {car.get('model', '')}".strip()

        def car_status(car: dict[str, Any]) -> str:
            status = str(car.get("status") or "").strip().lower()
            if status in {"available", "rented", "maintenance", "unavailable"}:
                return status
            return "available" if car.get("is_available", True) else "unavailable"

        def car_units(car: dict[str, Any]) -> int:
            raw = car.get("available_units")
            if raw is not None:
                try:
                    return max(0, int(raw))
                except (TypeError, ValueError):
                    pass
            quantity = int(car.get("quantity") or 1)
            return quantity if car.get("is_available", True) else 0

        def chosen_car() -> dict[str, Any]:
            return next((c for c in cars if str(c.get("id")) == state["id"]), cars[0])

        def refresh() -> None:
            car = chosen_car()
            status = car_status(car)
            button.border = {
                ft.ControlState.DEFAULT: ft.OutlineInputBorder(
                    border_radius=12, side=ft.BorderSide(color=p.border)
                ),
                ft.ControlState.FOCUSED: ft.OutlineInputBorder(
                    border_radius=12, side=ft.BorderSide(color=p.primary)
                ),
            }
            button.bgcolor = p.card_bg
            button.content = ft.Row(
                spacing=10,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Icon(ft.Icons.DIRECTIONS_CAR_OUTLINED, size=18, color=p.primary),
                    ft.Column(
                        spacing=1,
                        expand=True,
                        controls=[
                            ft.Text("VEHICLE", size=9, color=p.muted, weight=ft.FontWeight.W_600),
                            ft.Text(
                                f"{car_name(car)} ({self._money(car.get('price_per_day'))}/day)",
                                size=12,
                                color=p.text,
                                weight=ft.FontWeight.W_600,
                                max_lines=1,
                                overflow=ft.TextOverflow.ELLIPSIS,
                            ),
                        ],
                    ),
                    status_badge(p, status),
                    ft.Icon(ft.Icons.EXPAND_MORE, size=18, color=p.muted),
                ],
            )
            if status == "available":
                hint.value = (
                    f"✓ Available · {car_units(car)} of {int(car.get('quantity') or 1)} unit(s) left"
                )
                hint.color = p.primary
            else:
                hint.value = f"This car is currently {status.capitalize()}. Choose an available car."
                hint.color = ERROR_COLOR

        def pick(car: dict[str, Any]) -> None:
            state["id"] = str(car.get("id"))
            refresh()
            self.page.pop_dialog()
            if on_pick is not None:
                on_pick(car)
            self.page.update()

        def open_dialog(_event: ft.ControlEvent | None = None) -> None:
            notice = ft.Text("", size=11, color=ERROR_COLOR, weight=ft.FontWeight.W_600)
            dialog = ft.AlertDialog(
                modal=True,
                scrollable=True,
                bgcolor=p.card_bg,
                shape=ft.RoundedRectangleBorder(radius=18),
            )

            def choose(car: dict[str, Any]) -> None:
                status = car_status(car)
                if status != "available" or car_units(car) <= 0:
                    notice.value = (
                        f"{car_name(car)} is currently {status.capitalize()} "
                        "and cannot be booked."
                    )
                    self.page.update()
                    return
                pick(car)

            rows: list[ft.Control] = []
            for car in cars:
                status = car_status(car)
                rows.append(
                    ft.Container(
                        padding=10,
                        bgcolor=p.soft,
                        border=ft.Border.all(1, p.border),
                        border_radius=10,
                        ink=True,
                        on_click=lambda _e, c=car: choose(c),
                        content=ft.Row(
                            spacing=8,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            controls=[
                                ft.Column(
                                    spacing=1,
                                    expand=True,
                                    controls=[
                                        ft.Text(
                                            car_name(car),
                                            size=12,
                                            weight=ft.FontWeight.W_600,
                                            color=p.text,
                                        ),
                                        ft.Text(
                                            f"{self._money(car.get('price_per_day'))}/day · "
                                            f"{car_units(car)}/{int(car.get('quantity') or 1)} "
                                            "unit(s) available",
                                            size=10,
                                            color=p.muted,
                                        ),
                                    ],
                                ),
                                status_badge(p, status),
                            ],
                        ),
                    )
                )
            dialog.title = ft.Text(
                "Choose a vehicle", size=17, weight=ft.FontWeight.BOLD, color=p.text
            )
            dialog.content = ft.Container(
                width=max(196, min(480, int(self.page.width or 1280) - 144)),
                content=ft.Column(
                    tight=True,
                    spacing=8,
                    controls=[
                        ft.Text(
                            "Tap a car to select it. Rented and maintenance cars cannot be booked.",
                            size=10,
                            color=p.muted,
                        ),
                        ft.Column(spacing=6, controls=rows),
                        notice,
                    ],
                ),
            )
            dialog.actions = [ft.TextButton("Close", on_click=lambda _e: self.page.pop_dialog())]
            self.page.show_dialog(dialog)

        button.on_click = open_dialog
        refresh()
        return ft.Column(spacing=4, tight=True, controls=[button, hint]), lambda: state["id"]

    def _booking_dropdown(
        self,
        label: str,
        options: list[tuple[str, str]],
        value: str,
        on_change: Any = None,
    ) -> ft.Dropdown:
        p = self.theme.palette
        return ft.Dropdown(
            label=label,
            value=value,
            options=[ft.dropdown.Option(key, text) for key, text in options],
            text_size=14,
            label_style=ft.TextStyle(color=p.muted, size=13),
            text_style=ft.TextStyle(color=p.text, size=14),
            border={
                ft.ControlState.DEFAULT: ft.OutlineInputBorder(
                    border_radius=12, side=ft.BorderSide(color=p.border)
                ),
                ft.ControlState.FOCUSED: ft.OutlineInputBorder(
                    border_radius=12, side=ft.BorderSide(color=p.primary)
                ),
            },
            bgcolor=p.card_bg,
            color=p.text,
            on_select=on_change,
            menu_height=240,
        )

    def _new_booking_info(self, preselected_car: dict[str, Any] | None = None) -> None:
        from utils.models import ADD_ONS, PICKUP_CITY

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

        first_customer = customers[0] if customers else {}
        existing_license, existing_license_error = self._license_field(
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
            existing_license.value = self._display_license(str(chosen.get("license_number") or ""))
            existing_license_error.value = ""
            self.page.update()

        customer_drop.on_select = sync_customer_license

        guest_name = self._outlined("Full name", "", prefix_icon=ft.Icons.PERSON_OUTLINE)
        guest_phone, guest_phone_error = self._phone_field("Mobile number")
        guest_license, guest_license_error = self._license_field("Driver's license no. (LTO)")
        guest_license.value = ""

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
            ft.Column(spacing=3, controls=[existing_license, existing_license_error]),
            ft.Text(
                "A valid driver's license is required at vehicle handover.",
                size=10,
                color=self.c["muted"],
            ),
        ])
        guest_block = ft.Column(spacing=10, visible=default_mode == "walkin", controls=[
            self._form_row(
                guest_name,
                ft.Column(spacing=3, controls=[guest_phone, guest_phone_error]),
            ),
            ft.Column(spacing=3, controls=[guest_license, guest_license_error]),
            ft.Text(
                "A valid driver's license is required at vehicle handover.",
                size=10,
                color=self.c["muted"],
            ),
            ft.Container(
                padding=10,
                bgcolor=self.c["soft"],
                border_radius=8,
                content=ft.Text(
                    "No account needed now. DriveEase creates a guest customer record "
                    "for this booking automatically. A receipt is generated after saving.",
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

        qty_drop = self._booking_dropdown("Quantity", [], "1")

        def sync_qty(car: dict[str, Any] | None = None) -> None:
            chosen_car = car or next(
                (c for c in self.cars if str(c.get("id")) == str(vehicle_id())),
                available_cars[0],
            )
            top = max(1, int(chosen_car.get("available_units") or chosen_car.get("quantity") or 1))
            qty_drop.options = [ft.dropdown.Option(str(n)) for n in range(1, top + 1)]
            qty_drop.value = "1"

        vehicle_box, vehicle_id = self._vehicle_picker(self.cars, default_car_id, sync_qty)
        sync_qty()
        today = datetime.date.today()
        start_field = DateField(
            self.c, "Pick-up date", today.isoformat(),
            date_format="%b %d, %Y", min_date=today,
        )
        end_field = DateField(
            self.c, "Return date", (today + datetime.timedelta(days=2)).isoformat(),
            date_format="%b %d, %Y", min_date=today,
        )
        start_time = TimeField(self.c, "Pick-up time", "09:00 AM")
        end_time = TimeField(self.c, "Return time", "09:00 AM")
        addon_checks = {
            addon.key: ft.Checkbox(
                label=f"{addon.label} (+{self._money(addon.daily_price)}/day)", value=False
            )
            for addon in ADD_ONS
        }
        note_field = self._outlined("Desk note / special request (optional)", "")

        def submit(_e: ft.ControlEvent) -> None:
            mode = "existing" if (customers and mode_group.value != "walkin") else "walkin"
            start_date = parse_date(start_field.value)
            end_date = parse_date(end_field.value)
            if start_date is None or end_date is None:
                self.show_message("Enter the pick-up and return dates.")
                return
            start = start_date.isoformat()
            end = end_date.isoformat()
            try:
                chosen_quantity = max(1, int(qty_drop.value or 1))
            except (TypeError, ValueError):
                chosen_quantity = 1
            payload: dict[str, Any] = {
                "car_id": int(vehicle_id() or available_cars[0]["id"]),
                "quantity": chosen_quantity,
                "start_date": start,
                "end_date": end,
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
                lic_err = license_error(license_no)
                existing_license_error.value = lic_err or ""
                if lic_err:
                    self.page.update()
                    return
                payload.update(
                    customer_id=int(chosen["id"]),
                    driver_name=str(chosen.get("full_name") or ""),
                    driver_phone=str(chosen.get("phone") or ""),
                    driver_license_no=license_no,
                )
            else:
                name = (guest_name.value or "").strip()
                digits = "".join(ch for ch in (guest_phone.value or "") if ch.isdigit())[:9]
                phone = f"{PHONE_PREFIX}{digits}" if digits else ""
                license_no = (guest_license.value or "").strip().upper()
                phone_err = phone_error(phone)
                lic_err = license_error(license_no)
                guest_phone_error.value = phone_err or ""
                guest_license_error.value = lic_err or ""
                if len(name) < 2:
                    self.show_message("Enter the walk-in customer's full name.")
                    self.page.update()
                    return
                if phone_err or lic_err:
                    self.page.update()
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
            self.refresh()
            label = "Walk-in booking" if mode == "walkin" else "Booking"
            self.show_message(f"{label} {res.get('reference', '')} created.")
            self._receipt_dialog(res)

        self._form_dialog(
            icon=ft.Icons.ADD_ROAD,
            title="Create booking",
            subtitle="Counter booking for an existing customer or a walk-in guest.",
            sections=[
                self._form_section("Customer", [mode_group, existing_block, guest_block], ft.Icons.PERSON_OUTLINE),
                self._form_section("Vehicle & schedule", [
                    ft.Container(
                        padding=ft.Padding.symmetric(horizontal=12, vertical=9),
                        bgcolor=self.c["soft"],
                        border_radius=8,
                        content=ft.Row(spacing=8, controls=[
                            ft.Icon(ft.Icons.LOCATION_ON_OUTLINED, size=16, color=self.c["primary"]),
                            ft.Text(
                                f"Pick-up & return point: {PICKUP_CITY}",
                                size=11,
                                color=self.c["text"],
                                expand=True,
                            ),
                        ]),
                    ),
                    vehicle_box,
                    qty_drop,
                    self._form_row(start_field, end_field),
                    self._form_row(start_time, end_time),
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

    # ---------- browse cars ----------

    def browse_screen(self) -> None:
        self.load_cars(force=True)
        self._render_browse()

    def _render_browse(self) -> None:
        p = self.theme.palette
        is_admin = str(self.current_user.get("role", "")).lower() == "admin"
        self._mount(self._screen("Browse cars", [
            self._heading(
                "Browse cars",
                "Inspect the live fleet as customers see it.",
                "＋ Add vehicle" if is_admin else "",
                (lambda _e: self._car_dialog()) if is_admin else None,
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
                "Payment ledger across Cash, GCash, Maya, Bank Transfer, and Card.",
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

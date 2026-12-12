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
from services.api_client import ApiClient, ApiError
from utils.models import LOCATIONS


class ConsoleShell:
    """Sidebar, top bar and shared pieces of an operations workspace."""

    TITLE = "DriveEase | Workspace"
    NAV: tuple[tuple[str, str, str], ...] = ()
    SETTINGS_TABS = (
        ("profile", "My profile"),
        ("workspace", "Workspace"),
        ("notifications", "Notifications"),
        ("security", "Security"),
        ("billing", "Billing & plan"),
    )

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
        self.compact = (self.page.width or 1200) < 920

        self.reservations: list[dict[str, Any]] = []
        self.cars: list[dict[str, Any]] = []
        self.users: list[dict[str, Any]] = []

        self.settings_tab = "profile"
        self.settings_values: dict[str, str] | None = None
        self.profile_fields: dict[str, ft.TextField] = {}
        self.notification_prefs = {
            "Reservation updates": True,
            "Payment alerts": True,
            "Daily activity digest": False,
            "Product news": False,
        }
        self.home_branch = LOCATIONS[0]

        self.reservation_filter = "all"
        self.history_filter = "all"
        self.transaction_filter = "all"
        self.search_text = ""

        self.compact = (self.page.width or 1200) < 920
        self.content_area = ft.Container(
            width=self._content_width(),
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
        compact = (self.page.width or 1200) < 920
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

    def _content_width(self) -> int:
        """Width of the workspace beside the fixed 220 px sidebar."""
        return max(320, int((self.page.width or 1200) - 220))

    def _mount(self, content: ft.Control) -> None:
        self.content_area = ft.Container(
            width=self._content_width(),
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
                            ft.Text("drive ease", size=22, weight=ft.FontWeight.BOLD, color=p.sidebar_text),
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
                                ft.Container(
                                    width=28,
                                    height=28,
                                    alignment=ft.Alignment(0, 0),
                                    bgcolor=p.sidebar_selected,
                                    border_radius=14,
                                    content=ft.Text(self._initials(), size=9, weight=ft.FontWeight.BOLD, color=p.sidebar_text),
                                ),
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
                    ft.Container(
                        padding=ft.Padding.symmetric(horizontal=8, vertical=4),
                        bgcolor=c["soft"],
                        border_radius=6,
                        content=ft.Row(
                            tight=True,
                            spacing=4,
                            controls=[
                                ft.Text("HQ", size=9, weight=ft.FontWeight.W_600, color=c["text"]),
                                ft.Icon(ft.Icons.ARROW_DROP_DOWN, size=13, color=c["muted"]),
                            ],
                        ),
                    ),
                    ft.Container(
                        width=28,
                        height=28,
                        alignment=ft.Alignment(0, 0),
                        bgcolor=c["soft"],
                        border_radius=14,
                        content=ft.Text(self._initials(), size=9, weight=ft.FontWeight.BOLD, color=c["primary"]),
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
                    content=ft.Column(
                        expand=True,
                        scroll=ft.ScrollMode.AUTO,
                        spacing=14,
                        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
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
            return ft.Column(spacing=10, controls=controls)
        return ft.Row(spacing=10, controls=controls)

    def _columns(
        self,
        left: ft.Control,
        right: ft.Control,
        left_flex: int = 7,
        right_flex: int = 5,
    ) -> ft.Control:
        """Two side-by-side cards that stack on a narrow window."""
        if self.compact:
            return ft.Column(spacing=12, controls=[left, right])
        return ft.Row(
            spacing=12,
            vertical_alignment=ft.CrossAxisAlignment.START,
            controls=[
                ft.Container(expand=left_flex, content=left),
                ft.Container(expand=right_flex, content=right),
            ],
        )

    def _surface(self, content: ft.Control, padding: int = 16) -> ft.Container:
        return ft.Container(
            padding=padding,
            bgcolor=self.c["card"],
            border=ft.Border.all(1, self.c["border"]),
            border_radius=10,
            content=content,
        )

    def _card_title(self, title: str, action: ft.Control | None = None, subtitle: str = "") -> ft.Row:
        c = self.c
        controls: list[ft.Control] = [
            ft.Column(
                spacing=2,
                expand=True,
                controls=[
                    ft.Text(title, size=13, weight=ft.FontWeight.BOLD, color=c["text"]),
                    *([ft.Text(subtitle, size=9, color=c["muted"])] if subtitle else []),
                ],
            )
        ]
        if action is not None:
            controls.append(action)
        return ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=controls)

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

    def _tabs(
        self,
        options: tuple[tuple[str, str], ...],
        selected: str,
        on_select: Callable[[str], None],
    ) -> ft.Container:
        c = self.c
        items = []
        for key, label in options:
            active = key == selected
            items.append(ft.Container(
                padding=ft.Padding.only(top=4, bottom=6),
                border=ft.Border.only(bottom=ft.BorderSide(2, c["primary"] if active else ft.Colors.TRANSPARENT)),
                on_click=lambda _e, item=key: on_select(item),
                content=ft.Text(
                    label,
                    size=10,
                    weight=ft.FontWeight.W_600 if active else ft.FontWeight.NORMAL,
                    color=c["text"] if active else c["muted"],
                ),
            ))
        return ft.Container(
            border=ft.Border.only(bottom=ft.BorderSide(1, c["border"])),
            content=ft.Row(spacing=20, controls=items),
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
            "pending": (c["warning"], c["warning_text"], "Pending"),
            "refunded": (c["danger_soft"], c["danger_text"], "Refunded"),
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

    # ---------- formatting ----------

    @staticmethod
    def _money(value: Any) -> str:
        try:
            return f"${float(value):,.2f}"
        except (TypeError, ValueError):
            return "$0.00"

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
                "Start rental",
                height=24,
                on_click=lambda _e, item=reservation: self._change_status(item, "on_rent"),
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
                "Mark returned",
                height=24,
                on_click=lambda _e, item=reservation: self._change_status(item, "completed"),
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
        return [
            [
                self._text(item.get("reference", "—"), bold=True, color=self.c["primary"]),
                self._customer_cell(item),
                self._text(self._car_name(item)),
                self._text(self._period(item), muted=True),
                self._text(self._money(item.get("total_price")), bold=True),
                self._status_pill(str(item.get("status", ""))),
                self._action_buttons(item, allow_cancel=allow_cancel),
            ]
            for item in reservations
        ]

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

    # ---------- settings ----------

    def _field(self, label: str, value: str, read_only: bool = False, **kwargs) -> ft.TextField:
        c = self.c
        return ft.TextField(
            label=label,
            value=value,
            read_only=read_only,
            height=52,
            text_size=12,
            content_padding=ft.Padding.symmetric(horizontal=12, vertical=10),
            label_style=ft.TextStyle(size=10, color=c["muted"]),
            text_style=ft.TextStyle(size=12, color=c["text"]),
            border=ft.InputBorder.NONE,
            border_radius=8,
            filled=True,
            fill_color=c["soft"],
            **kwargs,
        )

    def _settings_field(self, key: str, label: str, value: str, read_only: bool = False) -> ft.TextField:
        field = self._field(label, value, read_only=read_only)
        self.profile_fields[key] = field
        return field

    def _read_profile_fields(self) -> dict[str, str]:
        return {
            key: (field.value or "").strip()
            for key, field in self.profile_fields.items()
        }

    def _settings_tab_click(self, key: str) -> None:
        if self.profile_fields:
            self.settings_values = self._read_profile_fields()
        self.settings_tab = key
        self.refresh()

    def _settings_header(self) -> ft.Row:
        c = self.c
        return ft.Row(
            spacing=12,
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Column(spacing=3, expand=True, controls=[
                    ft.Text("Settings", size=24, weight=ft.FontWeight.BOLD, color=c["text"]),
                    ft.Text("Make DriveEase work the way you do.", size=10, color=c["muted"]),
                ]),
                ft.FilledButton(
                    "Save changes",
                    on_click=self._save_settings,
                    height=33,
                    style=ft.ButtonStyle(
                        bgcolor=c["accent"],
                        color=c["on_accent"],
                        shape=ft.RoundedRectangleBorder(radius=7),
                        padding=ft.Padding.symmetric(horizontal=14),
                    ),
                ),
            ],
        )

    def settings(self) -> None:
        user = self.current_user
        values = self.settings_values or {
            "first": (user.get("full_name", "").split(" ") or [""])[0],
            "last": " ".join(user.get("full_name", "").split(" ")[1:]),
            "email": user.get("email", ""),
            "phone": user.get("phone") or "",
        }
        self.profile_fields = {}
        role = self._role_label()

        first_last = ft.ResponsiveRow(spacing=12, controls=[
            ft.Container(col={"xs": 12, "sm": 6}, content=self._settings_field("first", "First name", values["first"])),
            ft.Container(col={"xs": 12, "sm": 6}, content=self._settings_field("last", "Last name", values["last"])),
        ])
        contact = ft.ResponsiveRow(spacing=12, controls=[
            ft.Container(col={"xs": 12, "sm": 6}, content=self._settings_field("email", "Email address", values["email"])),
            ft.Container(col={"xs": 12, "sm": 6}, content=self._settings_field("phone", "Phone number", values["phone"])),
        ])
        role_branch = ft.ResponsiveRow(spacing=12, controls=[
            ft.Container(col={"xs": 12, "sm": 6}, content=self._field("Role", role, read_only=True)),
            ft.Container(col={"xs": 12, "sm": 6}, content=ft.Dropdown(
                label="Home branch",
                value=self.home_branch,
                options=[ft.dropdown.Option(item) for item in LOCATIONS],
                text_size=12,
                height=52,
                border=ft.InputBorder.NONE,
                border_radius=8,
                filled=True,
                fill_color=self.c["soft"],
                on_select=lambda e: setattr(self, "home_branch", e.data or LOCATIONS[0]),
            )),
        ])

        personal = self._surface(ft.Column(spacing=12, controls=[
            self._card_title("Personal information", subtitle="Your details are visible to your team."),
            first_last,
            contact,
            role_branch,
        ]))

        security = self._surface(ft.Column(spacing=12, controls=[
            self._card_title("Security", subtitle="Keep your workspace protected."),
            ft.Column(spacing=3, controls=[
                ft.Text("Password", size=10, weight=ft.FontWeight.W_600, color=self.c["text"]),
                ft.Text("Managed by the account service.", size=9, color=self.c["muted"]),
            ]),
            ft.OutlinedButton(
                "Change password",
                on_click=lambda _e: self.show_message("Password changes are handled by the account service."),
                style=ft.ButtonStyle(color=self.c["text"]),
            ),
            ft.Divider(height=1, color=self.c["border"]),
            ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Column(spacing=2, expand=True, controls=[
                        ft.Text("Two-factor authentication", size=10, weight=ft.FontWeight.W_600, color=self.c["text"]),
                        ft.Text("An extra layer of security for your account.", size=9, color=self.c["muted"]),
                    ]),
                    ft.Switch(value=True, active_color=self.c["primary"], disabled=True),
                ],
            ),
            ft.Text("Enabled with an authenticator app.", size=9, color=self.c["positive_text"]),
        ]))

        preferences = self._surface(ft.Column(spacing=12, controls=[
            self._card_title("Preferences", subtitle="Saved for this workspace session."),
            ft.ResponsiveRow(spacing=12, controls=[
                ft.Container(col={"xs": 12, "sm": 6}, content=ft.Dropdown(
                    label="Language", value="English (US)", options=[ft.dropdown.Option("English (US)")],
                    text_size=12, height=52, border=ft.InputBorder.NONE, border_radius=8,
                    filled=True, fill_color=self.c["soft"],
                )),
                ft.Container(col={"xs": 12, "sm": 6}, content=ft.Dropdown(
                    label="Time zone", value="Asia/Manila (UTC+08:00)", options=[ft.dropdown.Option("Asia/Manila (UTC+08:00)")],
                    text_size=12, height=52, border=ft.InputBorder.NONE, border_radius=8,
                    filled=True, fill_color=self.c["soft"],
                )),
                ft.Container(col={"xs": 12, "sm": 6}, content=ft.Dropdown(
                    label="Date format", value="MM / DD / YYYY", options=[ft.dropdown.Option("MM / DD / YYYY")],
                    text_size=12, height=52, border=ft.InputBorder.NONE, border_radius=8,
                    filled=True, fill_color=self.c["soft"],
                )),
                ft.Container(col={"xs": 12, "sm": 6}, content=ft.Dropdown(
                    label="Currency", value="PHP — Philippine peso", options=[ft.dropdown.Option("PHP — Philippine peso")],
                    text_size=12, height=52, border=ft.InputBorder.NONE, border_radius=8,
                    filled=True, fill_color=self.c["soft"],
                )),
            ]),
        ]))

        notifications = self._surface(ft.Column(spacing=12, controls=[
            self._card_title("Notifications", subtitle="Choose what reaches your desk."),
            *[
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Text(label, size=10, color=self.c["text"], expand=True),
                        ft.Switch(
                            value=value,
                            active_color=self.c["primary"],
                            on_change=lambda e, name=label: self._toggle_notification(name, e),
                        ),
                    ],
                )
                for label, value in self.notification_prefs.items()
            ],
        ]))

        tabs = self._tabs(self.SETTINGS_TABS, self.settings_tab, self._settings_tab_click)
        self._mount(self._screen("Settings", [
            self._settings_header(),
            tabs,
            self._settings_body(personal, security, preferences, notifications),
        ]))

    def _settings_body(
        self,
        personal: ft.Container,
        security: ft.Container,
        preferences: ft.Container,
        notifications: ft.Container,
    ) -> ft.Control:
        if self.settings_tab == "profile":
            return ft.Column(spacing=12, controls=[
                self._columns(personal, security),
                self._columns(preferences, notifications),
            ])
        if self.settings_tab == "workspace":
            return self._workspace_settings()
        if self.settings_tab == "notifications":
            return notifications
        if self.settings_tab == "security":
            return self._columns(security, self._session_card())
        return self._billing_settings()

    def _workspace_settings(self) -> ft.Container:
        try:
            fleet = len(self.load_cars())
            team = len(self.load_users())
        except ApiError:
            fleet, team = len(self.cars), len(self.users)
        return self._surface(ft.Column(spacing=12, controls=[
            self._card_title("Workspace", subtitle="The fleet and team behind this workspace."),
            ft.ResponsiveRow(spacing=12, controls=[
                ft.Container(col={"xs": 12, "sm": 6}, content=self._field("Workspace name", "DriveEase Rentals", read_only=True)),
                ft.Container(col={"xs": 12, "sm": 6}, content=self._field("Home branch", self.home_branch, read_only=True)),
                ft.Container(col={"xs": 12, "sm": 6}, content=self._field("Vehicles in fleet", str(fleet), read_only=True)),
                ft.Container(col={"xs": 12, "sm": 6}, content=self._field("Team members", str(team), read_only=True)),
            ]),
            ft.Text(
                "Company profile editing is not part of the current API. Fleet and team counts come from the backend.",
                size=9,
                color=self.c["muted"],
            ),
        ]))

    def _session_card(self) -> ft.Container:
        return self._surface(ft.Column(spacing=12, controls=[
            self._card_title("Session", subtitle="This device is signed in to your account."),
            ft.Row(spacing=10, controls=[
                ft.Icon(ft.Icons.VERIFIED_USER_OUTLINED, size=18, color=self.c["positive_text"]),
                ft.Text(self.current_user.get("email", "—"), size=10, color=self.c["text"], no_wrap=True),
            ]),
            ft.OutlinedButton(
                "Log out",
                icon=ft.Icons.LOGOUT,
                on_click=self._logout,
                style=ft.ButtonStyle(color=self.c["danger_text"]),
            ),
        ]))

    def _billing_settings(self) -> ft.Container:
        completed = [item for item in self.reservations if item.get("status") == "completed"]
        collected = sum(float(item.get("total_price") or 0) for item in completed)
        return self._surface(ft.Column(spacing=12, controls=[
            self._card_title("Billing & plan", subtitle="Payments are recorded offline until the gateway is connected."),
            ft.Text("Operations plan", size=16, weight=ft.FontWeight.BOLD, color=self.c["text"]),
            ft.Text("One workspace for the fleet, reservations and people.", size=10, color=self.c["muted"]),
            ft.Divider(height=1, color=self.c["border"]),
            ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[
                ft.Text("Collected from completed rentals", size=10, color=self.c["muted"]),
                ft.Text(self._money(collected), size=12, weight=ft.FontWeight.BOLD, color=self.c["text"]),
            ]),
            ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[
                ft.Text("Payment gateway", size=10, color=self.c["muted"]),
                ft.Text("Not connected", size=10, color=self.c["warning_text"]),
            ]),
            ft.Text(
                "The payments API will be added later. Until then, record payments outside the app.",
                size=9,
                color=self.c["muted"],
            ),
        ]))

    def _toggle_notification(self, label: str, event: ft.ControlEvent) -> None:
        self.notification_prefs[label] = bool(getattr(event, "data", False) in (True, "true", "True"))
        self.show_message(f"{label} preference saved for this session.")

    def _save_settings(self, _event: ft.ControlEvent | None = None) -> None:
        values = self._read_profile_fields()
        full_name = f"{values.get('first', '')} {values.get('last', '')}".strip()
        email = values.get("email", "")
        if len(full_name) < 2:
            self.show_message("Enter your first and last name.")
            return
        if "@" not in email:
            self.show_message("Enter a valid email address.")
            return
        user_id = self.current_user.get("id")
        if user_id is None:
            self.show_message("This session has no account id. Sign in again.")
            return
        try:
            updated = self.api.update_user(
                int(user_id),
                {"full_name": full_name, "email": email, "phone": values.get("phone") or None},
            )
        except ApiError as exc:
            self.show_message(str(exc))
            return
        if isinstance(updated, dict):
            self.current_user.update(updated)
        else:
            self.current_user.update({"full_name": full_name, "email": email, "phone": values.get("phone")})
        self.settings_values = None
        self.show_message("Settings saved.")
        self.refresh()

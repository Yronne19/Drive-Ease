"""The dark operations sidebar used by the dashboard pages."""

from __future__ import annotations

from typing import Callable

import flet as ft

from assets.styles import Palette
from components.base import Component
from components.nav_item import NavItem


NAV_LINKS = (
    ("Overview", ft.Icons.GRID_VIEW),
    ("Create reservation", ft.Icons.ADD_CIRCLE_OUTLINE),
    ("My reservations", ft.Icons.CALENDAR_MONTH),
    ("Browse cars", ft.Icons.DIRECTIONS_CAR_FILLED),
    ("Transactions", ft.Icons.RECEIPT_LONG_OUTLINED),
    ("Settings", ft.Icons.SETTINGS_OUTLINED),
)


class Sidebar(Component):
    """Brand, client navigation, support card and signed-in user."""

    def __init__(
        self,
        palette: Palette,
        selected: str,
        is_dark: bool = False,
        on_toggle_theme: Callable[[ft.ControlEvent], None] | None = None,
        on_navigate: Callable[[str], None] | None = None,
        current_user: dict | None = None,
        on_support: Callable[[ft.ControlEvent], None] | None = None,
        profile_picture_url: str | None = None,
        on_profile: Callable[[ft.ControlEvent], None] | None = None,
        on_logout: Callable[[ft.ControlEvent], None] | None = None,
    ) -> None:
        super().__init__(palette)
        self.selected = selected
        self.is_dark = is_dark
        self.on_toggle_theme = on_toggle_theme
        self.on_navigate = on_navigate or (lambda _label: None)
        self.current_user = current_user or {}
        self.on_support = on_support
        self.profile_picture_url = profile_picture_url
        self.on_profile = on_profile
        self.on_logout = on_logout

    def _brand(self) -> ft.Column:
        p = self.palette
        return ft.Column(
            spacing=2,
            controls=[
                ft.Text("Drive Ease", size=24, weight=ft.FontWeight.BOLD, color=p.sidebar_text),
                ft.Text(
                    "CAR RENTAL SERVICE",
                    size=7,
                    weight=ft.FontWeight.W_600,
                    color=p.sidebar_muted,
                ),
            ],
        )

    def _navigation(self) -> ft.Column:
        return ft.Column(
            spacing=5,
            controls=[
                NavItem(
                    label,
                    icon,
                    self.palette,
                    selected=label == self.selected,
                    on_click=lambda _event, name=label: self.on_navigate(name),
                )
                for label, icon in NAV_LINKS
            ],
        )

    def _plan_card(self) -> ft.Container:
        p = self.palette
        return ft.Container(
            padding=12,
            bgcolor=p.sidebar_selected,
            border_radius=10,
            content=ft.Column(
                spacing=5,
                controls=[
                    ft.Text("Need a hand?", size=12, weight=ft.FontWeight.BOLD, color=p.sidebar_text),
                    ft.Text("Our team is here to help.", size=10, color=p.sidebar_muted),
                    ft.TextButton(
                        "Contact support ↗",
                        on_click=self.on_support,
                        style=ft.ButtonStyle(color=p.accent, padding=0),
                    ),
                ],
            ),
        )

    def _user_footer(self) -> ft.Container:
        p = self.palette
        theme_action = self.on_toggle_theme or (lambda _event: None)
        full_name = str(self.current_user.get("full_name", "DriveEase member"))
        initials = "".join(part[0] for part in full_name.split()[:2]).upper() or "DE"
        role = str(self.current_user.get("role", "customer")).lower()
        role_label = {"admin": "Administrator", "staff": "Operations staff"}.get(role, "Customer")
        return ft.Container(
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
                        foreground_image_src=self.profile_picture_url,
                        content=ft.Text(initials, size=9, weight=ft.FontWeight.BOLD),
                    ),
                    ft.Container(
                        expand=True,
                        on_click=self.on_profile,
                        content=ft.Column(
                            spacing=1,
                            controls=[
                                ft.Text(
                                    full_name,
                                    size=10,
                                    weight=ft.FontWeight.W_600,
                                    color=p.sidebar_text,
                                    # Show the whole name; a long one wraps to a second line.
                                    max_lines=2,
                                ),
                                ft.Text(role_label, size=8.5, color=p.sidebar_muted, no_wrap=True),
                            ],
                        ),
                    ),
                    ft.IconButton(
                        icon=ft.Icons.LOGOUT,
                        icon_color=p.sidebar_muted,
                        icon_size=14,
                        tooltip="Log out",
                        on_click=self.on_logout,
                    ) if self.on_logout else ft.Container(),
                    ft.IconButton(
                        icon=ft.Icons.DARK_MODE_OUTLINED if not self.is_dark else ft.Icons.LIGHT_MODE_OUTLINED,
                        icon_color=p.sidebar_muted,
                        icon_size=15,
                        tooltip="Toggle theme",
                        on_click=theme_action,
                    ),
                ],
            ),
        )

    def build(self) -> ft.Container:
        p = self.palette
        return ft.Container(
            width=220,
            padding=ft.Padding.symmetric(horizontal=10, vertical=20),
            bgcolor=p.sidebar_bg,
            content=ft.Column(
                expand=True,
                spacing=22,
                controls=[
                    self._brand(),
                    ft.Text("WORKSPACE", size=8, color=p.sidebar_muted, weight=ft.FontWeight.W_600),
                    self._navigation(),
                    ft.Container(expand=True),
                    self._plan_card(),
                    self._user_footer(),
                ],
            ),
        )

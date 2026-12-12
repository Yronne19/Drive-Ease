"""The application sidebar."""

from __future__ import annotations

from typing import Callable

import flet as ft

from assets.styles import Palette
from components.base import Component
from components.nav_item import NavItem

NAV_LINKS = (
    ("Dashboard", ft.Icons.DASHBOARD),
    ("New Reservation", ft.Icons.EVENT_AVAILABLE),
    ("Browse cars", ft.Icons.DIRECTIONS_CAR_FILLED),
    ("My bookings", ft.Icons.BOOKMARK_BORDER),
    ("Settings", ft.Icons.SETTINGS),
)


class Sidebar(Component):
    """Logo, navigation, dark mode switch and support card."""

    def __init__(
        self,
        palette: Palette,
        selected: str,
        is_dark: bool,
        on_toggle_theme: Callable[[ft.ControlEvent], None],
        on_navigate: Callable[[str], None] | None = None,
    ) -> None:
        super().__init__(palette)
        self.selected = selected
        self.is_dark = is_dark
        self.on_toggle_theme = on_toggle_theme
        self.on_navigate = on_navigate or (lambda _label: None)

    def _brand(self) -> ft.Row:
        p = self.palette
        return ft.Row(
            spacing=10,
            controls=[
                ft.Container(
                    width=38,
                    height=38,
                    alignment=ft.Alignment(0, 0),
                    bgcolor=p.primary,
                    border_radius=12,
                    content=ft.Icon(ft.Icons.DIRECTIONS_CAR_FILLED, color=p.on_primary, size=22),
                ),
                ft.Text("DriveEase", size=20, weight=ft.FontWeight.BOLD, color=p.text),
            ],
        )

    def _navigation(self) -> ft.Column:
        return ft.Column(
            spacing=7,
            controls=[
                NavItem(
                    label,
                    icon,
                    self.palette,
                    selected=label == self.selected,
                    on_click=lambda _e, name=label: self.on_navigate(name),
                )
                for label, icon in NAV_LINKS
            ],
        )

    def _theme_switch(self) -> ft.Container:
        p = self.palette
        return ft.Container(
            padding=ft.Padding.symmetric(horizontal=10, vertical=4),
            border_radius=12,
            border=ft.Border.all(1, p.border),
            content=ft.Row(
                spacing=8,
                controls=[
                    ft.Icon(
                        ft.Icons.DARK_MODE if self.is_dark else ft.Icons.LIGHT_MODE,
                        size=18,
                        color=p.primary,
                    ),
                    ft.Text("Dark mode", size=13, color=p.text, expand=True),
                    ft.Switch(
                        value=self.is_dark,
                        active_color=p.primary,
                        on_change=self.on_toggle_theme,
                    ),
                ],
            ),
        )

    def _support_card(self) -> ft.Container:
        p = self.palette
        return ft.Container(
            padding=14,
            bgcolor=p.soft,
            border_radius=14,
            content=ft.Column(
                spacing=6,
                controls=[
                    ft.Text("Need a hand?", size=13, weight=ft.FontWeight.W_600, color=p.text),
                    ft.Text("Our team is here to help.", size=11, color=p.muted),
                    ft.TextButton("Contact support", style=ft.ButtonStyle(color=p.primary)),
                ],
            ),
        )

    def build(self) -> ft.Container:
        return ft.Container(
            width=220,
            padding=22,
            bgcolor=self.palette.card_bg,
            shadow=[
                ft.BoxShadow(
                    blur_radius=18,
                    spread_radius=-2,
                    color="#00000024",
                    offset=ft.Offset(4, 0),
                )
            ],
            content=ft.Column(
                expand=True,
                spacing=24,
                controls=[
                    self._brand(),
                    ft.Container(
                        padding=ft.Padding.only(top=2),
                        content=self._navigation(),
                    ),
                    ft.Container(expand=True),
                    self._theme_switch(),
                    self._support_card(),
                ],
            ),
        )

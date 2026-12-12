"""The title row of a page."""

from __future__ import annotations

import flet as ft

from assets.styles import Palette
from components.base import Component


class PageHeader(Component):
    """Page title, subtitle and the user avatar."""

    def __init__(self, palette: Palette, title: str, subtitle: str, initials: str = "JD") -> None:
        super().__init__(palette)
        self.title = title
        self.subtitle = subtitle
        self.initials = initials

    def build(self) -> ft.Row:
        p = self.palette
        return ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Column(
                    spacing=4,
                    controls=[
                        ft.Text(self.title, size=26, weight=ft.FontWeight.BOLD, color=p.text),
                        ft.Text(self.subtitle, size=13, color=p.muted),
                    ],
                ),
                ft.Container(
                    width=40,
                    height=40,
                    alignment=ft.Alignment(0, 0),
                    bgcolor=p.avatar_bg,
                    border_radius=20,
                    content=ft.Text(
                        self.initials,
                        size=13,
                        weight=ft.FontWeight.W_600,
                        color=p.primary,
                    ),
                ),
            ],
        )

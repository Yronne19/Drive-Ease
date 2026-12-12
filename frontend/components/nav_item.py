"""One link in the sidebar navigation."""

from __future__ import annotations

from typing import Callable

import flet as ft

from assets.styles import Palette


class NavItem(ft.Container):
    """A sidebar link with an icon and a label."""

    def __init__(
        self,
        label: str,
        icon: str,
        palette: Palette,
        selected: bool = False,
        on_click: Callable[[ft.ControlEvent], None] | None = None,
    ) -> None:
        colour = palette.accent if selected else palette.sidebar_muted
        super().__init__(
            padding=ft.Padding.symmetric(horizontal=14, vertical=12),
            border_radius=12,
            bgcolor=palette.sidebar_selected if selected else None,
            on_click=on_click,
            content=ft.Row(
                spacing=12,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Icon(icon, size=19, color=colour),
                    ft.Text(
                        label,
                        size=14,
                        color=colour,
                        weight=ft.FontWeight.W_600 if selected else ft.FontWeight.NORMAL,
                    ),
                ],
            ),
        )

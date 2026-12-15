"""Reusable fleet card used by the customer car browser."""

from __future__ import annotations

from typing import Any, Callable

import flet as ft

from assets.styles import Palette
from components.base import Component
from components.widgets import (
    HEART,
    STAR,
    category_icon,
    category_tag,
    status_badge,
)


class CarCard(Component):
    """Present one API car and expose favorite and booking actions."""

    def __init__(
        self,
        palette: Palette,
        car: dict[str, Any],
        favorite: bool,
        on_open: Callable[[dict[str, Any]], None],
        on_favorite: Callable[[dict[str, Any]], None],
        resolve_image_url: Callable[[str | None], str | None],
        format_price: Callable[[Any], str],
    ) -> None:
        super().__init__(palette)
        self.car = car
        self.favorite = favorite
        self.on_open = on_open
        self.on_favorite = on_favorite
        self.resolve_image_url = resolve_image_url
        self.format_price = format_price

    def _photo(self) -> ft.Container:
        p = self.palette
        image_url = self.resolve_image_url(self.car.get("image_url"))
        if image_url:
            image: ft.Control = ft.Image(
                src=image_url,
                expand=True,
                height=128,
                fit=ft.BoxFit.COVER,
            )
        else:
            image = ft.Icon(
                category_icon(str(self.car.get("category", ""))),
                size=56,
                color=p.primary,
            )
        return ft.Container(
            height=128,
            alignment=ft.Alignment(0, 0),
            bgcolor=p.soft,
            border_radius=12,
            content=image,
            ink=True,
            tooltip="View details",
            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
            on_click=lambda _event: self.on_open(self.car),
        )

    def _action_button(self, available: bool) -> ft.Container:
        p = self.palette
        return ft.Container(
            content=ft.Row(
                [
                    ft.Icon(
                        ft.Icons.CHECK if available else ft.Icons.VISIBILITY_OUTLINED,
                        size=15,
                        color=p.on_primary if available else p.primary,
                    ),
                    ft.Text(
                        "View & book" if available else "View details",
                        size=11,
                        color=p.on_primary if available else p.primary,
                        weight=ft.FontWeight.W_600,
                    ),
                ],
                spacing=4,
                tight=True,
            ),
            bgcolor=p.primary if available else p.soft,
            border_radius=10,
            padding=ft.Padding.symmetric(horizontal=14, vertical=9),
            ink=True,
            on_click=lambda _event: self.on_open(self.car),
        )

    def build(self) -> ft.Container:
        p = self.palette
        car = self.car
        available = bool(car.get("is_available", True))
        name = f"{car.get('brand', '')} {car.get('model', '')}".strip() or "Vehicle"
        favorite_button = ft.IconButton(
            icon=ft.Icons.FAVORITE if self.favorite else ft.Icons.FAVORITE_BORDER,
            icon_color=HEART if self.favorite else p.muted,
            icon_size=20,
            tooltip="Remove from favorites" if self.favorite else "Add to favorites",
            on_click=lambda _event: self.on_favorite(car),
        )
        spec = (
            f"{car.get('year', '—')} · {car.get('transmission', 'Automatic')} · "
            f"{car.get('seats', 5)} seats"
        )
        return ft.Container(
            col={"xs": 12, "sm": 6, "md": 4, "lg": 3},
            height=372,
            padding=16,
            bgcolor=p.card_bg,
            border=ft.Border.all(1, p.border),
            border_radius=16,
            content=ft.Column(
                spacing=9,
                controls=[
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Row(
                                spacing=6,
                                tight=True,
                                controls=[
                                    category_tag(p, str(car.get("category", "Car"))),
                                    status_badge(p, available),
                                ],
                            ),
                            favorite_button,
                        ],
                    ),
                    self._photo(),
                    ft.Row(
                        controls=[
                            ft.Text(
                                name,
                                size=14,
                                weight=ft.FontWeight.BOLD,
                                color=p.text,
                                expand=True,
                                max_lines=1,
                                overflow=ft.TextOverflow.ELLIPSIS,
                            ),
                            ft.Row(
                                spacing=3,
                                tight=True,
                                controls=[
                                    ft.Icon(ft.Icons.STAR, color=STAR, size=15),
                                    ft.Text(
                                        f"{float(car.get('rating') or 0):.1f}",
                                        size=11,
                                        color=p.text,
                                    ),
                                ],
                            ),
                        ],
                    ),
                    ft.Text(spec, size=11, color=p.muted),
                    ft.Container(expand=True),
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Column(
                                spacing=0,
                                controls=[
                                    ft.Text(
                                        self.format_price(car.get("price_per_day", 0)),
                                        size=18,
                                        weight=ft.FontWeight.BOLD,
                                        color=p.text,
                                    ),
                                    ft.Text("/ day", size=10, color=p.muted),
                                ],
                            ),
                            self._action_button(available),
                        ],
                    ),
                ],
            ),
        )

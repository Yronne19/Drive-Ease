"""Vehicle details dialog for the browse-cars screen."""

from __future__ import annotations

from typing import Any, Callable

import flet as ft

from assets.styles import Palette
from components.widgets import (
    HEART,
    STAR,
    category_icon,
    category_tag,
    status_badge,
)


class CarDetailsDialog:
    """Show one API vehicle and send the user to the reservation screen."""

    def __init__(
        self,
        page: ft.Page,
        palette: Palette,
        car: dict[str, Any],
        on_book: Callable[[dict[str, Any]], None],
        resolve_image_url: Callable[[str | None], str | None],
        format_price: Callable[[Any], str],
    ) -> None:
        self.page = page
        self.palette = palette
        self.car = car
        self.on_book = on_book
        self.resolve_image_url = resolve_image_url
        self.format_price = format_price
        self._gallery = self._build_gallery()
        self._gallery_index = 0
        self._gallery_image: ft.Image | None = None
        self._gallery_label: ft.Text | None = None
        self._gallery_count: ft.Text | None = None

    def _build_gallery(self) -> list[tuple[str, str]]:
        car = self.car
        gallery: list[tuple[str, str]] = []
        seen_urls: set[str] = set()

        for image in car.get("image_gallery") or []:
            if not isinstance(image, dict):
                continue
            image_url = self.resolve_image_url(image.get("url"))
            if image_url and image_url not in seen_urls:
                gallery.append((str(image.get("label") or "View"), image_url))
                seen_urls.add(image_url)

        main_url = self.resolve_image_url(car.get("image_url"))
        if main_url and main_url not in seen_urls:
            gallery.insert(0, ("Main", main_url))
        return gallery

    def _photo(self) -> ft.Container:
        p = self.palette
        car = self.car
        if self._gallery:
            label, image_url = self._gallery[0]
            self._gallery_image = ft.Image(
                src=image_url,
                expand=True,
                fit=ft.BoxFit.CONTAIN,
            )
            photo_content: ft.Control = self._gallery_image
        else:
            label = "Photo unavailable"
            photo_content = ft.Icon(
                category_icon(str(car.get("category", ""))),
                size=72,
                color=p.primary,
            )
        self._gallery_label = ft.Text(label, size=11, color=p.muted)
        self._gallery_count = ft.Text(
            f"{self._gallery_index + 1} / {len(self._gallery)}" if self._gallery else "",
            size=11,
            color=p.muted,
        )
        photo_controls: list[ft.Control] = []
        if len(self._gallery) > 1:
            photo_controls.extend([
                ft.IconButton(
                    icon=ft.Icons.CHEVRON_LEFT,
                    tooltip="Previous photo",
                    on_click=lambda _event: self._change_gallery(-1),
                ),
                ft.Container(
                    height=260,
                    expand=True,
                    alignment=ft.Alignment(0, 0),
                    content=photo_content,
                ),
                ft.IconButton(
                    icon=ft.Icons.CHEVRON_RIGHT,
                    tooltip="Next photo",
                    on_click=lambda _event: self._change_gallery(1),
                ),
            ])
        else:
            photo_controls.append(ft.Container(
                height=260,
                expand=True,
                alignment=ft.Alignment(0, 0),
                content=photo_content,
            ))
        return ft.Container(
            padding=10,
            bgcolor=p.soft,
            border_radius=14,
            content=ft.Column(
                spacing=4,
                controls=[
                    ft.Row(
                        spacing=4,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=photo_controls,
                    ),
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[self._gallery_label, self._gallery_count],
                    ),
                ],
            ),
            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
        )

    def _change_gallery(self, step: int) -> None:
        if len(self._gallery) < 2:
            return
        self._gallery_index = (self._gallery_index + step) % len(self._gallery)
        label, image_url = self._gallery[self._gallery_index]
        if self._gallery_image is not None:
            self._gallery_image.src = image_url
            self._gallery_image.update()
        if self._gallery_label is not None:
            self._gallery_label.value = label
            self._gallery_label.update()
        if self._gallery_count is not None:
            self._gallery_count.value = f"{self._gallery_index + 1} / {len(self._gallery)}"
            self._gallery_count.update()

    def _specs(self) -> ft.Column:
        p = self.palette
        car = self.car
        available = bool(car.get("is_available", True))
        name = f"{car.get('brand', '')} {car.get('model', '')}".strip()
        rows = [
            ("Brand", str(car.get("brand", "—"))),
            ("Model", str(car.get("model", "—"))),
            ("Year", str(car.get("year", "—"))),
            ("Category", str(car.get("category", "—"))),
            ("Transmission", str(car.get("transmission", "—"))),
            ("Seats", f"{car.get('seats', '—')} seats"),
            ("Daily rate", f"{self.format_price(car.get('price_per_day', 0))} / day"),
            ("Rating", f"{float(car.get('rating') or 0):.1f} / 5"),
        ]
        return ft.Column(
            spacing=8,
            controls=[
                ft.Row(
                    spacing=8,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        category_tag(p, str(car.get("category", "Car"))),
                        status_badge(p, available),
                        ft.Row(
                            [
                                ft.Icon(ft.Icons.STAR, color=STAR, size=16),
                                ft.Text(
                                    f"{float(car.get('rating') or 0):.1f}",
                                    size=12,
                                    color=p.text,
                                ),
                            ],
                            spacing=3,
                            tight=True,
                        ),
                    ],
                ),
                ft.Text(
                    name or "Vehicle",
                    size=20,
                    weight=ft.FontWeight.BOLD,
                    color=p.text,
                ),
                *[
                    ft.Row(
                        controls=[
                            ft.Text(label, size=11, color=p.muted, width=110),
                            ft.Text(value, size=12, color=p.text, expand=True),
                        ]
                    )
                    for label, value in rows
                ],
            ],
        )

    def show(self) -> None:
        p = self.palette
        car = self.car
        available = bool(car.get("is_available", True))
        book_button = ft.Container(
            content=ft.Row(
                [
                    ft.Icon(
                        ft.Icons.CHECK,
                        size=16,
                        color=p.on_primary if available else p.muted,
                    ),
                    ft.Text(
                        "Book now" if available else "Not available",
                        size=12,
                        color=p.on_primary if available else p.muted,
                        weight=ft.FontWeight.W_600,
                    ),
                ],
                spacing=6,
                tight=True,
            ),
            bgcolor=p.primary if available else p.soft,
            border_radius=10,
            padding=ft.Padding.symmetric(horizontal=18, vertical=10),
            ink=available,
            on_click=(lambda _event: self._book()) if available else None,
        )
        dialog = ft.AlertDialog(
            modal=True,
            scrollable=True,
            bgcolor=p.card_bg,
            shape=ft.RoundedRectangleBorder(radius=18),
            title=ft.Text(
                f"{car.get('brand', '')} {car.get('model', '')}".strip(),
                size=18,
                weight=ft.FontWeight.BOLD,
                color=p.text,
            ),
            content=ft.Container(
                width=max(280, min(560, int(self.page.width or 1280) - 96)),
                content=ft.Column(
                    tight=True,
                    spacing=14,
                    scroll=ft.ScrollMode.AUTO,
                    controls=[self._photo(), self._specs()],
                ),
            ),
            actions=[
                ft.TextButton(
                    "Close",
                    on_click=lambda _event: self.page.pop_dialog(),
                ),
                book_button,
            ],
        )
        self.page.show_dialog(dialog)

    def _book(self) -> None:
        self.page.pop_dialog()
        self.on_book(self.car)

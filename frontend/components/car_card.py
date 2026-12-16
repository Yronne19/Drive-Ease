"""Reusable fleet card used by the customer car browser."""

from __future__ import annotations

from typing import Any, Callable

import flet as ft

from assets.styles import Palette
from components.base import Component
from components.widgets import (
    HEART,
    STAR,
    car_available_units,
    car_categories,
    car_status,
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
        on_rate: Callable[[dict[str, Any]], None] | None = None,
        rating: float | None = None,
        bookable: bool = True,
    ) -> None:
        super().__init__(palette)
        self.car = car
        self.bookable = bookable
        self.favorite = favorite
        self.on_open = on_open
        self.on_favorite = on_favorite
        self.resolve_image_url = resolve_image_url
        self.format_price = format_price
        self.on_rate = on_rate
        self.rating = float(rating if rating is not None else (car.get("rating") or 0))
        self._favorite_button: ft.IconButton | None = None
        self._rating_text: ft.Text | None = None
        self._gallery = self._build_gallery()
        self._gallery_index = 0
        self._gallery_image: ft.Image | None = None
        self._gallery_label: ft.Text | None = None
        self._gallery_count: ft.Text | None = None
        self._card_control: ft.Container | None = None

    def _build_gallery(self) -> list[tuple[str, str]]:
        gallery: list[tuple[str, str]] = []
        seen: set[str] = set()
        for item in self.car.get("image_gallery") or []:
            if not isinstance(item, dict):
                continue
            url = self.resolve_image_url(item.get("url"))
            if url and url not in seen:
                gallery.append((str(item.get("label") or "View"), url))
                seen.add(url)
        main = self.resolve_image_url(self.car.get("image_url"))
        if main and main not in seen:
            gallery.insert(0, ("Main", main))
        return gallery

    def _on_previous_photo(self, _event: ft.ControlEvent) -> None:
        self._change_photo(-1)

    def _on_next_photo(self, _event: ft.ControlEvent) -> None:
        self._change_photo(1)

    def _change_photo(self, step: int) -> None:
        if len(self._gallery) < 2:
            return
        self._gallery_index = (self._gallery_index + step) % len(self._gallery)
        label, url = self._gallery[self._gallery_index]
        # Update child values first, then refresh the mounted card as a whole.
        # Calling update() on an individual child can fail in Flet when that
        # child has not been attached to a Page (or the card was rebuilt).
        if self._gallery_image:
            self._gallery_image.src = url
        if self._gallery_label:
            self._gallery_label.value = label
        if self._gallery_count:
            self._gallery_count.value = f"{self._gallery_index + 1}/{len(self._gallery)}"

        if self._card_control is not None:
            try:
                if self._card_control.page is not None:
                    self._card_control.update()
            except RuntimeError:
                # The card may have been removed while an event was queued.
                # Its updated values will be rendered on the next build.
                pass

    def _photo(self) -> ft.Container:
        """Build a constrained gallery row so photos fit and arrows stay clickable."""
        p = self.palette
        photo_height = 152
        if self._gallery:
            # The image fills its box at any card width (no empty side gaps).
            self._gallery_image = ft.Image(
                src=self._gallery[0][1],
                fit=ft.BoxFit.COVER,
                gapless_playback=True,
                expand=True,
            )
            photo: ft.Control = ft.Container(
                expand=True,
                height=photo_height,
                # Keep the gallery frame colour behind transparent car photos.
                bgcolor=p.soft,
                border_radius=10,
                clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                alignment=ft.Alignment(0, 0),
                content=self._gallery_image,
                on_click=lambda _e: self.on_open(self.car),
                ink=True,
            )
        else:
            self._gallery_image = None
            photo = ft.Container(
                expand=True,
                height=photo_height,
                alignment=ft.Alignment(0, 0),
                content=ft.Icon(
                    category_icon(str(self.car.get("category", ""))),
                    size=56,
                    color=p.primary,
                ),
            )

        self._gallery_label = ft.Text(
            self._gallery[0][0] if self._gallery else "",
            size=9,
            color=p.muted,
            max_lines=1,
            overflow=ft.TextOverflow.ELLIPSIS,
        )
        self._gallery_count = ft.Text(
            f"1/{len(self._gallery)}" if self._gallery else "",
            size=9,
            color=p.muted,
        )

        # Keep navigation buttons beside the image, not over it. This prevents
        # the image click surface from stealing the previous-photo click.
        controls: list[ft.Control] = []
        if len(self._gallery) > 1:
            controls.append(
                ft.IconButton(
                    icon=ft.Icons.CHEVRON_LEFT,
                    icon_size=22,
                    icon_color=p.text,
                    bgcolor=p.card_bg,
                    tooltip="Previous photo",
                    on_click=self._on_previous_photo,
                )
            )
        controls.append(photo)
        if len(self._gallery) > 1:
            controls.append(
                ft.IconButton(
                    icon=ft.Icons.CHEVRON_RIGHT,
                    icon_size=22,
                    icon_color=p.text,
                    bgcolor=p.card_bg,
                    tooltip="Next photo",
                    on_click=self._on_next_photo,
                )
            )

        return ft.Container(
            width=float("inf"),
            height=178,
            bgcolor=p.soft,
            border_radius=12,
            padding=ft.Padding.symmetric(horizontal=4, vertical=6),
            content=ft.Column(
                spacing=2,
                controls=[
                    ft.Row(
                        expand=True,
                        spacing=2,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=controls,
                    ),
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[self._gallery_label, self._gallery_count],
                    ),
                ],
            ),
            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
        )

    def set_favorite(self, favorite: bool) -> None:
        """Update only the heart button, so the page keeps its scroll position."""
        self.favorite = favorite
        button = self._favorite_button
        if button is None:
            return
        p = self.palette
        button.icon = ft.Icons.FAVORITE if favorite else ft.Icons.FAVORITE_BORDER
        button.icon_color = HEART if favorite else p.muted
        button.tooltip = "Remove from favorites" if favorite else "Add to favorites"
        try:
            if button.page is not None:
                button.update()
        except RuntimeError:
            pass

    def set_rating(self, value: float) -> None:
        """Update only the star score text."""
        self.rating = value
        if self._rating_text is None:
            return
        self._rating_text.value = f"{value:.1f}"
        try:
            if self._rating_text.page is not None:
                self._rating_text.update()
        except RuntimeError:
            pass

    def _action_button(self, available: bool) -> ft.Container:
        p = self.palette
        can_book = available and self.bookable
        if can_book:
            label = "View & book"
        elif self.bookable:
            label = "View details"
        else:
            label = "View car"
        return ft.Container(
            content=ft.Row(
                [
                                            ft.Icon(
                        ft.Icons.CHECK if can_book else ft.Icons.VISIBILITY_OUTLINED,
                        size=15,
                        color=p.on_primary if can_book else p.primary,
                    ),
                    ft.Text(
                        label,
                        size=10,
                        color=p.on_primary if can_book else p.primary,
                        weight=ft.FontWeight.W_600,
                    ),
                ],
                spacing=4,
                tight=True,
            ),
            bgcolor=p.primary if can_book else p.soft,
            border_radius=10,
            padding=ft.Padding.symmetric(horizontal=8, vertical=8),
            ink=True,
            on_click=lambda _event: self.on_open(self.car),
        )

    def build(self) -> ft.Container:
        p = self.palette
        car = self.car
        status = car_status(car)
        available = status == "available" and car_available_units(car) > 0
        name = f"{car.get('brand', '')} {car.get('model', '')}".strip() or "Vehicle"
        favorite_button = ft.IconButton(
            icon=ft.Icons.FAVORITE if self.favorite else ft.Icons.FAVORITE_BORDER,
            icon_color=HEART if self.favorite else p.muted,
            icon_size=20,
            tooltip="Remove from favorites" if self.favorite else "Add to favorites",
            on_click=lambda _event: self.on_favorite(car),
        )
        self._favorite_button = favorite_button
        self._rating_text = ft.Text(f"{self.rating:.1f}", size=11, color=p.text)
        rating_control: ft.Control = ft.Row(
            spacing=3,
            tight=True,
            controls=[
                ft.Icon(ft.Icons.STAR, color=STAR, size=15),
                self._rating_text,
            ],
        )
        if self.on_rate is not None:
            rating_control = ft.Container(
                content=rating_control,
                padding=ft.Padding.symmetric(horizontal=4, vertical=2),
                border_radius=8,
                ink=True,
                tooltip="Rate this car",
                on_click=lambda _event: self.on_rate(car),
            )
        quantity = int(car.get("quantity") or 1)
        available_units = car_available_units(car)
        spec = (
            f"{car.get('year', '—')} · {car.get('transmission', 'Automatic')} · "
            f"{car.get('seats', 5)} seats · {available_units}/{quantity} unit(s) available"
        )
        self._card_control = ft.Container(
            col={"xs": 12, "sm": 6, "md": 4, "lg": 3},
            padding=12,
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
                                spacing=4,
                                run_spacing=4,
                                wrap=True,
                                tight=True,
                                expand=True,
                                controls=[
                                    *[
                                        category_tag(p, label)
                                        for label in (car_categories(car) or ["Car"])
                                    ],
                                    status_badge(p, status),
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
                            rating_control,
                        ],
                    ),
                    ft.Text(spec, size=11, color=p.muted),
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        wrap=True,
                        run_spacing=6,
                        controls=[
                            ft.Column(
                                spacing=0,
                                controls=[
                                    ft.Text(
                                        self.format_price(car.get("price_per_day", 0)),
                                        size=16,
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
        return self._card_control

"""Vehicle details dialog for the browse-cars screen."""

from __future__ import annotations

from typing import Any, Callable

import flet as ft

from utils.notify import close_dialog

from assets.styles import Palette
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


class CarDetailsDialog:
    """Show one API vehicle and send the user to the reservation screen."""

    def __init__(
        self,
        page: ft.Page,
        palette: Palette,
        car: dict[str, Any],
        on_book: Callable[[dict[str, Any]], None] | None,
        resolve_image_url: Callable[[str | None], str | None],
        format_price: Callable[[Any], str],
        on_rate: Callable[[dict[str, Any]], None] | None = None,
    ) -> None:
        self.page = page
        self.palette = palette
        self.car = car
        self.on_book = on_book
        self.resolve_image_url = resolve_image_url
        self.format_price = format_price
        self.on_rate = on_rate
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
        status = car_status(car)
        name = f"{car.get('brand', '')} {car.get('model', '')}".strip()
        categories = car_categories(car) or ["—"]
        rows = [
            ("Brand", str(car.get("brand", "—"))),
            ("Model", str(car.get("model", "—"))),
            ("Year", str(car.get("year", "—"))),
            ("Categories", ", ".join(categories)),
            ("Quantity", f"{car_available_units(car)} of {int(car.get('quantity') or 1)} unit(s) available"),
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
                        *[
                            category_tag(p, label)
                            for label in (car_categories(car) or ["Car"])
                        ],
                        status_badge(p, status),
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
        status = car_status(car)
        available = status == "available" and car_available_units(car) > 0
        status_messages = {
            "rented": "This car is currently rented. All units are in use.",
            "maintenance": "This car is under maintenance and cannot be booked now.",
            "unavailable": "This car is not available for booking right now.",
        }
        notice: ft.Control | None = None
        if not available and self.on_book is not None:
            notice = ft.Container(
                padding=10,
                bgcolor=p.soft,
                border_radius=8,
                content=ft.Text(
                    status_messages.get(status, status_messages["unavailable"]),
                    size=11,
                    color="#B45D4A",
                    weight=ft.FontWeight.W_600,
                ),
            )
        book_button: ft.Control | None = None
        if self.on_book is not None:
            book_button = ft.Container(
                content=ft.Row(
                    [
                        ft.Icon(
                            ft.Icons.CHECK,
                            size=16,
                            color=p.on_primary if available else p.muted,
                        ),
                        ft.Text(
                            "Book now" if available else status.title(),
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
                width=max(196, min(560, int(self.page.width or 1280) - 144)),
                content=ft.Column(
                    tight=True,
                    spacing=14,
                    scroll=ft.ScrollMode.AUTO,
                    controls=[
                        self._photo(),
                        self._specs(),
                        *( [notice] if notice is not None else [] ),
                    ],
                ),
            ),
            actions=[
                *(
                    [ft.TextButton(
                        "Rate this car",
                        icon=ft.Icons.STAR_OUTLINE,
                        on_click=lambda _event: self._rate(),
                    )]
                    if self.on_rate is not None
                    else []
                ),
                ft.TextButton(
                    "Close",
                    on_click=lambda _event: close_dialog(self.page),
                ),
                *([book_button] if book_button is not None else []),
            ],
        )
        self.page.show_dialog(dialog)

    def _book(self) -> None:
        close_dialog(self.page)
        self.on_book(self.car)

    def _rate(self) -> None:
        if self.on_rate is None:
            return
        close_dialog(self.page)
        self.on_rate(self.car)


class RatingDialog:
    """Let the customer give a car 1 to 5 stars with an optional comment."""

    LABELS = {1: "Poor", 2: "Fair", 3: "Good", 4: "Very good", 5: "Excellent"}

    def __init__(
        self,
        page: ft.Page,
        palette: Palette,
        car: dict[str, Any],
        current_rating: float,
        user_rating: int | None,
        on_submit: Callable[[int, str], None],
    ) -> None:
        self.page = page
        self.palette = palette
        self.car = car
        self.current_rating = float(current_rating or 0)
        self.user_rating = user_rating
        self.on_submit = on_submit

    def show(self) -> None:
        p = self.palette
        car = self.car
        state = {"score": int(self.user_rating or 0)}
        name = f"{car.get('brand', '')} {car.get('model', '')}".strip() or "this car"
        hint = ft.Text(
            self.LABELS.get(state["score"], "Tap a star to rate."),
            size=11,
            color=p.muted,
        )
        stars: list[ft.IconButton] = []

        def refresh(_event: ft.ControlEvent | None = None) -> None:
            for value, button in enumerate(stars, start=1):
                button.icon = ft.Icons.STAR if value <= state["score"] else ft.Icons.STAR_BORDER
                button.icon_color = STAR if value <= state["score"] else p.muted
                try:
                    if button.page is not None:
                        button.update()
                except RuntimeError:
                    pass
            hint.value = self.LABELS.get(state["score"], "Tap a star to rate.")
            hint.color = p.muted
            try:
                if hint.page is not None:
                    hint.update()
            except RuntimeError:
                pass

        def pick(value: int):
            def handler(_event: ft.ControlEvent) -> None:
                state["score"] = value
                refresh(_event)
            return handler

        for value in range(1, 6):
            stars.append(ft.IconButton(
                icon=ft.Icons.STAR_BORDER,
                icon_color=p.muted,
                icon_size=34,
                tooltip=f"{value} star{'s' if value > 1 else ''} - {self.LABELS[value]}",
                on_click=pick(value),
            ))
        comment = ft.TextField(
            hint_text="Tell us about your drive (optional)",
            multiline=True,
            min_lines=2,
            max_lines=4,
            text_size=12,
            border_radius=10,
            filled=True,
            fill_color=p.soft,
            border_color=p.border,
            color=p.text,
        )

        def submit(_event: ft.ControlEvent) -> None:
            if state["score"] <= 0:
                hint.value = "Choose 1 to 5 stars first."
                hint.color = "#B45D4A"
                if hint.page is not None:
                    hint.update()
                return
            close_dialog(self.page)
            self.on_submit(state["score"], (comment.value or "").strip())

        refresh()
        self.page.show_dialog(ft.AlertDialog(
            modal=True,
            bgcolor=p.card_bg,
            shape=ft.RoundedRectangleBorder(radius=18),
            title=ft.Text(f"Rate {name}", size=17, weight=ft.FontWeight.BOLD, color=p.text),
            content=ft.Container(
                width=max(196, min(400, int(self.page.width or 1280) - 144)),
                content=ft.Column(
                    tight=True,
                    spacing=10,
                    horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                    controls=[
                        ft.Text(
                            f"Current rating: {self.current_rating:.1f} / 5",
                            size=11,
                            color=p.muted,
                        ),
                        ft.Row(
                            spacing=0,
                            alignment=ft.MainAxisAlignment.CENTER,
                            controls=stars,
                        ),
                        ft.Container(content=hint, alignment=ft.Alignment(0, 0)),
                        comment,
                    ],
                ),
            ),
            actions=[
                ft.TextButton("Cancel", on_click=lambda _event: close_dialog(self.page)),
                ft.FilledButton(
                    "Submit rating",
                    on_click=submit,
                    style=ft.ButtonStyle(bgcolor=p.accent, color=p.on_accent),
                ),
            ],
        ))


def payment_account_label(payload: dict[str, Any]) -> str:
    """Short text naming where the money comes from, for a confirmation."""
    if payload.get("method") == "cash":
        return "Cash at the rental desk"
    if payload.get("method") == "card":
        number = str(payload.get("card_number") or "")
        return f"Card ending in {number[-4:]}" if number else "Card"
    phone = str(payload.get("gcash_phone") or "")
    return f"GCash {phone}" if phone else "GCash"


def confirm_payment(
    page: ft.Page,
    *,
    amount_text: str,
    account_text: str,
    colors: dict[str, str],
    on_confirm: Callable[[], None],
) -> None:
    """Ask the customer to confirm a payment before it is sent.

    Opens on top of the payment form. "Go back" closes only this question;
    "Confirm payment" closes it and then runs ``on_confirm``.
    """
    confirm_button = ft.FilledButton(
        "Confirm payment",
        style=ft.ButtonStyle(bgcolor=colors["accent"], color=colors["on_accent"]),
    )

    def confirm(_event: ft.ControlEvent) -> None:
        # Stop a double click from paying twice.
        confirm_button.disabled = True
        confirm_button.update()
        close_dialog(page)
        on_confirm()

    confirm_button.on_click = confirm

    def detail(label: str, value: str, bold: bool = False) -> ft.Row:
        return ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            controls=[
                ft.Text(label, size=11, color=colors["muted"]),
                ft.Text(
                    value,
                    size=15 if bold else 12,
                    weight=ft.FontWeight.BOLD if bold else ft.FontWeight.W_500,
                    color=colors["text"],
                ),
            ],
        )

    page.show_dialog(ft.AlertDialog(
        modal=True,
        bgcolor=colors["card"],
        shape=ft.RoundedRectangleBorder(radius=18),
        title=ft.Text("Confirm payment", weight=ft.FontWeight.BOLD, color=colors["text"]),
        content=ft.Container(
            width=360,
            content=ft.Column(
                tight=True,
                spacing=10,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                controls=[
                    ft.Text(
                        "Please check the details below. Once confirmed, the payment cannot be undone here.",
                        size=11,
                        color=colors["muted"],
                    ),
                    detail("Amount", amount_text, bold=True),
                    detail("Pay with", account_text),
                ],
            ),
        ),
        actions=[
            ft.TextButton("Go back", on_click=lambda _e: close_dialog(page)),
            confirm_button,
        ],
    ))

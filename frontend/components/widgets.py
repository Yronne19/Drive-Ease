"""Reusable UI pieces for the browse-cars screen.

These widgets follow the organized browse-cars style: small, focused controls
that receive the active ``Palette`` and a callback, and never fetch data.
"""

from __future__ import annotations

from typing import Any, Callable

import flet as ft

from assets.styles import Palette
from components.state import BrowseFilters, Paginator

CATEGORY_ICONS: dict[str, Any] = {
    "Sedan": ft.Icons.DIRECTIONS_CAR,
    "Hatchback": ft.Icons.DIRECTIONS_CAR,
    "SUV": ft.Icons.DIRECTIONS_CAR_FILLED,
    "Van": ft.Icons.AIRPORT_SHUTTLE,
    "Pickup": ft.Icons.LOCAL_SHIPPING,
    "Luxury": ft.Icons.DIRECTIONS_CAR_FILLED,
    "Economy": ft.Icons.DIRECTIONS_CAR,
    "Comfort": ft.Icons.DIRECTIONS_CAR,
    "Sports": ft.Icons.SPORTS_SCORE,
    "Electric": ft.Icons.ELECTRIC_CAR,
    "Convertible": ft.Icons.WB_SUNNY,
}

HEART = "#D64545"
STAR = "#F0A51B"


def category_icon(category: str) -> Any:
    return CATEGORY_ICONS.get(category, ft.Icons.DIRECTIONS_CAR)


def chip(
    palette: Palette,
    label: str,
    selected: bool,
    on_click: Callable[[], None],
    icon: Any = None,
    outlined: bool = False,
    icon_color: str | None = None,
) -> ft.Container:
    """Filter chip: solid green when selected, soft or outlined when off."""
    foreground = palette.on_primary if selected else palette.primary
    parts: list[ft.Control] = []
    if icon is not None:
        parts.append(ft.Icon(
            icon,
            size=15,
            color=foreground if selected else (icon_color or palette.primary),
        ))
    parts.append(ft.Text(
        label,
        size=11,
        color=foreground,
        weight=ft.FontWeight.W_600,
    ))
    selected_bg = palette.primary
    idle_bg = palette.card_bg if outlined else palette.soft
    return ft.Container(
        content=ft.Row(parts, spacing=6, tight=True),
        bgcolor=selected_bg if selected else idle_bg,
        border=None if (selected or not outlined) else ft.Border.all(1, palette.border),
        border_radius=20,
        padding=ft.Padding.symmetric(horizontal=14, vertical=8),
        ink=True,
        on_click=lambda _event: on_click(),
    )


def car_categories(car: dict[str, Any]) -> list[str]:
    """Return every category of a car, with a fallback for older records."""
    categories = car.get("categories")
    if isinstance(categories, list) and categories:
        return [str(item) for item in categories if str(item).strip()]
    category = str(car.get("category", "")).strip()
    return [category] if category else []


def category_tag(palette: Palette, label: str) -> ft.Container:
    return ft.Container(
        content=ft.Text(
            label,
            size=11,
            color=palette.primary,
            weight=ft.FontWeight.W_600,
        ),
        bgcolor=palette.soft,
        border_radius=16,
        padding=ft.Padding.symmetric(horizontal=10, vertical=5),
    )


def car_status(car: dict[str, Any]) -> str:
    """Return available, rented, maintenance or unavailable for a car."""
    status = str(car.get("status") or "").strip().lower()
    if status in {"available", "rented", "maintenance", "unavailable"}:
        return status
    return "available" if bool(car.get("is_available", True)) else "unavailable"


def car_available_units(car: dict[str, Any]) -> int:
    """Units a customer can book now."""
    raw = car.get("available_units")
    if raw is not None:
        try:
            return max(0, int(raw))
        except (TypeError, ValueError):
            pass
    quantity = int(car.get("quantity") or 1)
    return quantity if bool(car.get("is_available", True)) else 0


def car_quantity_label(car: dict[str, Any]) -> str:
    """Example: 3/4."""
    return f"{car_available_units(car)}/{int(car.get('quantity') or 1)}"


def status_badge(palette: Palette, status: Any) -> ft.Container:
    if isinstance(status, bool):
        status = "available" if status else "unavailable"
    key = str(status or "").strip().lower()
    styles = {
        "available": (palette.soft, palette.primary, "Available"),
        "rented": ("#E8EEF8", "#416AA4", "Rented"),
        "maintenance": ("#FFF1D7", "#9B6A10", "Maintenance"),
        "unavailable": ("#FCE8E4", "#B45D4A", "Unavailable"),
    }
    background, foreground, label = styles.get(key, styles["unavailable"])
    return ft.Container(
        content=ft.Row(
            [
                ft.Container(width=7, height=7, border_radius=4, bgcolor=foreground),
                ft.Text(
                    label,
                    size=11,
                    color=foreground,
                    weight=ft.FontWeight.W_600,
                ),
            ],
            spacing=5,
            tight=True,
        ),
        bgcolor=background,
        border_radius=14,
        padding=ft.Padding.symmetric(horizontal=10, vertical=5),
    )


class CategoryBar:
    """Category chips such as Sedan, SUV and Van."""

    def __init__(
        self,
        palette: Palette,
        state: BrowseFilters,
        on_change: Callable[[], None],
    ) -> None:
        self.palette = palette
        self.state = state
        self.on_change = on_change

    def _pick(self, category: str) -> None:
        self.state.category = category
        self.on_change()

    def build(self) -> ft.Column:
        p = self.palette
        row = ft.Row(
            wrap=True,
            spacing=8,
            run_spacing=8,
            controls=[
                chip(
                    p,
                    category,
                    category == self.state.category,
                    lambda value=category: self._pick(value),
                    None if category == "All" else category_icon(category),
                )
                for category in BrowseFilters.CATEGORIES
            ],
        )
        return ft.Column(
            spacing=8,
            controls=[
                ft.Text("Categories", size=14, weight=ft.FontWeight.BOLD, color=p.text),
                row,
            ],
        )


class AdvancedFilters:
    """'More filters' toggle with transmission, seats, price and availability."""

    def __init__(
        self,
        palette: Palette,
        state: BrowseFilters,
        on_change: Callable[[], None],
        on_reset: Callable[[], None],
    ) -> None:
        self.palette = palette
        self.state = state
        self.on_change = on_change
        self.on_reset = on_reset

    def _toggle(self) -> None:
        self.state.advanced_open = not self.state.advanced_open
        self.on_change()

    def _set(self, attr: str, value: Any) -> None:
        setattr(self.state, attr, value)
        self.on_change()

    def _group(self, title: str, attr: str, options: list[str]) -> ft.Column:
        p = self.palette
        current = getattr(self.state, attr)
        return ft.Column(
            spacing=6,
            controls=[
                ft.Text(title, size=11, color=p.muted, weight=ft.FontWeight.W_600),
                ft.Row(
                    wrap=True,
                    spacing=8,
                    run_spacing=8,
                    controls=[
                        chip(
                            p,
                            option,
                            option == current,
                            lambda value=option: self._set(attr, value),
                            outlined=True,
                        )
                        for option in options
                    ],
                ),
            ],
        )

    def build(self) -> ft.Column:
        p = self.palette
        f = self.state
        count = f.advanced_count()
        label = f"More filters ({count})" if count else "More filters"
        top: list[ft.Control] = [
            chip(
                p,
                label,
                f.advanced_open,
                self._toggle,
                ft.Icons.TUNE,
                outlined=True,
            )
        ]
        if not f.is_default():
            top.append(
                ft.Container(
                    content=ft.Row(
                        [
                            ft.Icon(ft.Icons.RESTART_ALT, size=15, color=p.primary),
                            ft.Text("Reset filters", size=11, color=p.primary,
                                    weight=ft.FontWeight.W_600),
                        ],
                        spacing=4,
                        tight=True,
                    ),
                    padding=ft.Padding.symmetric(horizontal=6, vertical=4),
                    border_radius=8,
                    ink=True,
                    on_click=lambda _event: self.on_reset(),
                )
            )
        controls: list[ft.Control] = [ft.Row(top, spacing=8)]
        if f.advanced_open:
            availability = chip(
                p,
                "Available only",
                f.available_only,
                lambda: self._set("available_only", not f.available_only),
                ft.Icons.CHECK_CIRCLE_OUTLINE,
                outlined=True,
            )
            controls.append(
                ft.Container(
                    padding=16,
                    bgcolor=p.card_bg,
                    border=ft.Border.all(1, p.border),
                    border_radius=14,
                    content=ft.ResponsiveRow(
                        spacing=16,
                        run_spacing=14,
                        controls=[
                            ft.Container(
                                col={"xs": 12, "sm": 6, "lg": 3},
                                content=self._group(
                                    "Transmission", "transmission",
                                    BrowseFilters.TRANSMISSIONS,
                                ),
                            ),
                            ft.Container(
                                col={"xs": 12, "sm": 6, "lg": 3},
                                content=self._group(
                                    "Seats", "seats", list(BrowseFilters.SEATS),
                                ),
                            ),
                            ft.Container(
                                col={"xs": 12, "sm": 8, "lg": 4},
                                content=self._group(
                                    "Daily price", "price", list(BrowseFilters.PRICES),
                                ),
                            ),
                            ft.Container(
                                col={"xs": 12, "sm": 4, "lg": 2},
                                content=ft.Column(
                                    spacing=6,
                                    controls=[
                                        ft.Text("Availability", size=11, color=p.muted,
                                                weight=ft.FontWeight.W_600),
                                        availability,
                                    ],
                                ),
                            ),
                        ],
                    ),
                )
            )
        return ft.Column(spacing=8, controls=controls)


class Toolbar:
    """Result count, favorites filter and sort chips."""

    def __init__(
        self,
        palette: Palette,
        state: BrowseFilters,
        on_change: Callable[[], None],
    ) -> None:
        self.palette = palette
        self.state = state
        self.on_change = on_change

    def _set(self, attr: str, value: Any) -> None:
        setattr(self.state, attr, value)
        self.on_change()

    def build(self, result_count: int) -> ft.Row:
        p = self.palette
        f = self.state
        right: list[ft.Control] = [
            chip(
                p,
                "Favorites only",
                f.favorites_only,
                lambda: self._set("favorites_only", not f.favorites_only),
                ft.Icons.FAVORITE if f.favorites_only else ft.Icons.FAVORITE_BORDER,
                outlined=True,
                icon_color=HEART,
            ),
            ft.Text("Sort by", size=11, color=p.muted),
        ]
        def toggle_sort(option: str) -> None:
            f.toggle_sort(option)
            self.on_change()

        right.extend(
            chip(
                p,
                option,
                option in f.sorts,
                lambda value=option: toggle_sort(value),
            )
            for option in BrowseFilters.SORT_OPTIONS
        )
        return ft.Row(
            wrap=True,
            spacing=10,
            run_spacing=8,
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Text(f.describe(result_count), size=11, color=p.muted),
                ft.Row(right, wrap=True, spacing=8, run_spacing=6),
            ],
        )


class PaginationBar:
    """Previous/next buttons and page number chips."""

    def __init__(
        self,
        palette: Palette,
        paginator: Paginator,
        on_change: Callable[[], None],
    ) -> None:
        self.palette = palette
        self.paginator = paginator
        self.on_change = on_change

    def _go(self, number: int) -> None:
        self.paginator.current = number
        self.on_change()

    def build(self, total_items: int) -> ft.Row:
        p = self.palette
        pages = self.paginator.total_pages(total_items)
        current = self.paginator.current
        row = ft.Row(
            alignment=ft.MainAxisAlignment.CENTER,
            spacing=6,
            visible=pages > 1,
            controls=[
                ft.IconButton(
                    icon=ft.Icons.CHEVRON_LEFT,
                    icon_color=p.primary,
                    disabled=current <= 1,
                    on_click=lambda _event: self._go(current - 1),
                ),
                *[
                    chip(
                        p,
                        str(number),
                        number == current,
                        lambda value=number: self._go(value),
                    )
                    for number in range(1, pages + 1)
                ],
                ft.IconButton(
                    icon=ft.Icons.CHEVRON_RIGHT,
                    icon_color=p.primary,
                    disabled=current >= pages,
                    on_click=lambda _event: self._go(current + 1),
                ),
            ],
        )
        return row


class EmptyState:
    """Message shown when no car matches the active filters."""

    def __init__(self, palette: Palette) -> None:
        self.palette = palette

    def build(self) -> ft.Container:
        p = self.palette
        return ft.Container(
            col={"xs": 12},
            padding=30,
            content=ft.Column(
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=6,
                controls=[
                    ft.Icon(ft.Icons.SEARCH_OFF, size=32, color=p.muted),
                    ft.Text(
                        "No cars match your filters",
                        size=14,
                        weight=ft.FontWeight.BOLD,
                        color=p.text,
                    ),
                    ft.Text(
                        "Try another category, date range, or search.",
                        size=11,
                        color=p.muted,
                    ),
                ],
            ),
        )

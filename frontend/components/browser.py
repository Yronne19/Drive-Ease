"""The browse-cars component: categories, filters, grid and pagination."""

from __future__ import annotations

from typing import Any, Callable

import flet as ft

from assets.styles import Palette
from components.base import Component
from components.dialogs import CarDetailsDialog
from components.state import BrowseFilters
from components.widgets import (
    AdvancedFilters,
    CategoryBar,
    EmptyState,
    PaginationBar,
    Toolbar,
)


class CarBrowser(Component):
    """Build the browse controls and grid from API-provided car records."""

    def __init__(
        self,
        palette: Palette,
        cars: list[dict[str, Any]],
        state: BrowseFilters,
        on_change: Callable[[], None],
        on_book: Callable[[dict[str, Any]], None],
        resolve_image_url: Callable[[str | None], str | None],
        format_price: Callable[[Any], str],
        page: ft.Page | None = None,
        on_reset: Callable[[], None] | None = None,
    ) -> None:
        super().__init__(palette)
        self.cars = cars
        self.state = state
        self.on_change = on_change
        self.on_book = on_book
        self.resolve_image_url = resolve_image_url
        self.format_price = format_price
        self.page = page
        self.on_reset_callback = on_reset

    # ---------- events ----------

    def _filters_changed(self) -> None:
        """Reset to the first page, then redraw with the new filters."""
        self.state.paginator.current = 1
        self.on_change()

    def _page_changed(self) -> None:
        """Keep the current page and just redraw."""
        self.on_change()

    def _reset(self) -> None:
        if self.on_reset_callback is not None:
            self.on_reset_callback()
            return
        self.state.reset()
        self.on_change()

    def _open_details(self, car: dict[str, Any]) -> None:
        if self.page is None:
            return
        CarDetailsDialog(
            self.page,
            self.palette,
            car,
            self.on_book,
            self.resolve_image_url,
            self.format_price,
        ).show()

    def _toggle_favorite(self, car: dict[str, Any]) -> None:
        self.state.toggle_favorite(car)
        self.on_change()

    # ---------- drawing ----------

    def build(self) -> ft.Column:
        # Imported here to avoid a circular import with the card module.
        from components.car_card import CarCard

        state = self.state
        filtered = state.apply(self.cars)
        visible = state.paginator.slice(filtered)

        cards = [
            CarCard(
                self.palette,
                car,
                favorite=state.is_favorite(car),
                on_open=self._open_details,
                on_favorite=self._toggle_favorite,
                resolve_image_url=self.resolve_image_url,
                format_price=self.format_price,
            ).build()
            for car in visible
        ]
        grid = ft.ResponsiveRow(
            spacing=14,
            run_spacing=14,
            controls=cards or [EmptyState(self.palette).build()],
        )

        return ft.Column(
            spacing=14,
            controls=[
                CategoryBar(self.palette, state, self._filters_changed).build(),
                AdvancedFilters(
                    self.palette,
                    state,
                    self._filters_changed,
                    self._reset,
                ).build(),
                Toolbar(self.palette, state, self._filters_changed).build(len(filtered)),
                grid,
                PaginationBar(
                    self.palette,
                    state.paginator,
                    self._page_changed,
                ).build(len(filtered)),
            ],
        )

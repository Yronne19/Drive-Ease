"""The live booking summary."""

from __future__ import annotations

from typing import Callable

import flet as ft

from assets.styles import Palette
from components.base import Component
from utils.formatters import money, plural_days
from utils.models import ReservationDraft
from utils.pricing import PriceBreakdown


class BookingSummaryCard(Component):
    """Shows the chosen car, route, dates and the price."""

    def __init__(self, palette: Palette, on_confirm: Callable[[ft.ControlEvent], None]) -> None:
        super().__init__(palette)
        self.on_confirm = on_confirm

        self.car_name = ft.Text("", size=16, weight=ft.FontWeight.BOLD, color=palette.text)
        self.car_meta = ft.Text("", size=12, color=palette.muted)
        self.rate_row = ft.Text("", size=13, color=palette.muted)
        self.base_price = ft.Text("", size=13, weight=ft.FontWeight.W_600, color=palette.text)
        self.addons_price = ft.Text("", size=13, weight=ft.FontWeight.W_600, color=palette.text)
        self.tax_price = ft.Text("", size=13, weight=ft.FontWeight.W_600, color=palette.text)
        self.total_price = ft.Text("", size=22, weight=ft.FontWeight.BOLD, color=palette.primary)
        self.route_text = ft.Text("", size=12, color=palette.text)
        self.dates_text = ft.Text("", size=12, color=palette.muted)

    def render(self, draft: ReservationDraft, breakdown: PriceBreakdown) -> None:
        """Put the current values into the summary texts."""
        vehicle = draft.vehicle
        self.car_name.value = vehicle.name
        self.car_meta.value = vehicle.meta
        self.rate_row.value = f"{money(vehicle.price)} x {plural_days(breakdown.days)}"
        self.base_price.value = money(breakdown.base)
        self.addons_price.value = money(breakdown.addons)
        self.tax_price.value = money(breakdown.taxes)
        self.total_price.value = money(breakdown.total)
        self.route_text.value = draft.route
        self.dates_text.value = draft.dates

    def _vehicle_block(self) -> ft.Container:
        p = self.palette
        return ft.Container(
            padding=16,
            bgcolor=p.summary_bg,
            border_radius=14,
            content=ft.Row(
                spacing=14,
                controls=[
                    ft.Container(
                        width=52,
                        height=52,
                        bgcolor=p.card_bg,
                        border_radius=12,
                        alignment=ft.Alignment(0, 0),
                        content=ft.Icon(ft.Icons.DIRECTIONS_CAR_FILLED, color=p.primary, size=30),
                    ),
                    ft.Column(spacing=3, expand=True, controls=[self.car_name, self.car_meta]),
                ],
            ),
        )

    def _info_line(self, icon: str, text_control: ft.Text) -> ft.Row:
        return ft.Row(
            spacing=8,
            controls=[
                ft.Icon(icon, size=16, color=self.palette.primary),
                ft.Container(expand=True, content=text_control),
            ],
        )

    def _price_row(self, label: str, value: ft.Text) -> ft.Row:
        return ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            controls=[ft.Text(label, size=13, color=self.palette.muted), value],
        )

    def build(self) -> ft.Container:
        p = self.palette
        return ft.Container(
            expand=1,
            padding=24,
            bgcolor=p.card_bg,
            border_radius=18,
            content=ft.Column(
                spacing=18,
                controls=[
                    ft.Text("Reservation Summary", size=18, weight=ft.FontWeight.BOLD, color=p.text),
                    self._vehicle_block(),
                    ft.Column(
                        spacing=6,
                        controls=[
                            self._info_line(ft.Icons.ROUTE, self.route_text),
                            self._info_line(ft.Icons.DATE_RANGE, self.dates_text),
                        ],
                    ),
                    ft.Divider(height=1, color=p.border),
                    ft.Column(
                        spacing=10,
                        controls=[
                            self._price_row("Rental price", self.base_price),
                            self._price_row("Optional extras", self.addons_price),
                            self._price_row("Taxes & fees (12%)", self.tax_price),
                        ],
                    ),
                    ft.Divider(height=1, color=p.border),
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Text("Total Amount", size=15, weight=ft.FontWeight.BOLD, color=p.text),
                            self.total_price,
                        ],
                    ),
                    ft.FilledButton(
                        "Confirm Reservation",
                        icon=ft.Icons.LOCK_OUTLINE,
                        width=float("inf"),
                        height=48,
                        on_click=self.on_confirm,
                        style=ft.ButtonStyle(
                            bgcolor=p.primary,
                            color=p.on_primary,
                            shape=ft.RoundedRectangleBorder(radius=12),
                        ),
                    ),
                    ft.Text(
                        "Free cancellation up to 24 hours before pick-up.",
                        size=11,
                        color=p.muted,
                        text_align=ft.TextAlign.CENTER,
                    ),
                ],
            ),
        )

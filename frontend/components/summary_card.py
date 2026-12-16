"""Live booking summary for the create-reservation page."""

from __future__ import annotations

from typing import Callable

import flet as ft

from assets.styles import Palette
from components.base import Component
from utils.formatters import money, plural_days
from utils.models import ReservationDraft
from utils.pricing import PriceBreakdown


class BookingSummaryCard(Component):
    """Shows the selected vehicle, schedule and calculated total."""

    def __init__(self, palette: Palette, on_confirm: Callable[[ft.ControlEvent], None]) -> None:
        super().__init__(palette)
        self.on_confirm = on_confirm
        self.car_name = ft.Text("", size=14, weight=ft.FontWeight.BOLD, color=palette.text)
        self.car_meta = ft.Text("", size=10, color=palette.muted)
        self.rate_row = ft.Text("", size=11, color=palette.muted)
        self.base_price = ft.Text("", size=11, color=palette.text)
        self.addons_price = ft.Text("", size=11, color=palette.text)
        self.tax_price = ft.Text("", size=11, color=palette.text)
        self.total_price = ft.Text("", size=21, weight=ft.FontWeight.BOLD, color=palette.text)
        self.route_text = ft.Text("", size=10, color=palette.text)
        self.dates_text = ft.Text("", size=11, weight=ft.FontWeight.W_600, color=palette.text)
        self.schedule_meta = ft.Text("", size=10, color=palette.muted)

    def render(self, draft: ReservationDraft, breakdown: PriceBreakdown) -> None:
        vehicle = draft.vehicle
        self.car_name.value = vehicle.name
        self.car_meta.value = vehicle.meta
        units = f"{draft.quantity} unit(s) × " if int(draft.quantity or 1) > 1 else ""
        self.rate_row.value = (
            f"{units}{money(vehicle.price)} × {plural_days(breakdown.days)} · {draft.route}"
        )
        self.base_price.value = money(breakdown.base)
        self.addons_price.value = money(breakdown.addons)
        self.tax_price.value = money(breakdown.taxes)
        self.total_price.value = money(breakdown.total)
        self.route_text.value = draft.route
        self.dates_text.value = f"{draft.pickup_date} – {draft.dropoff_date}"
        self.schedule_meta.value = f"{plural_days(breakdown.days)} · {draft.route}"

    def _vehicle_block(self) -> ft.Container:
        p = self.palette
        return ft.Container(
            padding=12,
            bgcolor=p.summary_bg,
            border_radius=8,
            content=ft.Row(
                spacing=10,
                controls=[
                    ft.Container(
                        width=42,
                        height=42,
                        bgcolor=p.card_bg,
                        border_radius=8,
                        alignment=ft.Alignment(0, 0),
                        content=ft.Icon(ft.Icons.DIRECTIONS_CAR_FILLED, color=p.primary, size=24),
                    ),
                    ft.Column(spacing=2, expand=True, controls=[self.car_name, self.car_meta]),
                ],
            ),
        )

    def _price_row(self, label: str, value: ft.Text) -> ft.Row:
        return ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            controls=[ft.Text(label, size=11, color=self.palette.muted), value],
        )

    def build(self) -> ft.Container:
        p = self.palette
        return ft.Container(
            padding=18,
            bgcolor=p.card_bg,
            border_radius=12,
            content=ft.Column(
                spacing=13,
                controls=[
                    ft.Text("Booking summary", size=17, weight=ft.FontWeight.BOLD, color=p.text),
                    self._vehicle_block(),
                    self.rate_row,
                    ft.Column(
                        spacing=3,
                        controls=[
                            self.dates_text,
                            self.schedule_meta,
                        ],
                    ),
                    ft.Divider(height=1, color=p.border),
                    self._price_row("Vehicle rental", self.base_price),
                    self._price_row("Selected add-ons", self.addons_price),
                    self._price_row("VAT (12%)", self.tax_price),
                    ft.Divider(height=1, color=p.border),
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Text("Total amount", size=12, weight=ft.FontWeight.BOLD, color=p.text),
                            self.total_price,
                        ],
                    ),
                    ft.Text(
                        "Standard refundable security deposit: ₱5,000.00 (collected at vehicle handover).",
                        size=9,
                        color=p.muted,
                    ),
                    ft.FilledButton(
                        "Confirm reservation →",
                        expand=True,
                        height=42,
                        on_click=self.on_confirm,
                        style=ft.ButtonStyle(
                            bgcolor=p.accent,
                            color=p.on_accent,
                            shape=ft.RoundedRectangleBorder(radius=8),
                        ),
                    ),
                ],
            ),
        )

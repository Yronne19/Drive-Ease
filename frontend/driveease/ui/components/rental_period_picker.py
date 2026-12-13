from datetime import date, datetime, timedelta

import flet as ft

from driveease.core.compat import Compat, Icons
from driveease.core.formatting import fmt_date
from driveease.core.theme import Theme
from driveease.models.rental_period import RentalPeriod
from driveease.ui.component import Component


class RentalPeriodPicker(Component):
    """Pickup and return date buttons that open Flet date pickers."""

    def __init__(self, page, period: RentalPeriod, on_change):
        self.page = page
        self.period = period
        self.on_change = on_change          # callback()
        self.holder = ft.Container()

    # --- events ---
    def _open_picker(self, which):
        today = date.today()
        if which == "pickup":
            first, value = today, self.period.pickup or today
        else:
            first = self.period.pickup + timedelta(days=1)
            value = self.period.dropoff or first
        picker = ft.DatePicker(
            first_date=datetime.combine(first, datetime.min.time()),
            last_date=datetime.combine(today + timedelta(days=365), datetime.min.time()),
            value=datetime.combine(value, datetime.min.time()),
            on_change=lambda e: self._picked(which, Compat.to_date(e.control.value)),
        )
        Compat.pick_date(self.page, picker)

    def _picked(self, which, picked):
        if picked is None:
            return
        if which == "pickup":
            self.period.pickup = picked
            if self.period.dropoff is None or self.period.dropoff <= picked:
                self.period.dropoff = picked + timedelta(days=1)
        else:
            self.period.dropoff = picked
        self.on_change()

    def _clear(self, e):
        self.period.clear()
        self.on_change()

    # --- drawing ---
    def _date_box(self, title, value, on_click, enabled=True, hint="Select date"):
        return ft.Container(
            width=220,
            border=Theme.outline(Theme.PRIMARY if value else Theme.BORDER),
            border_radius=12, padding=Theme.pad(14, 10),
            bgcolor=Theme.SURFACE if enabled else Theme.BG,
            ink=enabled, on_click=on_click if enabled else None,
            content=ft.Row([
                ft.Icon(Icons.CALENDAR_MONTH,
                        color=Theme.PRIMARY if enabled else Theme.MUTED, size=20),
                ft.Column([Theme.muted(title, 11),
                           Theme.text(fmt_date(value) if value else hint, 14,
                                      Theme.TEXT if enabled else Theme.MUTED)], spacing=0),
            ], spacing=10),
        )

    def refresh(self):
        p = self.period
        parts = [
            self._date_box("Pickup date", p.pickup, lambda e: self._open_picker("pickup")),
            ft.Icon(Icons.ARROW_FORWARD, color=Theme.MUTED, size=18),
            self._date_box("Return date", p.dropoff, lambda e: self._open_picker("return"),
                           enabled=p.pickup is not None, hint="Pick up date first"),
            ft.Column([Theme.text("Rental period", 13), Theme.muted(p.label, 12)],
                      spacing=2, expand=True),
        ]
        if p.is_set:
            parts.append(Theme.link("Clear dates", self._clear, Icons.CLOSE))
        self.holder.content = Theme.card(
            ft.Row(parts, spacing=12, vertical_alignment=ft.CrossAxisAlignment.CENTER),
            padding=16,
        )

    def build(self):
        self.refresh()
        return self.holder

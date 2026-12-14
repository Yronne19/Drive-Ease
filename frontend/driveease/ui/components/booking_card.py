import flet as ft

from driveease.core.compat import Icons
from driveease.core.formatting import fmt_date, fmt_money
from driveease.core.theme import Theme
from driveease.ui.component import Component
from driveease.ui.components.outline_button import OutlineButton
from driveease.ui.components.status_badge import StatusBadge


class BookingCard(Component):
    def __init__(self, booking, car, phase, on_cancel):
        self.booking = booking
        self.car = car              # may be None
        self.phase = phase
        self.on_cancel = on_cancel  # callback(booking)

    def build(self):
        b = self.booking
        days = f"{b.days} day" + ("" if b.days == 1 else "s")
        details = [
            Theme.text(b.car_name, 17),
            Theme.muted(f"Booking #{b.id}, {self.phase.lower()}"),
            Theme.text(f"{fmt_date(b.start)} to {fmt_date(b.end)} ({days})", 13),
        ]
        if self.car:
            details.append(Theme.muted(self.car.specs, 12))

        side = [StatusBadge(b.status).build(),
                Theme.text(fmt_money(b.total), 18, Theme.PRIMARY, ft.FontWeight.BOLD)]
        if self.phase != "Completed":
            side.append(OutlineButton("Cancel booking", icon=Icons.DELETE_OUTLINE,
                                      on_click=lambda e: self.on_cancel(b)).build())

        return Theme.card(ft.Row([
            ft.Container(content=ft.Icon(Icons.DIRECTIONS_CAR, size=40, color=Theme.PRIMARY),
                         width=110, height=96, bgcolor=Theme.MINT, border_radius=12,
                         alignment=Theme.CENTER),
            ft.Column(details, spacing=4, expand=True),
            ft.Column(side, spacing=8, horizontal_alignment=ft.CrossAxisAlignment.END),
        ], spacing=18, vertical_alignment=ft.CrossAxisAlignment.CENTER), padding=18)
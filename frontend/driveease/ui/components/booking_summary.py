import flet as ft

from driveease.core.formatting import fmt_money
from driveease.core.theme import Theme
from driveease.state.booking_filter import BookingFilter
from driveease.ui.component import Component


class BookingSummary(Component):
    def __init__(self):
        self.row = ft.Row(spacing=16)

    def refresh(self, bookings):
        phases = [BookingFilter.phase_of(b) for b in bookings]
        stats = [("Upcoming", str(phases.count("Upcoming"))),
                 ("Ongoing", str(phases.count("Ongoing"))),
                 ("Total value", fmt_money(sum(b.total for b in bookings)))]
        self.row.controls = [
            Theme.card(ft.Column([Theme.muted(label),
                                  Theme.text(value, 24, weight=ft.FontWeight.BOLD)],
                                 spacing=4), expand=True)
            for label, value in stats
        ]

    def build(self):
        return self.row
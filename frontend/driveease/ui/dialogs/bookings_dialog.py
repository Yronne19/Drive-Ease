import flet as ft

from driveease.core.compat import Icons
from driveease.core.formatting import fmt_date, fmt_money
from driveease.core.theme import Theme
from driveease.services.booking_service import BookingService
from driveease.ui.components.status_badge import StatusBadge
from driveease.ui.dialogs.dialog import Dialog


class BookingsDialog(Dialog):
    width = 700

    def __init__(self, page, booking_service: BookingService, on_cancel):
        super().__init__(page)
        self.service = booking_service
        self.on_cancel = on_cancel        # callback(booking)
        self.list = ft.Column(spacing=10, scroll=ft.ScrollMode.AUTO, height=400)

    def title(self):
        return "My bookings"

    def refresh(self):
        bookings = self.service.my_bookings()
        if not bookings:
            self.list.controls = [Theme.muted("No bookings yet. Pick dates and book a car "
                                              "from its details page.", 14)]
            return
        self.list.controls = [
            Theme.card(ft.Row([
                ft.Icon(Icons.DIRECTIONS_CAR, color=Theme.PRIMARY),
                ft.Column([Theme.text(f"#{b.id} · {b.car_name}", 14),
                           Theme.muted(f"{fmt_date(b.start)} to {fmt_date(b.end)} · {b.days} days", 12)],
                          spacing=2, expand=True),
                StatusBadge(b.status).build(),
                Theme.text(fmt_money(b.total), 15, Theme.PRIMARY, ft.FontWeight.BOLD),
                Theme.link("Cancel", lambda e, b=b: self.on_cancel(b),
                           Icons.DELETE_OUTLINE, color=Theme.HEART),
            ], spacing=12, vertical_alignment=ft.CrossAxisAlignment.CENTER), padding=14)
            for b in bookings
        ]

    def body(self):
        self.refresh()
        return self.list

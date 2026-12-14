import flet as ft

from driveease.pages.connected_browse_page import ConnectedBrowsePage
from driveease.pages.my_bookings_page import MyBookingsPage


class Navigator:
    """Switches pages. Both pages share one BookingService, so bookings stay in sync."""

    def __init__(self, page: ft.Page):
        self.page = page
        self.browse = ConnectedBrowsePage(page, self)
        self.my_bookings = MyBookingsPage(page, self, self.browse.bookings,
                                          self.browse.cars)

    def show_browse(self):
        self.browse.rebuild()

    def show_bookings(self):
        self.my_bookings.rebuild()
import flet as ft

from driveease.core.compat import Compat
from driveease.core.theme import Theme
from driveease.pages.browse_cars_page import BrowseCarsPage


class DriveEaseApp:
    TITLE = "DriveEase | Car Rentals"
    SIZE = (1320, 860)
    MIN_SIZE = (1000, 660)

    def __init__(self, page: ft.Page):
        self.page = page
        self._setup_window()
        page.add(BrowseCarsPage(page).build())

    def _setup_window(self):
        p = self.page
        p.title = self.TITLE
        p.padding = 0
        Theme.apply_to_page(p)
        Compat.set_window(p, self.SIZE, self.MIN_SIZE)

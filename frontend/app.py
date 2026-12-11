"""DriveEase frontend application."""

from __future__ import annotations

import flet as ft

from assets.styles import AppTheme
from pages.reservation_page import ReservationPage


class DriveEaseApp:
    """Starts the app and holds the shared theme."""

    def __init__(self) -> None:
        self.theme = AppTheme()

    def start(self, page: ft.Page) -> None:
        """Set up the main window."""
        ReservationPage(page, self.theme).mount()

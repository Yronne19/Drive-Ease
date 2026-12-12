"""DriveEase frontend application."""

from __future__ import annotations

import flet as ft

from assets.styles import AppTheme
from pages.landing_page import LandingPage
from pages.login_page import LoginPage
from pages.reservation_page import ReservationPage


class DriveEaseApp:
    """Starts the app, holds the shared theme and switches between pages."""

    def __init__(self) -> None:
        self.theme = AppTheme()
        self.page: ft.Page | None = None
        self.landing: LandingPage | None = None

    def start(self, page: ft.Page) -> None:
        """Set up the main window and show the landing page."""
        self.page = page
        self.show_landing()

    def _prepare_page(self, title: str) -> ft.Page:
        """Clear the window and apply the active theme."""
        page = self.page
        page.title = title
        page.padding = 0
        page.on_resize = None
        self.theme.apply(page)
        page.controls.clear()
        return page

    def show_landing(self) -> None:
        """Draw the landing screen and start its animation."""
        page = self._prepare_page(LandingPage.TITLE)
        self.landing = LandingPage(
            page,
            on_open_app=self.show_reservation,
            on_login=self.show_login,
            theme=self.theme,
        )
        page.on_resize = self.landing._handle_resize
        page.add(self.landing.build())
        page.update()
        self.landing.animate_in(reset_scroll=True)

    def show_login(self) -> None:
        """Draw the login screen."""
        page = self._prepare_page(LoginPage.TITLE)
        LoginPage(
            page,
            on_logged_in=self.show_reservation,
            on_home=self.show_landing,
            theme=self.theme,
        ).mount()

    def show_reservation(self) -> None:
        """Draw the reservation screen."""
        page = self._prepare_page(ReservationPage.TITLE)
        ReservationPage(page, self.theme, on_home=self.show_landing).mount()

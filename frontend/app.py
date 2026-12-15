"""DriveEase frontend application."""

from __future__ import annotations

import asyncio

import flet as ft

from assets.styles import AppTheme
from pages.admin_dashboard_page import AdminDashboard
from pages.staff_dashboard_page import StaffDashboard
from pages.user_dashboard_page import UserDashboard
from pages.landing_page import LandingPage
from pages.login_page import LoginPage
from pages.register_page import RegisterPage
from services.api_client import ApiClient


async def _center_window(page: ft.Page) -> None:
    """Wait for the OS window to exist, then center it on the screen."""
    await asyncio.sleep(0.2)
    await page.window.center()


class DriveEaseApp:
    """Starts the app, holds the shared theme and switches between pages."""

    def __init__(self) -> None:
        self.theme = AppTheme()
        self.page: ft.Page | None = None
        self.landing: LandingPage | None = None
        self.dashboard: UserDashboard | None = None
        self.admin_dashboard: AdminDashboard | None = None
        self.staff_dashboard: StaffDashboard | None = None
        self.api = ApiClient()
        self.current_user: dict | None = None

    def start(self, page: ft.Page) -> None:
        """Set up the main window and show the landing page."""
        self.page = page
        window = page.window
        window.width = 1180
        window.height = 700
        window.min_width = 900
        window.min_height = 560
        page.run_task(_center_window, page)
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
            api=self.api,
            on_logged_in=self._handle_authenticated,
            on_register=self.show_register,
            on_home=self.show_landing,
            theme=self.theme,
        ).mount()

    def show_register(self) -> None:
        """Draw the customer registration screen."""
        page = self._prepare_page(RegisterPage.TITLE)
        RegisterPage(
            page,
            api=self.api,
            on_registered=self._handle_authenticated,
            on_login=self.show_login,
            on_home=self.show_landing,
            theme=self.theme,
        ).mount()

    def _handle_authenticated(self, user: dict) -> None:
        """Open the workspace that belongs to the account role."""
        self.current_user = user
        role = str(user.get("role", "customer")).lower()
        if role == "admin":
            self.show_admin_dashboard()
        elif role == "staff":
            self.show_staff_dashboard()
        else:
            self.show_dashboard()

    def _logout(self) -> None:
        self.api.logout()
        self.current_user = None
        self.show_login()

    def show_reservation(self) -> None:
        """Open the dashboard with the reservation screen selected."""
        if self.api.access_token:
            self.show_dashboard(initial_screen="reservation")
        else:
            self.show_register()

    def show_admin_dashboard(self, initial_screen: str = "overview") -> None:
        """Draw the administrator workspace."""
        page = self._prepare_page(AdminDashboard.TITLE)
        self.admin_dashboard = AdminDashboard(
            page,
            api=self.api,
            current_user=self.current_user,
            theme=self.theme,
            initial_screen=initial_screen,
            on_logout=self._logout,
        )

    def show_staff_dashboard(self, initial_screen: str = "overview") -> None:
        """Draw the staff workspace."""
        page = self._prepare_page(StaffDashboard.TITLE)
        self.staff_dashboard = StaffDashboard(
            page,
            api=self.api,
            current_user=self.current_user,
            theme=self.theme,
            initial_screen=initial_screen,
            on_logout=self._logout,
        )

    def show_dashboard(self, initial_screen: str = "overview") -> None:
        """Draw the customer dashboard and its integrated screens."""
        page = self._prepare_page(UserDashboard.TITLE)
        self.dashboard = UserDashboard(
            page,
            api=self.api,
            current_user=self.current_user,
            theme=self.theme,
            initial_screen=initial_screen,
            on_logout=self._logout,
        )
        page.update()

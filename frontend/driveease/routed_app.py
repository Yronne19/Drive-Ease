import flet as ft

from driveease.app import DriveEaseApp
from driveease.navigation.navigator import Navigator


class RoutedDriveEaseApp(DriveEaseApp):
    """Same window setup as DriveEaseApp, but with page navigation."""

    def __init__(self, page: ft.Page):
        self.page = page
        self._setup_window()
        self.navigator = Navigator(page)
        self.navigator.show_browse()
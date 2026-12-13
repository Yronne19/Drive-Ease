import flet as ft

from driveease.core.compat import Icons
from driveease.core.theme import Theme
from driveease.ui.component import Component


class Sidebar(Component):
    ITEMS = [("Dashboard", Icons.DASHBOARD), ("Browse cars", Icons.DIRECTIONS_CAR),
             ("My bookings", Icons.BOOKMARK_BORDER), ("Settings", Icons.SETTINGS)]

    def __init__(self, active, on_navigate, on_support, on_toggle_dark):
        self.active = active
        self.on_navigate = on_navigate          # callback(label)
        self.on_support = on_support            # callback()
        self.on_toggle_dark = on_toggle_dark    # callback(is_dark)
        self.booking_count = 0
        self.nav = ft.Column(spacing=4)

    def set_booking_count(self, count):
        self.booking_count = count
        self._draw_nav()

    def _nav_item(self, label, icon):
        active = label == self.active
        row = [ft.Icon(icon, color=Theme.PRIMARY if active else Theme.MUTED, size=22),
               ft.Text(label, size=15,
                       color=Theme.PRIMARY if active else Theme.TEXT_SOFT,
                       weight=ft.FontWeight.W_600 if active else ft.FontWeight.NORMAL)]
        if label == "My bookings" and self.booking_count:
            row.append(ft.Container(
                content=Theme.text(str(self.booking_count), 11, Theme.ON_PRIMARY),
                bgcolor=Theme.PRIMARY, border_radius=10, padding=Theme.pad(7, 2)))
        return ft.Container(
            content=ft.Row(row, spacing=14),
            bgcolor=Theme.MINT if active else None,
            border_radius=12, padding=Theme.pad(18, 13), ink=True,
            on_click=lambda e: self.on_navigate(label),
        )

    def _draw_nav(self):
        self.nav.controls = [self._nav_item(label, icon) for label, icon in self.ITEMS]

    def _dark_mode_switch(self):
        return ft.Container(
            bgcolor=Theme.BG, border_radius=14, padding=Theme.pad(14, 6),
            content=ft.Row(
                [ft.Icon(Icons.DARK_MODE, color=Theme.PRIMARY, size=18),
                 ft.Text("Dark mode", size=13, color=Theme.TEXT, expand=True),
                 ft.Switch(value=Theme.is_dark, active_color=Theme.PRIMARY,
                           on_change=lambda e: self.on_toggle_dark(bool(e.control.value)))],
                spacing=10, vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
        )

    def build(self):
        self._draw_nav()
        logo = ft.Row(
            [ft.Container(content=ft.Icon(Icons.DIRECTIONS_CAR, color=Theme.ON_PRIMARY, size=26),
                          width=48, height=48, bgcolor=Theme.PRIMARY, border_radius=12,
                          alignment=Theme.CENTER),
             Theme.text("DriveEase", 22, Theme.BRAND, ft.FontWeight.BOLD)],
            spacing=12,
        )
        support = ft.Container(
            bgcolor=Theme.BG, border_radius=14, padding=Theme.pad(18, 16),
            content=ft.Column(
                [Theme.text("Need a hand?", 14),
                 Theme.muted("Our team is here to help.", 12),
                 ft.Container(content=Theme.text("Contact support", 15, Theme.PRIMARY),
                              padding=Theme.pad(0, 4),
                              on_click=lambda e: self.on_support())],
                spacing=4,
            ),
        )
        return ft.Container(
            width=270, bgcolor=Theme.SURFACE,
            padding=ft.Padding(left=26, top=28, right=26, bottom=24),
            content=ft.Column(
                [logo, ft.Container(height=20), self.nav, ft.Container(expand=True),
                 self._dark_mode_switch(), support],
                spacing=10, expand=True,
            ),
        )

import flet as ft

from driveease.core.theme import Theme
from driveease.ui.component import Component
from driveease.ui.components.search_bar import SearchBar


class Header(Component):
    def __init__(self, title, subtitle, search_bar: SearchBar, initials="JD"):
        self.title = title
        self.subtitle = subtitle
        self.search_bar = search_bar
        self.initials = initials

    def build(self):
        avatar = ft.Container(
            content=Theme.text(self.initials, 13, Theme.PRIMARY, ft.FontWeight.BOLD),
            width=46, height=46, bgcolor=Theme.MINT, border_radius=23,
            alignment=Theme.CENTER,
        )
        return ft.Column([
            ft.Row(
                [ft.Column([Theme.text(self.title, 30, weight=ft.FontWeight.BOLD),
                            Theme.muted(self.subtitle, 14)], spacing=2),
                 ft.Row([self.search_bar.build(), avatar], spacing=16)],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.START,
            ),
            ft.Row([self.search_bar.suggestions], alignment=ft.MainAxisAlignment.END),
        ], spacing=8)

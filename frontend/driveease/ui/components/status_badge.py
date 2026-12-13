import flet as ft

from driveease.core.theme import Theme
from driveease.ui.component import Component


class StatusBadge(Component):
    def __init__(self, status):
        self.status = status

    def build(self):
        bg, fg = Theme.STATUS_STYLES[self.status]
        return ft.Container(
            content=ft.Row(
                [ft.Container(width=7, height=7, border_radius=4, bgcolor=fg),
                 Theme.text(self.status, 11, fg)],
                spacing=5, tight=True),
            bgcolor=bg, border_radius=14, padding=Theme.pad(10, 5),
        )

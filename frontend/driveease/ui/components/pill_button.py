import flet as ft

from driveease.core.theme import Theme
from driveease.ui.component import Component


class PillButton(Component):
    """Rounded clickable pill. Subclasses override the color methods."""

    radius = 20
    pad_h, pad_v = 16, 9
    font_size = 13

    def __init__(self, label, on_click=None, icon=None):
        self.label = label
        self.on_click = on_click
        self.icon = icon

    def background(self):
        return Theme.PRIMARY

    def foreground(self):
        return Theme.ON_PRIMARY

    def border(self):
        return None

    def icon_color(self):
        return self.foreground()

    def build(self):
        parts = [ft.Icon(self.icon, size=16, color=self.icon_color())] if self.icon else []
        parts.append(Theme.text(self.label, self.font_size, self.foreground()))
        return ft.Container(
            content=ft.Row(parts, spacing=6, tight=True),
            bgcolor=self.background(),
            border=self.border(),
            border_radius=self.radius,
            padding=Theme.pad(self.pad_h, self.pad_v),
            ink=self.on_click is not None,
            on_click=self.on_click,
        )

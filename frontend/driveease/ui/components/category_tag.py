import flet as ft

from driveease.core.theme import Theme
from driveease.ui.component import Component


class CategoryTag(Component):
    def __init__(self, text):
        self.text = text

    def build(self):
        return ft.Container(
            content=Theme.text(self.text, 12, Theme.PRIMARY),
            bgcolor=Theme.MINT, border_radius=16, padding=Theme.pad(12, 6),
        )

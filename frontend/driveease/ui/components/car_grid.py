import flet as ft

from driveease.core.compat import Icons
from driveease.core.theme import Theme
from driveease.ui.component import Component


class CarGrid(Component):
    def __init__(self):
        self.grid = ft.ResponsiveRow(spacing=20, run_spacing=20)
        self.empty = ft.Container(
            visible=False, padding=Theme.pad(0, 40),
            content=ft.Column(
                [ft.Icon(Icons.SEARCH_OFF, color=Theme.MUTED, size=40),
                 Theme.text("No cars match your filters", 17),
                 Theme.muted("Try other dates, another category, or reset your filters.", 14)],
                spacing=6,
            ),
        )

    def show(self, cards):
        self.grid.controls = [card.build() for card in cards]
        self.grid.visible = bool(cards)
        self.empty.visible = not cards

    def build(self):
        return ft.Column([self.grid, self.empty])

import flet as ft

from driveease.core.compat import Icons
from driveease.core.theme import Theme
from driveease.state.recently_viewed import RecentlyViewed
from driveease.ui.component import Component
from driveease.ui.components.chip import Chip


class RecentlyViewedBar(Component):
    def __init__(self, recent: RecentlyViewed, on_open):
        self.recent = recent
        self.on_open = on_open
        self.row = ft.Row(spacing=8, wrap=True, visible=False)

    def refresh(self):
        cars = self.recent.cars
        self.row.visible = bool(cars)
        self.row.controls = [ft.Icon(Icons.HISTORY, color=Theme.MUTED, size=18),
                             Theme.muted("Recently viewed:")] + [
            Chip(c.name, outlined=True, on_click=lambda e, c=c: self.on_open(c)).build()
            for c in cars
        ]

    def build(self):
        self.refresh()
        return self.row

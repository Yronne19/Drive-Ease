import flet as ft

from driveease.core.theme import Theme
from driveease.services.car_repository import CarRepository
from driveease.state.car_filter import CarFilter
from driveease.ui.component import Component
from driveease.ui.components.chip import Chip


class CategoryBar(Component):
    def __init__(self, car_filter: CarFilter, on_change):
        self.filter = car_filter
        self.on_change = on_change
        self.row = ft.Row(wrap=True, spacing=10, run_spacing=10)

    def _pick(self, category):
        self.filter.category = category
        self.on_change()

    def refresh(self):
        self.row.controls = [
            Chip(c, selected=c == self.filter.category,
                 on_click=lambda e, c=c: self._pick(c),
                 icon=None if c == "All" else CarRepository.icon_for(c)).build()
            for c in CarRepository.CATEGORIES
        ]

    def build(self):
        self.refresh()
        return ft.Column([Theme.text("Categories", 17), self.row], spacing=10)

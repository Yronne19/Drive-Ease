import flet as ft

from driveease.core.compat import Icons
from driveease.core.theme import Theme
from driveease.state.car_filter import CarFilter
from driveease.ui.component import Component
from driveease.ui.components.chip import Chip


class Toolbar(Component):
    """Result count + favorites toggle + sort chips."""

    def __init__(self, car_filter: CarFilter, on_change):
        self.filter = car_filter
        self.on_change = on_change
        self.count_text = ft.Text("", size=14, color=Theme.MUTED)
        self.right = ft.Row(spacing=8, wrap=True)

    def _set(self, attr, value):
        setattr(self.filter, attr, value)
        self.on_change()

    def refresh(self, result_count):
        f = self.filter
        self.count_text.value = f.describe(result_count)
        self.right.controls = [
            Chip("Favorites only", selected=f.favorites_only, outlined=True,
                 icon=Icons.FAVORITE if f.favorites_only else Icons.FAVORITE_BORDER,
                 icon_color=Theme.HEART,
                 on_click=lambda e: self._set("favorites_only", not f.favorites_only)).build(),
            ft.Container(width=8),
            Theme.muted("Sort by", 14),
        ] + [Chip(s, selected=s == f.sort_by,
                  on_click=lambda e, s=s: self._set("sort_by", s)).build()
             for s in CarFilter.SORT_OPTIONS]

    def build(self):
        return ft.Row([self.count_text, self.right],
                      alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                      vertical_alignment=ft.CrossAxisAlignment.CENTER, wrap=True)

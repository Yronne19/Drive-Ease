import flet as ft

from driveease.core.compat import Icons
from driveease.core.theme import Theme
from driveease.state.paginator import Paginator
from driveease.ui.component import Component
from driveease.ui.components.chip import Chip


class PaginationBar(Component):
    def __init__(self, paginator: Paginator, on_change):
        self.paginator = paginator
        self.on_change = on_change
        self.row = ft.Row(alignment=ft.MainAxisAlignment.CENTER, spacing=6)

    def _go(self, number):
        self.paginator.current = number
        self.on_change()

    def refresh(self, total_items):
        pages = self.paginator.total_pages(total_items)
        cur = self.paginator.current
        self.row.visible = pages > 1
        prev_btn = ft.IconButton(icon=Icons.CHEVRON_LEFT, icon_color=Theme.PRIMARY,
                                 disabled=cur == 1, on_click=lambda e: self._go(cur - 1))
        next_btn = ft.IconButton(icon=Icons.CHEVRON_RIGHT, icon_color=Theme.PRIMARY,
                                 disabled=cur == pages, on_click=lambda e: self._go(cur + 1))
        numbers = [Chip(str(n), selected=n == cur,
                        on_click=lambda e, n=n: self._go(n)).build()
                   for n in range(1, pages + 1)]
        self.row.controls = [prev_btn] + numbers + [next_btn]

    def build(self):
        return self.row

import flet as ft

from driveease.core.compat import Icons
from driveease.core.theme import Theme
from driveease.state.compare_list import CompareList
from driveease.ui.component import Component
from driveease.ui.components.primary_button import PrimaryButton


class CompareBar(Component):
    """Dark bar at the bottom that appears once a car is ticked for comparison."""

    def __init__(self, compare: CompareList, on_compare, on_clear):
        self.compare = compare
        self.on_compare = on_compare
        self.on_clear = on_clear
        self.holder = ft.Container(visible=False)

    def refresh(self):
        n = len(self.compare)
        self.holder.visible = n > 0
        if not n:
            return
        names = ", ".join(c.name for c in self.compare.cars)
        hint = "Pick at least one more car" if n < 2 else f"Up to {CompareList.MAX} cars"
        self.holder.content = ft.Container(
            bgcolor=Theme.BANNER, border_radius=14, padding=Theme.pad(20, 12),
            content=ft.Row([
                ft.Icon(Icons.COMPARE_ARROWS, color="#FFFFFF"),
                ft.Column([Theme.text(f"{n} of {CompareList.MAX} selected to compare", 14, "#FFFFFF"),
                           ft.Text(f"{names} · {hint}", size=12, color=Theme.BANNER_SOFT)],
                          spacing=2, expand=True),
                Theme.link("Clear", lambda e: self.on_clear(), color="#FFFFFF"),
                PrimaryButton("Compare now", on_click=lambda e: self.on_compare(),
                              disabled=n < 2).build(),
            ], spacing=14, vertical_alignment=ft.CrossAxisAlignment.CENTER),
        )

    def build(self):
        self.refresh()
        return self.holder

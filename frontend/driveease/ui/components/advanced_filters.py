import flet as ft

from driveease.core.compat import Icons
from driveease.core.theme import Theme
from driveease.state.car_filter import CarFilter
from driveease.ui.component import Component
from driveease.ui.components.chip import Chip


class AdvancedFilters(Component):
    """'More filters' button that opens a panel with extra filter groups."""

    def __init__(self, car_filter: CarFilter, on_change, on_reset):
        self.filter = car_filter
        self.on_change = on_change
        self.on_reset = on_reset
        self.expanded = False
        self.holder = ft.Column(spacing=10)

    def _toggle(self, e):
        self.expanded = not self.expanded
        self.on_change(keep_page=True)

    def _set(self, attr, value):
        setattr(self.filter, attr, value)
        self.on_change()

    def _group(self, title, attr, options):
        current = getattr(self.filter, attr)
        return ft.Column([
            Theme.muted(title, 12),
            ft.Row([Chip(o, selected=o == current, outlined=True,
                         on_click=lambda e, o=o: self._set(attr, o)).build()
                    for o in options], wrap=True, spacing=8, run_spacing=8),
        ], spacing=6)

    def refresh(self):
        f = self.filter
        count = f.advanced_count()
        label = f"More filters ({count})" if count else "More filters"
        top = [Chip(label, selected=self.expanded, outlined=True, icon=Icons.TUNE,
                    on_click=self._toggle).build()]
        if not f.is_default():
            top.append(Theme.link("Reset filters", lambda e: self.on_reset(),
                                  Icons.RESTART_ALT))
        controls = [ft.Row(top, spacing=10)]

        if self.expanded:
            available = Chip("Available only", selected=f.available_only, outlined=True,
                             icon=Icons.CHECK_CIRCLE_OUTLINE,
                             on_click=lambda e: self._set("available_only", not f.available_only))
            controls.append(Theme.card(ft.ResponsiveRow([
                ft.Container(content=self._group("Transmission", "transmission",
                                                 CarFilter.TRANSMISSIONS),
                             col={"xs": 12, "lg": 4}),
                ft.Container(content=self._group("Fuel type", "fuel", CarFilter.FUELS),
                             col={"xs": 12, "lg": 8}),
                ft.Container(content=self._group("Seats", "seats", list(CarFilter.SEATS)),
                             col={"xs": 12, "lg": 4}),
                ft.Container(content=self._group("Daily price", "price", list(CarFilter.PRICES)),
                             col={"xs": 12, "lg": 8}),
                ft.Container(content=ft.Column([Theme.muted("Availability", 12),
                                                available.build()], spacing=6),
                             col={"xs": 12}),
            ], spacing=16, run_spacing=14), padding=18))
        self.holder.controls = controls

    def build(self):
        self.refresh()
        return self.holder

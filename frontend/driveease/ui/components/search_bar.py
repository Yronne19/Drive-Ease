import flet as ft

from driveease.core.compat import Icons
from driveease.core.theme import Theme
from driveease.ui.component import Component
from driveease.ui.components.chip import Chip


class SearchBar(Component):
    """Search field plus a row of clickable suggestions underneath the header."""

    def __init__(self, on_search):
        self.on_search = on_search          # callback(text)
        self.field = ft.TextField(
            hint_text="Search by brand, model, or category",
            prefix_icon=Icons.SEARCH, width=380, height=52, border_radius=12,
            bgcolor=Theme.SURFACE, border_color=Theme.BORDER,
            focused_border_color=Theme.PRIMARY, cursor_color=Theme.PRIMARY,
            text_size=15, content_padding=Theme.pad(14, 12),
            on_change=lambda e: self.on_search(e.control.value.strip()),
        )
        self.suggestions = ft.Row(wrap=True, spacing=8, run_spacing=8, visible=False)

    def set_text(self, text):
        self.field.value = text

    def show_suggestions(self, names):
        """names: list of car names to suggest (empty hides the row)."""
        if not names:
            self.suggestions.visible = False
            self.suggestions.controls = []
            return
        self.suggestions.visible = True
        self.suggestions.controls = [Theme.muted("Suggestions:")] + [
            Chip(n, icon=Icons.SEARCH, outlined=True,
                 on_click=lambda e, n=n: self._pick(n)).build()
            for n in names
        ]

    def _pick(self, name):
        self.set_text(name)
        self.on_search(name)

    def build(self):
        return self.field

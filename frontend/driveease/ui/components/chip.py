from driveease.core.theme import Theme
from driveease.ui.components.pill_button import PillButton


class Chip(PillButton):
    """Filter chip: mint when off, solid green when on. Can be outlined."""

    def __init__(self, label, selected=False, on_click=None, icon=None,
                 outlined=False, icon_color=None):
        super().__init__(label, on_click, icon)
        self.selected = selected
        self.outlined = outlined
        self._icon_color = icon_color

    def background(self):
        if self.selected:
            return Theme.PRIMARY
        return Theme.SURFACE if self.outlined else Theme.MINT

    def foreground(self):
        return Theme.ON_PRIMARY if self.selected else Theme.PRIMARY

    def border(self):
        return Theme.outline() if (self.outlined and not self.selected) else None

    def icon_color(self):
        return Theme.ON_PRIMARY if self.selected else (self._icon_color or Theme.PRIMARY)

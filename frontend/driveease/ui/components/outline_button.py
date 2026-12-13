from driveease.core.theme import Theme
from driveease.ui.components.pill_button import PillButton


class OutlineButton(PillButton):
    """White button with a border, for secondary actions."""

    radius = 10
    pad_h, pad_v = 16, 10

    def background(self):
        return Theme.SURFACE

    def foreground(self):
        return Theme.PRIMARY

    def border(self):
        return Theme.outline()

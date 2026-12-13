from driveease.core.theme import Theme
from driveease.ui.components.pill_button import PillButton


class PrimaryButton(PillButton):
    """Green action button. Dark when 'active', gray and unclickable when disabled."""

    radius = 10
    pad_h, pad_v = 20, 10
    font_size = 14

    def __init__(self, label, on_click=None, icon=None, active=False, disabled=False):
        super().__init__(label, None if disabled else on_click, icon)
        self.active = active
        self.disabled = disabled

    def background(self):
        if self.disabled:
            return Theme.DISABLED
        return Theme.PRIMARY_STRONG if self.active else Theme.PRIMARY

    def foreground(self):
        if self.disabled:
            return Theme.MUTED
        return "#FFFFFF" if self.active else Theme.ON_PRIMARY

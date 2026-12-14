from driveease.core.formatting import fmt_date
from driveease.core.theme import Theme
from driveease.ui.components.outline_button import OutlineButton
from driveease.ui.components.primary_button import PrimaryButton
from driveease.ui.dialogs.dialog import Dialog


class CancelBookingDialog(Dialog):
    width = 420

    def __init__(self, page, booking, on_confirm):
        super().__init__(page)
        self.booking = booking
        self.on_confirm = on_confirm  # callback(booking)

    def title(self):
        return "Cancel this booking?"

    def body(self):
        b = self.booking
        return Theme.muted(f"{b.car_name}, {fmt_date(b.start)} to {fmt_date(b.end)}. "
                           "This can't be undone.", 14)

    def actions(self):
        return [OutlineButton("Keep booking", on_click=lambda e: self.close()).build(),
                PrimaryButton("Cancel booking", on_click=lambda e: self._confirm()).build()]

    def _confirm(self):
        self.close()
        self.on_confirm(self.booking)
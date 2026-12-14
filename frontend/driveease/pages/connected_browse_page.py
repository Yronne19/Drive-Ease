from driveease.pages.browse_cars_page import BrowseCarsPage


class ConnectedBrowsePage(BrowseCarsPage):
    """BrowseCarsPage that opens the My bookings page instead of the pop-up."""

    def __init__(self, page, navigator):
        super().__init__(page)
        self.navigator = navigator

    def rebuild(self):
        # new components pick up the current theme; filters and dates are kept
        self._create_components()
        self.page.clean()
        self.page.add(self.build())

    def _on_navigate(self, label):
        if label == "My bookings":
            self.navigator.show_bookings()
        else:
            super()._on_navigate(label)
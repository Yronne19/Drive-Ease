import flet as ft

from driveease.core.compat import Compat
from driveease.core.theme import Theme
from driveease.state.booking_filter import BookingFilter
from driveease.ui.component import Component
from driveease.ui.components.booking_card import BookingCard
from driveease.ui.components.booking_summary import BookingSummary
from driveease.ui.components.header import Header
from driveease.ui.components.outline_button import OutlineButton
from driveease.ui.components.primary_button import PrimaryButton
from driveease.ui.components.search_bar import SearchBar
from driveease.ui.components.sidebar import Sidebar
from driveease.ui.dialogs.cancel_booking_dialog import CancelBookingDialog


class MyBookingsPage(Component):
    def __init__(self, page, navigator, booking_service, cars):
        self.page = page
        self.navigator = navigator
        self.service = booking_service
        self.cars = {c.name: c for c in cars}
        self.filter = BookingFilter()

    def _create_components(self):
        self.sidebar = Sidebar("My bookings", self._on_navigate, self._on_support,
                               self._on_toggle_dark)
        self.search = SearchBar(self._on_search)
        self.search.field.hint_text = "Search your bookings by car"
        self.search.set_text(self.filter.query)
        self.header = Header("My bookings", "View and manage your reservations.",
                             self.search)
        self.summary = BookingSummary()
        self.tabs = ft.Row(spacing=10, wrap=True)
        self.list = ft.Column(spacing=12)

    # ---------- events ----------
    def _on_navigate(self, label):
        if label == "Browse cars":
            self.navigator.show_browse()
        elif label != "My bookings":
            Compat.toast(self.page, f"{label} isn't part of this demo.")

    def _on_support(self):
        Compat.toast(self.page, "Support request sent. We'll reach out soon.")

    def _on_toggle_dark(self, dark):
        Theme.use(dark)
        Theme.apply_to_page(self.page)
        self.rebuild()

    def _on_search(self, text):
        self.filter.query = text
        self.refresh()

    def _on_tab(self, tab):
        self.filter.tab = tab
        self.refresh()

    def _ask_cancel(self, booking):
        CancelBookingDialog(self.page, booking, self._cancel).show()

    def _cancel(self, booking):
        self.service.cancel(booking.id)
        self.refresh()
        Compat.toast(self.page, f"Booking #{booking.id} cancelled")

    # ---------- drawing ----------
    def _empty_state(self, has_bookings):
        message = ("No bookings match this tab or search." if has_bookings else
                   "No bookings yet. Pick your dates and book a car.")
        return Theme.card(ft.Column(
            [Theme.muted(message, 14),
             PrimaryButton("Browse cars",
                           on_click=lambda e: self.navigator.show_browse()).build()],
            spacing=14, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
            padding=36, alignment=Theme.CENTER)

    def refresh(self, update=True):
        mine = self.service.my_bookings()
        shown = self.filter.apply(mine)
        self.summary.refresh(mine)
        self.tabs.controls = [
            (PrimaryButton if t == self.filter.tab else OutlineButton)(
                t, on_click=lambda e, t=t: self._on_tab(t)).build()
            for t in BookingFilter.TABS
        ]
        self.list.controls = [
            BookingCard(b, self.cars.get(b.car_name), BookingFilter.phase_of(b),
                        self._ask_cancel).build()
            for b in shown
        ] or [self._empty_state(bool(mine))]
        self.sidebar.set_booking_count(len(mine))
        if update:
            self.page.update()

    def build(self):
        content = ft.Container(
            expand=True,
            padding=ft.Padding(left=36, top=28, right=36, bottom=18),
            content=ft.Column(
                [self.header.build(), self.summary.build(), self.tabs, self.list],
                spacing=18, scroll=ft.ScrollMode.AUTO, expand=True),
        )
        self.refresh(update=False)
        return ft.Row([self.sidebar.build(), content], spacing=0, expand=True,
                      vertical_alignment=ft.CrossAxisAlignment.STRETCH)

    def rebuild(self):
        self._create_components()
        self.page.clean()
        self.page.add(self.build())
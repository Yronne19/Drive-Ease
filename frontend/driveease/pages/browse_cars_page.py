import flet as ft

from driveease.core.compat import Compat
from driveease.core.formatting import fmt_date, fmt_money
from driveease.core.theme import Theme
from driveease.models.rental_period import RentalPeriod
from driveease.services.booking_service import BookingService
from driveease.services.car_repository import CarRepository
from driveease.services.price_calculator import PriceCalculator
from driveease.state.car_filter import CarFilter
from driveease.state.compare_list import CompareList
from driveease.state.paginator import Paginator
from driveease.state.recently_viewed import RecentlyViewed
from driveease.ui.component import Component
from driveease.ui.components.advanced_filters import AdvancedFilters
from driveease.ui.components.car_card import CarCard
from driveease.ui.components.car_grid import CarGrid
from driveease.ui.components.category_bar import CategoryBar
from driveease.ui.components.compare_bar import CompareBar
from driveease.ui.components.header import Header
from driveease.ui.components.pagination_bar import PaginationBar
from driveease.ui.components.recently_viewed_bar import RecentlyViewedBar
from driveease.ui.components.rental_period_picker import RentalPeriodPicker
from driveease.ui.components.search_bar import SearchBar
from driveease.ui.components.sidebar import Sidebar
from driveease.ui.components.toolbar import Toolbar
from driveease.ui.dialogs.bookings_dialog import BookingsDialog
from driveease.ui.dialogs.car_details_dialog import CarDetailsDialog
from driveease.ui.dialogs.compare_dialog import CompareDialog


class BrowseCarsPage(Component):
    PAGE_SIZE = 6

    def __init__(self, page: ft.Page):
        self.page = page
        # services and state
        self.repo = CarRepository()
        self.prices = PriceCalculator()
        self.bookings = BookingService(self.prices)
        self.cars = self.repo.get_all()
        self.filter = CarFilter()
        self.period = RentalPeriod()
        self.compare = CompareList()
        self.recent = RecentlyViewed()
        self.paginator = Paginator(self.PAGE_SIZE)
        self.bookings_dialog = None
        self.message = ""
        self._create_components()

    def _create_components(self):
        """Create the UI pieces. Called again after a theme change so they pick up new colors."""
        self.status_text = ft.Text(self.message, size=14, color=Theme.PRIMARY)
        self.sidebar = Sidebar("Browse cars", self._on_navigate, self._on_support,
                               self._on_toggle_dark)
        self.search = SearchBar(self._on_search)
        self.search.set_text(self.filter.query)
        self.header = Header("Browse cars", "Find the perfect vehicle for your next trip.",
                             self.search)
        self.period_picker = RentalPeriodPicker(self.page, self.period, self._on_filters_changed)
        self.categories = CategoryBar(self.filter, self._on_filters_changed)
        expanded = getattr(self, "advanced", None) is not None and self.advanced.expanded
        self.advanced = AdvancedFilters(self.filter, self._on_filters_changed, self._on_reset)
        self.advanced.expanded = expanded
        self.toolbar = Toolbar(self.filter, self._on_filters_changed)
        self.recent_bar = RecentlyViewedBar(self.recent, self.open_details)
        self.grid = CarGrid()
        self.pagination = PaginationBar(self.paginator, self.refresh)
        self.compare_bar = CompareBar(self.compare, self._open_compare, self._clear_compare)

    # ---------- helpers ----------
    def status_of(self, car):
        return self.bookings.status_for(car, self.period)

    def _suggestions(self):
        q = self.filter.query.lower()
        if not q:
            return []
        names = [c.name for c in self.cars if c.matches(q) and c.name.lower() != q]
        return names[:5]

    def _say(self, text):
        self.message = text
        self.status_text.value = text

    # ---------- events ----------
    def _on_filters_changed(self, keep_page=False):
        if not keep_page:
            self.paginator.current = 1
        self.refresh()

    def _on_search(self, text):
        self.filter.query = text
        self._on_filters_changed()

    def _on_reset(self):
        self.filter.reset()
        self.search.set_text("")
        self._say("Filters reset.")
        self._on_filters_changed()

    def _on_favorite(self, car):
        self.filter.toggle_favorite(car)
        self.refresh()

    def _on_compare(self, car):
        if not self.compare.toggle(car):
            self._say(f"You can compare up to {CompareList.MAX} cars. Remove one first.")
        self.refresh()

    def _clear_compare(self):
        self.compare.clear()
        self.refresh()

    def _open_compare(self):
        if len(self.compare) >= 2:
            CompareDialog(self.page, self.compare.cars, self.status_of).show()

    def open_details(self, car):
        self.recent.add(car)
        self.refresh()
        CarDetailsDialog(self.page, car, self.status_of(car), self.period,
                         self.repo.reviews_for(car), self.prices, self._on_book).show()

    def _on_book(self, car, dialog):
        try:
            booking = self.bookings.book(car, self.period)
        except ValueError as exc:
            self._say(str(exc))
            self.refresh()
            return
        dialog.close()
        self._say(f"Booked {car.name} (#{booking.id}) from {fmt_date(booking.start)} to "
                  f"{fmt_date(booking.end)}. Total {fmt_money(booking.total)}.")
        self.refresh()
        Compat.toast(self.page, f"Booking #{booking.id} confirmed")

    def _on_cancel_booking(self, booking):
        self.bookings.cancel(booking.id)
        self._say(f"Booking #{booking.id} for {booking.car_name} was cancelled.")
        if self.bookings_dialog:
            self.bookings_dialog.refresh()
        self.refresh()

    def _on_navigate(self, label):
        if label == "My bookings":
            self.bookings_dialog = BookingsDialog(self.page, self.bookings,
                                                  self._on_cancel_booking)
            self.bookings_dialog.show()
        elif label != "Browse cars":
            self._say(f"{label} isn't part of this demo. Hook it up to your own page.")
            self.page.update()

    def _on_toggle_dark(self, dark):
        """Switch palettes, then rebuild the whole UI with the same state."""
        Theme.use(dark)
        Theme.apply_to_page(self.page)
        self._create_components()
        self.page.clean()
        self.page.add(self.build())

    def _on_support(self):
        Compat.toast(self.page, "Support request sent. We'll reach out soon.")

    # ---------- drawing ----------
    def refresh(self, update=True):
        statuses = {c.name: self.status_of(c) for c in self.cars}
        results = self.filter.apply(self.cars, lambda c: statuses[c.name])
        visible = self.paginator.slice(results)

        self.search.show_suggestions(self._suggestions())
        self.period_picker.refresh()
        self.categories.refresh()
        self.advanced.refresh()
        self.toolbar.refresh(len(results))
        self.recent_bar.refresh()
        self.grid.show([
            CarCard(car, statuses[car.name],
                    is_favorite=self.filter.is_favorite(car),
                    in_compare=car in self.compare,
                    on_open=self.open_details,
                    on_favorite=self._on_favorite,
                    on_compare=self._on_compare)
            for car in visible
        ])
        self.pagination.refresh(len(results))
        self.compare_bar.refresh()
        self.sidebar.set_booking_count(len(self.bookings.my_bookings()))
        if update:
            self.page.update()

    def build(self):
        scrolling = ft.Column(
            [self.header.build(), self.period_picker.build(), self.categories.build(),
             self.advanced.build(), self.toolbar.build(), self.recent_bar.build(),
             self.grid.build(), self.pagination.build(), self.status_text],
            spacing=18, scroll=ft.ScrollMode.AUTO, expand=True,
        )
        content = ft.Container(
            expand=True,
            padding=ft.Padding(left=36, top=28, right=36, bottom=18),
            content=ft.Column([scrolling, self.compare_bar.build()], spacing=12, expand=True),
        )
        root = ft.Row([self.sidebar.build(), content], spacing=0, expand=True,
                      vertical_alignment=ft.CrossAxisAlignment.STRETCH)
        self.refresh(update=False)
        return root

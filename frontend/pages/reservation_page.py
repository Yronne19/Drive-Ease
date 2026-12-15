"""The client's create-reservation screen."""

from __future__ import annotations

from datetime import datetime
from typing import Callable

import flet as ft

from assets.styles import AppTheme
from components.page_header import PageHeader
from components.reservation_form import ReservationForm
from components.sidebar import Sidebar
from components.summary_card import BookingSummaryCard
from utils.models import ReservationDraft
from utils.pricing import PricingCalculator
from utils.models import VEHICLES, Vehicle
from utils.formatters import money, money_value
from services.api_client import ApiClient, ApiError


class ReservationPage:
    """Puts the sidebar, the form and the summary together."""

    TITLE = "DriveEase | Create Reservation"
    PAGE_NAME = "Create reservation"

    def __init__(
        self,
        page: ft.Page,
        theme: AppTheme,
        on_home: Callable[[], None] | None = None,
        draft: ReservationDraft | None = None,
        api: ApiClient | None = None,
        current_user: dict | None = None,
        cars: list[dict] | None = None,
        on_created: Callable[[dict], None] | None = None,
    ) -> None:
        self.page = page
        self.theme = theme
        self.on_home = on_home
        self.pricing = PricingCalculator()
        self.draft = draft or ReservationDraft()
        self.api = api
        self.current_user = current_user or {}
        self.cars = cars or []
        self.on_created = on_created
        if not self.draft.driver_name:
            self.draft.driver_name = self.current_user.get("full_name", "")
        if not self.draft.driver_phone:
            self.draft.driver_phone = self.current_user.get("phone") or ""
        self.form: ReservationForm | None = None
        self.summary: BookingSummaryCard | None = None

    # ----- lifecycle -----

    def mount(self) -> None:
        """Show the page in the Flet window."""
        self.page.title = self.TITLE
        self.page.padding = 0
        self.theme.apply(self.page)
        self.page.add(self.build())
        self.recalculate()

    def build(self) -> ft.Row:
        """Create the standalone page, including its sidebar."""
        palette = self.theme.palette
        sidebar = Sidebar(
            palette,
            selected=self.PAGE_NAME,
            is_dark=self.theme.is_dark,
            on_toggle_theme=self.toggle_theme,
        )

        return ft.Row(
            expand=True,
            spacing=0,
            controls=[
                sidebar.build(),
                ft.Container(
                    expand=True,
                    padding=28,
                    content=self._standalone_content(palette),
                ),
            ],
        )

    def _standalone_content(self, palette) -> ft.Column:
        controls: list[ft.Control] = [
            PageHeader(
                palette,
                title="Create reservation",
                subtitle="A few details. One great journey.",
            ).build(),
            self.build_content(),
        ]
        if self.on_home is not None:
            controls.insert(
                0,
                ft.TextButton(
                    "Back to home page",
                    icon=ft.Icons.ARROW_BACK,
                    on_click=lambda _event: self.on_home(),
                    style=ft.ButtonStyle(color=palette.muted),
                ),
            )
        return ft.Column(
            expand=True,
            scroll=ft.ScrollMode.AUTO,
            spacing=20,
            controls=controls,
        )

    def _good_to_know(self) -> ft.Container:
        p = self.theme.palette
        return ft.Container(
            padding=14,
            bgcolor=p.soft,
            border_radius=10,
            content=ft.Column(
                spacing=5,
                controls=[
                    ft.Text("Good to know", size=12, weight=ft.FontWeight.BOLD, color=p.text),
                    ft.Text(
                        "Pay via GCash, Maya, bank transfer, card, or cash at pickup. Standard security deposit applies at handover.",
                        size=10,
                        color=p.muted,
                    ),
                ],
            ),
        )

    def build_content(self) -> ft.Control:
        """Create only the reservation content for dashboard embedding."""
        palette = self.theme.palette
        vehicles = self._vehicles()
        self.form = ReservationForm(
            palette,
            self.draft,
            on_change=self.recalculate,
            vehicles=vehicles,
            profile_email=self.current_user.get("email", ""),
        )
        self.summary = BookingSummaryCard(palette, on_confirm=self.confirm_reservation)
        details = self.form.build()
        aside = ft.Column(spacing=12, controls=[self.summary.build(), self._good_to_know()])
        if (self.page.width or 1200) < 920:
            return ft.Column(spacing=14, controls=[details, aside])
        return ft.Row(
            spacing=14,
            vertical_alignment=ft.CrossAxisAlignment.START,
            controls=[
                ft.Container(expand=2, content=details),
                ft.Container(expand=1, content=aside),
            ],
        )

    def _vehicles(self) -> tuple[Vehicle, ...]:
        if not self.cars:
            return VEHICLES
        return tuple(
            Vehicle(
                name=f"{car.get('brand', '')} {car.get('model', '')}".strip(),
                category=car.get("category", "Car"),
                transmission=car.get("transmission", "Automatic"),
                seats=f"{car.get('seats', 5)} seats",
                price=money_value(car.get("price_per_day", 0)),
                rating=str(car.get("rating", 0)),
                vehicle_id=int(car["id"]),
            )
            for car in self.cars
        )

    # ----- state -----

    def read_draft(self) -> ReservationDraft:
        """Read the form and keep the values in the page state."""
        if self.form is not None:
            self.draft = self.form.read()
        return self.draft

    def recalculate(self, _event: ft.ControlEvent | None = None) -> None:
        """Refresh the summary after a change in the form."""
        draft = self.read_draft()
        breakdown = self.pricing.calculate(draft.vehicle, draft.days, draft.addons)
        if self.summary is not None:
            self.summary.render(draft, breakdown)
        self.page.update()

    def toggle_theme(self, _event: ft.ControlEvent | None = None) -> None:
        """Switch between light and dark mode and redraw the page."""
        self.read_draft()
        self.theme.toggle()
        self.theme.apply(self.page)
        self.page.controls.clear()
        self.page.add(self.build())
        self.recalculate()

    # ----- actions -----

    def confirm_reservation(self, _event: ft.ControlEvent | None = None) -> None:
        """Check the signed-in customer details and show confirmation."""
        draft = self.read_draft()
        if self.form is not None:
            name_missing = not draft.driver_name.strip()
            phone_value = "".join(ch for ch in draft.driver_phone if ch.isdigit())
            phone_missing = len(phone_value) < 7
            license_value = draft.driver_license_no.strip()
            license_missing = len(license_value) < 4
            self.form.set_name_error(
                "Please enter the driver's full name" if name_missing else None
            )
            self.form.set_phone_error(
                "Enter a valid mobile number" if phone_missing else None
            )
            self.form.set_license_error(
                "Enter the driver's license number (min 4 characters)"
                if license_missing else None
            )
            self.page.update()
            if name_missing or phone_missing or license_missing:
                return

        breakdown = self.pricing.calculate(draft.vehicle, draft.days, draft.addons)
        if self.api is None:
            self.page.show_dialog(self._confirmation_dialog(draft, breakdown.total, "Preview"))
            return
        try:
            pickup = self._to_iso(draft.pickup_date)
            dropoff = self._to_iso(draft.dropoff_date)
        except ValueError:
            self._show_error("Use dates like Jun 18, 2026 or 2026-06-18.")
            return
        if draft.vehicle_id is None:
            self._show_error("Please choose a vehicle from the fleet.")
            return
        try:
            reservation = self.api.create_reservation(
                {
                    "car_id": draft.vehicle_id,
                    "start_date": pickup,
                    "end_date": dropoff,
                    "pickup_location": "",
                    "dropoff_location": draft.dropoff_location,
                    "pickup_time": draft.pickup_time,
                    "dropoff_time": draft.dropoff_time,
                    "addons": sorted(draft.addons),
                    "internal_note": draft.internal_note or None,
                    "driver_name": draft.driver_name,
                    "driver_phone": draft.driver_phone or None,
                    "driver_license_no": draft.driver_license_no or None,
                }
            )
        except ApiError as exc:
            self._show_error(str(exc))
            return
        if self.on_created is not None:
            self.on_created(reservation)
        self.page.show_dialog(
            self._confirmation_dialog(draft, money_value(reservation["total_price"]), reservation["reference"])
        )

    @staticmethod
    def _to_iso(value: str) -> str:
        for format_string in ("%b %d, %Y", "%Y-%m-%d"):
            try:
                return datetime.strptime(value.strip(), format_string).date().isoformat()
            except ValueError:
                continue
        raise ValueError(value)

    def _show_error(self, message: str) -> None:
        self.page.snack_bar = ft.SnackBar(ft.Text(message))
        self.page.snack_bar.open = True
        self.page.update()

    def _confirmation_dialog(self, draft: ReservationDraft, total: int, reference: str) -> ft.AlertDialog:
        p = self.theme.palette
        dialog = ft.AlertDialog(
            modal=True,
            bgcolor=p.card_bg,
            title=ft.Row(
                spacing=10,
                controls=[
                    ft.Icon(ft.Icons.CHECK_CIRCLE, color=p.primary, size=28),
                    ft.Text("Reservation Confirmed!", weight=ft.FontWeight.BOLD, color=p.text),
                ],
            ),
            content=ft.Column(
                tight=True,
                spacing=8,
                controls=[
                    ft.Text(
                        f"Booking Reference: {reference}",
                        weight=ft.FontWeight.W_600,
                        color=p.primary,
                    ),
                    ft.Text(f"Customer: {draft.driver_name}", color=p.text),
                    ft.Text(f"Vehicle: {draft.vehicle.name} ({draft.days} days)", color=p.text),
                    ft.Text(f"Route: {draft.route}", size=12, color=p.muted),
                    ft.Text(
                        f"Total amount: {money(total)}",
                        size=16,
                        weight=ft.FontWeight.BOLD,
                        color=p.text,
                    ),
                ],
            ),
            actions=[
                ft.FilledButton(
                    "Done",
                    on_click=lambda _e: self.page.pop_dialog(),
                        style=ft.ButtonStyle(bgcolor=p.accent, color=p.on_accent),
                )
            ],
        )
        return dialog

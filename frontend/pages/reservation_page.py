"""The 'New Reservation' screen."""

from __future__ import annotations

from typing import Callable

import flet as ft

from assets.styles import AppTheme
from components.page_header import PageHeader
from components.reservation_form import ReservationForm
from components.sidebar import Sidebar
from components.summary_card import BookingSummaryCard
from utils.models import ReservationDraft
from utils.pricing import PricingCalculator


class ReservationPage:
    """Puts the sidebar, the form and the summary together."""

    TITLE = "DriveEase | New Reservation"
    PAGE_NAME = "New Reservation"

    def __init__(
        self,
        page: ft.Page,
        theme: AppTheme,
        on_home: Callable[[], None] | None = None,
    ) -> None:
        self.page = page
        self.theme = theme
        self.on_home = on_home
        self.pricing = PricingCalculator()
        self.draft = ReservationDraft()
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
        """Create the controls with the active palette."""
        palette = self.theme.palette
        self.form = ReservationForm(palette, self.draft, on_change=self.recalculate)
        self.summary = BookingSummaryCard(palette, on_confirm=self.confirm_reservation)
        sidebar = Sidebar(
            palette,
            selected=self.PAGE_NAME,
            is_dark=self.theme.is_dark,
            on_toggle_theme=self.toggle_theme,
        )

        header = [
            PageHeader(
                palette,
                title="Book a Reservation",
                subtitle="Complete your trip details to lock in your vehicle.",
            ).build(),
            ft.Row(
                spacing=20,
                vertical_alignment=ft.CrossAxisAlignment.START,
                controls=[self.form.build(), self.summary.build()],
            ),
        ]

        if self.on_home is not None:
            header.insert(
                0,
                ft.TextButton(
                    "Back to home page",
                    icon=ft.Icons.ARROW_BACK,
                    on_click=lambda _event: self.on_home(),
                    style=ft.ButtonStyle(color=palette.muted),
                ),
            )

        content = ft.Column(
            expand=True,
            scroll=ft.ScrollMode.AUTO,
            spacing=22,
            controls=header,
        )

        return ft.Row(
            expand=True,
            spacing=0,
            controls=[
                sidebar.build(),
                ft.Container(expand=True, padding=28, content=content),
            ],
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
        """Check the driver name and show the confirmation dialog."""
        draft = self.read_draft()
        if self.form is not None:
            name_missing = not draft.driver_name.strip()
            self.form.set_name_error(
                "Please enter the driver's full name" if name_missing else None
            )
            self.page.update()
            if name_missing:
                return

        breakdown = self.pricing.calculate(draft.vehicle, draft.days, draft.addons)
        self.page.show_dialog(self._confirmation_dialog(draft, breakdown.total))

    def _confirmation_dialog(self, draft: ReservationDraft, total: int) -> ft.AlertDialog:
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
                        f"Booking Reference: #DRV-{draft.days}8492",
                        weight=ft.FontWeight.W_600,
                        color=p.primary,
                    ),
                    ft.Text(f"Driver: {draft.driver_name}", color=p.text),
                    ft.Text(f"Vehicle: {draft.vehicle.name} ({draft.days} days)", color=p.text),
                    ft.Text(f"Route: {draft.route}", size=12, color=p.muted),
                    ft.Text(
                        f"Total Paid: ${total}",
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
                    style=ft.ButtonStyle(bgcolor=p.primary, color=p.on_primary),
                )
            ],
        )
        return dialog

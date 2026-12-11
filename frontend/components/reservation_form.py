"""The reservation form."""

from __future__ import annotations

from typing import Callable

import flet as ft

from assets.styles import Palette
from components.base import Component
from components.inputs import StyledCheckbox, StyledDropdown, StyledSlider, StyledTextField
from utils.formatters import plural_days
from utils.models import ADD_ONS, LOCATIONS, VEHICLES, ReservationDraft


class ReservationForm(Component):
    """Vehicle, schedule, extras and driver fields."""

    def __init__(
        self,
        palette: Palette,
        draft: ReservationDraft,
        on_change: Callable[[], None],
    ) -> None:
        super().__init__(palette)
        self.on_change = on_change
        self.draft = draft
        self.addon_boxes: dict[str, StyledCheckbox] = {}

        self.vehicle = StyledDropdown(
            palette,
            label="Select Vehicle",
            value=draft.vehicle_name,
            options=[ft.dropdown.Option(v.name, v.label) for v in VEHICLES],
            on_select=self._handle_vehicle_change,
        )
        self.pickup_location = self._location_dropdown("Pick-up Location", draft.pickup_location)
        self.dropoff_location = self._location_dropdown("Drop-off Location", draft.dropoff_location)

        self.pickup_date = StyledTextField(
            palette,
            label="Pick-up Date",
            value=draft.pickup_date,
            prefix_icon=ft.Icons.CALENDAR_TODAY,
            expand=True,
            on_change=self._handle_change,
        )
        self.pickup_time = StyledTextField(
            palette,
            label="Pick-up Time",
            value=draft.pickup_time,
            prefix_icon=ft.Icons.ACCESS_TIME,
            expand=True,
            on_change=self._handle_change,
        )
        self.dropoff_date = StyledTextField(
            palette,
            label="Return Date",
            value=draft.dropoff_date,
            prefix_icon=ft.Icons.CALENDAR_TODAY,
            expand=True,
            on_change=self._handle_change,
        )
        self.dropoff_time = StyledTextField(
            palette,
            label="Return Time",
            value=draft.dropoff_time,
            prefix_icon=ft.Icons.ACCESS_TIME,
            expand=True,
            on_change=self._handle_change,
        )

        self.days_slider = StyledSlider(
            palette,
            min=1,
            max=14,
            divisions=13,
            value=draft.days,
            label="{value} days",
            on_change=self._handle_days_change,
        )
        self.days_label = ft.Text(
            f"Rental Duration: {plural_days(draft.days)}",
            size=13,
            weight=ft.FontWeight.W_600,
            color=palette.text,
        )

        self.driver_name = StyledTextField(
            palette,
            label="Full Name",
            hint_text="e.g., John Doe",
            value=draft.driver_name,
            prefix_icon=ft.Icons.PERSON_OUTLINE,
            expand=True,
            on_change=self._handle_change,
        )
        self.driver_phone = StyledTextField(
            palette,
            label="Phone Number",
            hint_text="+1 (555) 234-5678",
            value=draft.driver_phone,
            prefix_icon=ft.Icons.PHONE_OUTLINED,
            expand=True,
            on_change=self._handle_change,
        )

    # ----- controls -----

    def _location_dropdown(self, label: str, value: str) -> StyledDropdown:
        return StyledDropdown(
            self.palette,
            label=label,
            value=value,
            expand=True,
            options=[ft.dropdown.Option(location) for location in LOCATIONS],
            on_select=self._handle_change,
        )

    def _addon_boxes(self, selected: set[str]) -> ft.Column:
        for addon in ADD_ONS:
            self.addon_boxes[addon.key] = StyledCheckbox(
                self.palette,
                label=addon.label,
                value=addon.key in selected,
                on_change=self._handle_change,
            )
        return ft.Column(spacing=4, controls=list(self.addon_boxes.values()))

    # ----- events -----

    def _handle_change(self, _event: ft.ControlEvent | None = None) -> None:
        self.on_change()

    def _handle_vehicle_change(self, event: ft.ControlEvent | None = None) -> None:
        """Keep the vehicle value when the dropdown sends the picked key."""
        picked = getattr(event, "data", None)
        if isinstance(picked, str) and picked:
            self.vehicle.value = picked
        self.on_change()

    def _handle_days_change(self, event: ft.ControlEvent) -> None:
        self.days_label.value = f"Rental Duration: {plural_days(int(self.days_slider.value))}"
        self.days_label.update()
        self.on_change()

    # ----- data -----

    def read(self) -> ReservationDraft:
        """Return the current values of the form."""
        return ReservationDraft(
            vehicle_name=self.vehicle.value or VEHICLES[0].name,
            pickup_location=self.pickup_location.value or LOCATIONS[0],
            dropoff_location=self.dropoff_location.value or LOCATIONS[1],
            pickup_date=self.pickup_date.value or "",
            pickup_time=self.pickup_time.value or "",
            dropoff_date=self.dropoff_date.value or "",
            dropoff_time=self.dropoff_time.value or "",
            days=int(self.days_slider.value or 1),
            addons={key for key, box in self.addon_boxes.items() if box.value},
            driver_name=self.driver_name.value or "",
            driver_phone=self.driver_phone.value or "",
        )

    def set_name_error(self, message: str | None) -> None:
        """Show or clear the message under the driver name field."""
        self.driver_name.error_text = message

    # ----- layout -----

    def _section_title(self, text: str) -> ft.Text:
        return ft.Text(text, size=17, weight=ft.FontWeight.BOLD, color=self.palette.text)

    def build(self) -> ft.Container:
        p = self.palette
        return ft.Container(
            expand=2,
            padding=24,
            bgcolor=p.card_bg,
            border_radius=18,
            content=ft.Column(
                spacing=20,
                controls=[
                    self._section_title("1. Vehicle & Schedule"),
                    self.vehicle,
                    ft.Row(spacing=14, controls=[self.pickup_location, self.dropoff_location]),
                    ft.Row(spacing=14, controls=[self.pickup_date, self.pickup_time]),
                    ft.Row(spacing=14, controls=[self.dropoff_date, self.dropoff_time]),
                    ft.Column(spacing=2, controls=[self.days_label, self.days_slider]),
                    ft.Divider(height=1, color=p.border),
                    self._section_title("2. Optional Extras"),
                    self._addon_boxes(self.draft.addons),
                    ft.Divider(height=1, color=p.border),
                    self._section_title("3. Driver Information"),
                    ft.Row(spacing=14, controls=[self.driver_name, self.driver_phone]),
                ],
            ),
        )

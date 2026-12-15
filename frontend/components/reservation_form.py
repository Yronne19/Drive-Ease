"""Reservation details form for the create-reservation workspace."""

from __future__ import annotations

from datetime import date, datetime
from typing import Callable

import flet as ft

from assets.styles import Palette
from components.base import Component
from components.datetime_fields import DateField, TimeField
from components.inputs import StyledCheckbox, StyledDropdown, StyledTextField
from utils.models import ADD_ONS, LOCATIONS, VEHICLES, ReservationDraft
from utils.formatters import money


class ReservationForm(Component):
    """Customer, schedule, vehicle and extras fields."""

    def __init__(
        self,
        palette: Palette,
        draft: ReservationDraft,
        on_change: Callable[[], None],
        vehicles: tuple | None = None,
        profile_email: str = "",
    ) -> None:
        super().__init__(palette)
        self.on_change = on_change
        self.draft = draft
        self.vehicles = vehicles or VEHICLES
        if self.vehicles and not any(v.name == draft.vehicle_name for v in self.vehicles):
            self.draft.vehicle_name = self.vehicles[0].name
        self.addon_boxes: dict[str, StyledCheckbox] = {}

        self.profile_name = StyledTextField(
            palette,
            label="Name",
            value=draft.driver_name,
            prefix_icon=ft.Icons.PERSON_OUTLINE,
            read_only=True,
            expand=True,
        )
        self.profile_email = ft.Text(profile_email, size=10, color=palette.muted)
        self.driver_phone = StyledTextField(
            palette,
            label="Mobile number",
            value=draft.driver_phone,
            prefix_icon=ft.Icons.PHONE_OUTLINED,
            expand=True,
            on_change=self._handle_change,
        )
        self.driver_license_no = StyledTextField(
            palette,
            label="Driver's license no. (LTO)",
            value=draft.driver_license_no,
            prefix_icon=ft.Icons.BADGE_OUTLINED,
            expand=True,
            on_change=self._handle_change,
        )
        self.pickup_location = self._location_dropdown("Pickup location", draft.pickup_location)
        self.dropoff_location = self._location_dropdown("Return location", draft.dropoff_location)

        self.pickup_date = DateField(
            palette, "Pick-up date", draft.pickup_date,
            on_change=self._handle_change, min_date=date.today(),
        )
        self.pickup_time = TimeField(
            palette, "Pick-up time", draft.pickup_time, on_change=self._handle_change,
        )
        self.dropoff_date = DateField(
            palette, "Return date", draft.dropoff_date,
            on_change=self._handle_change, min_date=date.today(),
        )
        self.dropoff_time = TimeField(
            palette, "Return time", draft.dropoff_time, on_change=self._handle_change,
        )

        self.vehicle = StyledDropdown(
            palette,
            label="Vehicle",
            value=draft.vehicle_name,
            options=[ft.dropdown.Option(v.name, v.label) for v in self.vehicles],
            on_select=self._handle_vehicle_change,
        )
        self.internal_note = StyledTextField(
            palette,
            label="Internal note",
            value=draft.internal_note,
            expand=True,
            on_change=self._handle_change,
        )

    def _text_field(self, label: str, value: str, icon: str) -> StyledTextField:
        return StyledTextField(
            self.palette,
            label=label,
            value=value,
            prefix_icon=icon,
            expand=True,
            on_change=self._handle_change,
        )

    def _location_dropdown(self, label: str, value: str) -> ft.Dropdown:
        p = self.palette
        return ft.Dropdown(
            label=label,
            value=value,
            expand=True,
            options=[ft.dropdown.Option(location) for location in LOCATIONS],
            on_select=self._handle_change,
            height=52,
            text_size=12,
            content_padding=ft.Padding.symmetric(horizontal=12, vertical=10),
            label_style=ft.TextStyle(size=10, color=p.muted),
            text_style=ft.TextStyle(size=12, color=p.text),
            border=ft.InputBorder.NONE,
            border_radius=8,
            filled=True,
            fill_color=p.soft,
            bgcolor=p.soft,
            color=p.text,
        )

    def _label(self, text: str) -> ft.Text:
        return ft.Text(
            text.upper(),
            size=9,
            weight=ft.FontWeight.W_600,
            color=self.palette.muted,
        )

    def _addon_cards(self, selected: set[str]) -> ft.Row:
        cards: list[ft.Container] = []
        for addon in ADD_ONS:
            checkbox = StyledCheckbox(
                self.palette,
                label=addon.label,
                value=addon.key in selected,
                on_change=self._handle_change,
            )
            self.addon_boxes[addon.key] = checkbox
            cards.append(
                ft.Container(
                    col={"xs": 12, "sm": 6},
                    padding=10,
                    bgcolor=self.palette.summary_bg,
                    border_radius=8,
                    content=ft.Column(
                        spacing=2,
                        controls=[
                            checkbox,
                            ft.Text(
                                f"+{money(addon.daily_price)}/day",
                                size=10,
                                color=self.palette.muted,
                            ),
                        ],
                    ),
                )
            )
        return ft.ResponsiveRow(spacing=10, run_spacing=10, controls=cards)

    # ----- events -----

    def _handle_change(self, _event: ft.ControlEvent | None = None) -> None:
        self.on_change()

    def _handle_vehicle_change(self, event: ft.ControlEvent | None = None) -> None:
        picked = getattr(event, "data", None)
        if isinstance(picked, str) and picked:
            self.vehicle.value = picked
        self.on_change()

    # ----- data -----

    def _rental_days(self) -> int:
        formats = ("%b %d, %Y", "%Y-%m-%d")
        for date_format in formats:
            try:
                pickup = datetime.strptime(self.pickup_date.value or "", date_format)
                dropoff = datetime.strptime(self.dropoff_date.value or "", date_format)
            except ValueError:
                continue
            return max(1, (dropoff - pickup).days)
        return self.draft.days

    def _selected_vehicle(self):
        for vehicle in self.vehicles:
            if vehicle.name == self.vehicle.value:
                return vehicle
        return self.vehicles[0]

    def read(self) -> ReservationDraft:
        return ReservationDraft(
            vehicle_name=self.vehicle.value or VEHICLES[0].name,
            vehicle_id=self._selected_vehicle().vehicle_id,
            vehicle_data=self._selected_vehicle(),
            pickup_location=self.pickup_location.value or LOCATIONS[0],
            dropoff_location=self.dropoff_location.value or LOCATIONS[1],
            pickup_date=self.pickup_date.value or "",
            pickup_time=self.pickup_time.value or "",
            dropoff_date=self.dropoff_date.value or "",
            dropoff_time=self.dropoff_time.value or "",
            days=self._rental_days(),
            addons={key for key, box in self.addon_boxes.items() if box.value},
            driver_name=self.profile_name.value or "",
            driver_phone=(self.driver_phone.value or "").strip(),
            driver_license_no=(self.driver_license_no.value or "").strip().upper(),
            internal_note=self.internal_note.value or "",
        )

    def set_name_error(self, message: str | None) -> None:
        self.profile_name.error_text = message

    def set_phone_error(self, message: str | None) -> None:
        self.driver_phone.error_text = message

    def set_license_error(self, message: str | None) -> None:
        self.driver_license_no.error_text = message

    # ----- layout -----

    def build(self) -> ft.Container:
        p = self.palette
        return ft.Container(
            padding=18,
            bgcolor=p.card_bg,
            border_radius=12,
            content=ft.Column(
                spacing=14,
                controls=[
                    ft.Text("Reservation details", size=17, weight=ft.FontWeight.BOLD, color=p.text),
                    self._label("Your details"),
                    ft.ResponsiveRow(
                        spacing=12,
                        controls=[
                            ft.Container(col={"xs": 12, "sm": 7}, content=self.profile_name),
                            ft.Container(
                                col={"xs": 12, "sm": 5},
                                padding=ft.Padding.symmetric(horizontal=12, vertical=10),
                                bgcolor=p.summary_bg,
                                border_radius=8,
                                content=ft.Column(
                                    spacing=3,
                                    controls=[
                                        ft.Text("Email", size=9, color=p.muted),
                                        self.profile_email,
                                    ],
                                ),
                            ),
                        ],
                    ),
                    ft.ResponsiveRow(spacing=12, controls=[
                        ft.Container(col={"xs": 12, "sm": 6}, content=self.driver_phone),
                        ft.Container(col={"xs": 12, "sm": 6}, content=self.driver_license_no),
                    ]),
                    ft.Text(
                        "A valid driver's license is required at vehicle handover.",
                        size=10,
                        color=p.muted,
                    ),
                    ft.Divider(height=1, color=p.border),
                    self._label("Rental schedule"),
                    ft.ResponsiveRow(spacing=12, controls=[
                        ft.Container(col={"xs": 12, "sm": 6}, content=self.pickup_location),
                        ft.Container(col={"xs": 12, "sm": 6}, content=self.dropoff_location),
                    ]),
                    ft.ResponsiveRow(spacing=12, controls=[
                        ft.Container(col={"xs": 12, "sm": 6}, content=self.pickup_date),
                        ft.Container(col={"xs": 12, "sm": 6}, content=self.dropoff_date),
                    ]),
                    ft.ResponsiveRow(spacing=12, controls=[
                        ft.Container(col={"xs": 12, "sm": 6}, content=self.pickup_time),
                        ft.Container(col={"xs": 12, "sm": 6}, content=self.dropoff_time),
                    ]),
                    ft.Divider(height=1, color=p.border),
                    self._label("Vehicle & extras"),
                    self.vehicle,
                    ft.Text(
                        "✓ Available for your selected dates",
                        size=10,
                        color=p.primary,
                    ),
                    self._addon_cards(self.draft.addons),
                    ft.Row(
                        spacing=14,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Text("Internal note", size=11, color=p.muted, width=82),
                            self.internal_note,
                        ],
                    ),
                ],
            ),
        )

"""Reservation details form for the create-reservation workspace."""

from __future__ import annotations

import re
from datetime import date, datetime
from typing import Callable

import flet as ft

from utils.notify import close_dialog

from assets.styles import Palette
from components.base import Component
from components.datetime_fields import DateField, TimeField
from components.inputs import StyledCheckbox, StyledDropdown, StyledTextField
from components.widgets import status_badge
from utils.models import ADD_ONS, PICKUP_CITY, VEHICLES, ReservationDraft, Vehicle
from utils.formatters import money

PHONE_PATTERN = re.compile(r"\+639\d{9}")
LICENSE_PATTERN = re.compile(r"[A-Za-z]\d{2}-\d{2}-\d{6}")
ERROR_COLOR = "#B45D4A"


def phone_error(value: str) -> str | None:
    """Return an error message for the mobile number, or None if it is valid."""
    text = (value or "").strip()
    if not text:
        return "Required"
    if not PHONE_PATTERN.fullmatch(text):
        return "Invalid number"
    return None


def license_error(value: str) -> str | None:
    """Return an error message for the license number, or None if it is valid."""
    text = (value or "").strip()
    if not text:
        return "Required"
    if not LICENSE_PATTERN.fullmatch(text):
        return "Invalid format"
    return None


PHONE_PREFIX = "+639"
LICENSE_MAX_DIGITS = 10


def typed_phone_digits(value: str) -> str:
    """Digits after the +639 prefix, also when the user types 09..., 639... or +639....

    Works while typing: "0", "09", "091" end up as "", "", "1", so a number
    typed in the usual 09XX XXX XXXX form is not shifted or cut off.
    """
    digits = "".join(ch for ch in str(value or "") if ch.isdigit())
    if digits.startswith("639"):
        digits = digits[3:]
    elif digits.startswith("09"):
        digits = digits[2:]
    elif digits == "0" or digits == "63":
        return ""
    elif digits.startswith("9") and len(digits) > 9:
        digits = digits[1:]
    return digits[:9]


def local_phone(value: str) -> str:
    """Return the 9 digits after +639 from a saved phone number."""
    digits = "".join(ch for ch in str(value or "") if ch.isdigit())
    if digits.startswith("639"):
        digits = digits[3:]
    elif digits.startswith("09") and len(digits) >= 11:
        digits = digits[2:]
    elif digits.startswith("9") and len(digits) >= 10:
        digits = digits[-9:]
    return digits[:9]


def format_license(value: str) -> str:
    """Mask a license number as Q00-00-000000 while the user types."""
    raw = "".join(ch for ch in str(value or "").upper() if ch.isalnum())
    if not raw or not raw[0].isalpha():
        return ""
    letter = raw[0]
    digits = "".join(ch for ch in raw[1:] if ch.isdigit())[:LICENSE_MAX_DIGITS]
    formatted = letter + digits[:2]
    if len(digits) > 2:
        formatted += "-" + digits[2:4]
    if len(digits) > 4:
        formatted += "-" + digits[4:]
    return formatted


class ReservationForm(Component):
    """Customer, schedule, vehicle and extras fields."""

    def __init__(
        self,
        palette: Palette,
        draft: ReservationDraft,
        on_change: Callable[[], None],
        vehicles: tuple | None = None,
        profile_email: str = "",
        page: ft.Page | None = None,
    ) -> None:
        super().__init__(palette)
        self._page = page
        self.on_change = on_change
        self.draft = draft
        self.vehicles = vehicles or VEHICLES
        if self.vehicles and not any(v.name == draft.vehicle_name for v in self.vehicles):
            self.draft.vehicle_name = self.vehicles[0].name
        self.draft.quantity = max(1, min(self._max_units(), int(draft.quantity or 1)))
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
            hint_text="9XXXXXXXX",
            value=local_phone(draft.driver_phone),
            prefix=ft.Text(PHONE_PREFIX, size=14, color=palette.text),
            keyboard_type=ft.KeyboardType.PHONE,
            expand=True,
            on_change=self._handle_change,
        )
        self.phone_error_text = ft.Text("", size=10, color=ERROR_COLOR)
        self.driver_license_no = StyledTextField(
            palette,
            label="Driver's license no. (LTO)",
            hint_text="Q00-00-000000",
            value=draft.driver_license_no,
            prefix_icon=ft.Icons.BADGE_OUTLINED,
            expand=True,
            on_change=self._handle_change,
        )
        self.license_error_text = ft.Text("", size=10, color=ERROR_COLOR)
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

        self.quantity_drop = StyledDropdown(
            palette,
            label="Units to rent",
            value=str(self.draft.quantity),
            options=self._quantity_options(),
            width=170,
            on_select=self._handle_quantity_change,
        )
        self.vehicle_button = ft.Container(on_click=self._open_vehicle_dialog, ink=True)
        self.vehicle_hint = ft.Text("", size=10, color=palette.primary)
        self._refresh_vehicle_button()

        self.internal_note = StyledTextField(
            palette,
            label="Internal note",
            value=draft.internal_note,
            expand=True,
            on_change=self._handle_change,
        )

    # ----- vehicle picker -----

    @property
    def page(self) -> ft.Page | None:
        """Return the Flet page, falling back to the mounted field's page."""
        if self._page is not None:
            return self._page
        try:
            return self.driver_license_no.page
        except RuntimeError:
            return None

    def _selected_vehicle(self) -> Vehicle:
        for vehicle in self.vehicles:
            if vehicle.name == self.draft.vehicle_name:
                return vehicle
        return self.vehicles[0]

    def _max_units(self) -> int:
        vehicle = self._selected_vehicle()
        if vehicle.status != "available":
            return 1
        return max(1, int(vehicle.available_units or 1))

    def _quantity_options(self) -> list[ft.dropdown.Option]:
        return [ft.dropdown.Option(str(n)) for n in range(1, self._max_units() + 1)]

    def _refresh_vehicle_button(self) -> None:
        p = self.palette
        vehicle = self._selected_vehicle()
        status = vehicle.status or "available"
        self.vehicle_button.border = {
            ft.ControlState.DEFAULT: ft.OutlineInputBorder(
                border_radius=12, side=ft.BorderSide(color=p.border),
            ),
            ft.ControlState.FOCUSED: ft.OutlineInputBorder(
                border_radius=12, side=ft.BorderSide(color=p.primary),
            ),
        }
        self.vehicle_button.bgcolor = p.card_bg
        self.vehicle_button.padding = ft.Padding.symmetric(horizontal=12, vertical=10)
        self.vehicle_button.border_radius = 12
        self.vehicle_button.content = ft.Row(
            spacing=10,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Icon(ft.Icons.DIRECTIONS_CAR_OUTLINED, size=18, color=p.primary),
                ft.Column(
                    spacing=1,
                    expand=True,
                    controls=[
                        ft.Text("VEHICLE", size=9, color=p.muted, weight=ft.FontWeight.W_600),
                        ft.Text(
                            f"{vehicle.name} ({money(vehicle.price)}/day)",
                            size=12,
                            color=p.text,
                            weight=ft.FontWeight.W_600,
                            max_lines=1,
                            overflow=ft.TextOverflow.ELLIPSIS,
                        ),
                    ],
                ),
                status_badge(p, status),
                ft.Icon(ft.Icons.EXPAND_MORE, size=18, color=p.muted),
            ],
        )
        if status == "available":
            max_units = self._max_units()
            self.vehicle_hint.value = (
                f"✓ Available · {max_units} of {vehicle.quantity} unit(s) left"
            )
            self.vehicle_hint.color = p.primary
        else:
            label = status.capitalize()
            self.vehicle_hint.value = f"This car is currently {label}. Choose an available car."
            self.vehicle_hint.color = ERROR_COLOR

    def _open_vehicle_dialog(self, _event: ft.ControlEvent | None = None) -> None:
        page = self.page
        if page is None:
            return
        p = self.palette
        notice = ft.Text("", size=11, color=ERROR_COLOR, weight=ft.FontWeight.W_600)
        dialog = ft.AlertDialog(modal=True, scrollable=True, bgcolor=p.card_bg,
                                shape=ft.RoundedRectangleBorder(radius=18))
        rows: list[ft.Control] = []

        def pick(vehicle: Vehicle, _event: ft.ControlEvent | None = None) -> None:
            if vehicle.status != "available" or int(vehicle.available_units or 0) <= 0:
                notice.value = (
                    f"{vehicle.name} is currently {vehicle.status.capitalize()} "
                    "and cannot be booked."
                )
                try:
                    if notice.page is not None:
                        notice.update()
                except RuntimeError:
                    pass
                return
            self.draft.vehicle_name = vehicle.name
            self.draft.quantity = 1
            self.quantity_drop.options = self._quantity_options()
            self.quantity_drop.value = "1"
            self._refresh_vehicle_button()
            close_dialog(page)
            self._notify_and_update()

        for vehicle in self.vehicles:
            status = vehicle.status or "available"
            rows.append(
                ft.Container(
                    padding=10,
                    bgcolor=p.soft,
                    border=ft.Border.all(1, p.border),
                    border_radius=10,
                    ink=True,
                    on_click=lambda _e, v=vehicle: pick(v),
                    content=ft.Row(
                        spacing=8,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Column(
                                spacing=1,
                                expand=True,
                                controls=[
                                    ft.Text(vehicle.name, size=12,
                                            weight=ft.FontWeight.W_600, color=p.text),
                                    ft.Text(
                                        f"{money(vehicle.price)}/day · "
                                        f"{vehicle.available_units}/{vehicle.quantity} unit(s) available",
                                        size=10,
                                        color=p.muted,
                                    ),
                                ],
                            ),
                            status_badge(p, status),
                        ],
                    ),
                )
            )
        dialog.title = ft.Text("Choose a vehicle", size=17,
                               weight=ft.FontWeight.BOLD, color=p.text)
        dialog.content = ft.Container(
            width=max(196, min(480, int(page.width or 1280) - 144)),
            content=ft.Column(
                tight=True,
                spacing=8,
                controls=[
                    ft.Text(
                        "Tap a car to select it. Rented and maintenance cars cannot be booked.",
                        size=10,
                        color=p.muted,
                    ),
                    ft.Column(spacing=6, controls=rows),
                    notice,
                ],
            ),
        )
        dialog.actions = [ft.TextButton("Close", on_click=lambda _e: close_dialog(page))]
        page.show_dialog(dialog)

    def _notify_and_update(self) -> None:
        self.on_change()

    def _handle_quantity_change(self, event: ft.ControlEvent | None = None) -> None:
        picked = getattr(event, "data", None)
        if isinstance(picked, str) and picked:
            self.quantity_drop.value = picked
        self.on_change()

    def _text_field(self, label: str, value: str, icon: str) -> StyledTextField:
        return StyledTextField(
            self.palette,
            label=label,
            value=value,
            prefix_icon=icon,
            expand=True,
            on_change=self._handle_change,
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
        raw_phone = self.driver_phone.value or ""
        phone_digits = typed_phone_digits(raw_phone)
        if raw_phone != phone_digits:
            self.driver_phone.value = phone_digits
        raw_license = (self.driver_license_no.value or "").strip().upper()
        formatted_license = format_license(raw_license)
        if raw_license != formatted_license:
            self.driver_license_no.value = formatted_license
        phone_value = f"{PHONE_PREFIX}{phone_digits}" if phone_digits else ""
        license_value = formatted_license
        self.driver_phone.error_text = None
        self.driver_license_no.error_text = None
        self.phone_error_text.value = (
            phone_error(phone_value) if phone_value else ""
        ) or ""
        self.license_error_text.value = (
            license_error(license_value) if license_value else ""
        ) or ""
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

    def read(self) -> ReservationDraft:
        vehicle = self._selected_vehicle()
        try:
            quantity = int(self.quantity_drop.value or 1)
        except (TypeError, ValueError):
            quantity = 1
        quantity = max(1, min(self._max_units(), quantity))
        return ReservationDraft(
            vehicle_name=vehicle.name or VEHICLES[0].name,
            vehicle_id=vehicle.vehicle_id,
            vehicle_data=vehicle,
            quantity=quantity,
            pickup_date=self.pickup_date.value or "",
            pickup_time=self.pickup_time.value or "",
            dropoff_date=self.dropoff_date.value or "",
            dropoff_time=self.dropoff_time.value or "",
            days=self._rental_days(),
            addons={key for key, box in self.addon_boxes.items() if box.value},
            driver_name=self.profile_name.value or "",
            driver_phone=(
                f"{PHONE_PREFIX}{digits}"
                if (digits := typed_phone_digits(self.driver_phone.value or ""))
                else ""
            ),
            driver_license_no=(self.driver_license_no.value or "").strip().upper(),
            internal_note=self.internal_note.value or "",
        )

    def set_name_error(self, message: str | None) -> None:
        self.profile_name.error_text = message

    def set_phone_error(self, message: str | None) -> None:
        self.driver_phone.error_text = None
        self.phone_error_text.value = message or ""

    def set_license_error(self, message: str | None) -> None:
        self.driver_license_no.error_text = None
        self.license_error_text.value = message or ""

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
                        ft.Container(
                            col={"xs": 12, "sm": 6},
                            content=ft.Column(spacing=4, controls=[
                                self.driver_phone, self.phone_error_text,
                            ]),
                        ),
                        ft.Container(
                            col={"xs": 12, "sm": 6},
                            content=ft.Column(spacing=4, controls=[
                                self.driver_license_no, self.license_error_text,
                            ]),
                        ),
                    ]),
                    ft.Text(
                        "A valid driver's license is required at vehicle handover.",
                        size=10,
                        color=p.muted,
                    ),
                    ft.Divider(height=1, color=p.border),
                    self._label("Rental schedule"),
                    ft.Container(
                        padding=ft.Padding.symmetric(horizontal=12, vertical=9),
                        bgcolor=p.summary_bg,
                        border_radius=8,
                        content=ft.Row(
                            spacing=8,
                            controls=[
                                ft.Icon(ft.Icons.LOCATION_ON_OUTLINED, size=16, color=p.primary),
                                ft.Text(
                                    f"Pick-up & return point: {PICKUP_CITY}",
                                    size=11,
                                    color=p.text,
                                    expand=True,
                                ),
                            ],
                        ),
                    ),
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
                    self.vehicle_button,
                    self.vehicle_hint,
                    ft.Row(
                        spacing=12,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            self.quantity_drop,
                            ft.Text(
                                "Choose how many units of this car you want to rent.",
                                size=10,
                                color=p.muted,
                                expand=True,
                            ),
                        ],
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

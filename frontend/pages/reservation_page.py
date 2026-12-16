"""The client's create-reservation screen."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Callable

import flet as ft

from utils.notify import close_dialog, show_snack
from components.dialogs import confirm_payment, payment_account_label

from assets.styles import AppTheme
from components.page_header import PageHeader
from components.reservation_form import ReservationForm, license_error, phone_error
from components.sidebar import Sidebar
from components.summary_card import BookingSummaryCard
from utils.models import ReservationDraft
from utils.pricing import PriceBreakdown, PricingCalculator
from utils.models import ADD_ONS, PICKUP_CITY, VEHICLES, Vehicle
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
            saved_phone = "".join(
                ch for ch in str(self.current_user.get("phone") or "") if ch.isdigit()
            )
            if saved_phone.startswith("09") and len(saved_phone) == 11:
                saved_phone = "+63" + saved_phone[1:]
            self.draft.driver_phone = saved_phone
        self.form: ReservationForm | None = None
        self.summary: BookingSummaryCard | None = None

    def _dialog_width(self, width: int) -> int:
        """Shrink a dialog so it fits the current window width at any size."""
        page_width = int(self.page.width or 1280)
        return max(196, min(width, page_width - 144))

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
                        "Pay online via GCash or credit/debit card (demo mode, no real charge), or pay cash at the Tagum City pick-up point.",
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
            page=self.page,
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
                category=", ".join(car.get("categories") or [car.get("category", "Car")]),
                transmission=car.get("transmission", "Automatic"),
                seats=f"{car.get('seats', 5)} seats",
                price=money_value(car.get("price_per_day", 0)),
                rating=str(car.get("rating", 0)),
                vehicle_id=int(car["id"]),
                status=str(car.get("status") or ("available" if car.get("is_available", True) else "unavailable")).lower(),
                available_units=int(car.get("available_units", car.get("quantity", 1) if car.get("is_available", True) else 0) or 0),
                quantity=int(car.get("quantity") or 1),
                plate_number=str(car.get("plate_number") or ""),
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
        breakdown = self.pricing.calculate(draft.vehicle, draft.days, draft.addons, draft.quantity)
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
            phone_message = phone_error(draft.driver_phone)
            license_message = license_error(draft.driver_license_no)
            self.form.set_name_error(
                "Please enter the driver's full name" if name_missing else None
            )
            self.form.set_phone_error(phone_message)
            self.form.set_license_error(license_message)
            self.page.update()
            if name_missing or phone_message or license_message:
                return
            vehicle = draft.vehicle
            if vehicle.status != "available" or int(vehicle.available_units or 0) <= 0:
                self._show_error(f"This car is currently {vehicle.status}. Choose an available car.")
                return
            if draft.quantity > int(vehicle.available_units or 0):
                self._show_error(
                    f"Only {vehicle.available_units} unit(s) of this car are available."
                )
                return

        breakdown = self.pricing.calculate(draft.vehicle, draft.days, draft.addons, draft.quantity)
        if self.api is None:
            self._show_receipt(draft, breakdown, None)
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
                    "quantity": draft.quantity,
                    "start_date": pickup,
                    "end_date": dropoff,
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
        self._show_receipt(draft, breakdown, reservation)

    @staticmethod
    def _to_iso(value: str) -> str:
        for format_string in ("%b %d, %Y", "%Y-%m-%d"):
            try:
                return datetime.strptime(value.strip(), format_string).date().isoformat()
            except ValueError:
                continue
        raise ValueError(value)

    def _show_error(self, message: str) -> None:
        show_snack(self.page, message)

    # ----- receipt and static online payment -----

    @staticmethod
    def _receipt_row(
        p,
        label: str,
        value: str,
        bold: bool = False,
        value_color: str | None = None,
    ) -> ft.Row:
        return ft.Row(
            vertical_alignment=ft.CrossAxisAlignment.START,
            controls=[
                ft.Text(label, size=11, color=p.muted, width=128),
                ft.Text(
                    value,
                    size=11 if not bold else 12,
                    weight=ft.FontWeight.BOLD if bold else ft.FontWeight.NORMAL,
                    color=value_color or p.text,
                    expand=True,
                ),
            ],
        )

    def _show_receipt(
        self,
        draft: ReservationDraft,
        breakdown: PriceBreakdown,
        reservation: dict[str, Any] | None,
        payment: dict[str, Any] | None = None,
    ) -> None:
        """Show a receipt-style dialog after a reservation or payment."""
        p = self.theme.palette
        reservation = reservation or {}
        reference = str(reservation.get("reference") or "PREVIEW")
        total = money_value(reservation.get("total_price")) if reservation.get("total_price") is not None else breakdown.total
        car = reservation.get("car") or {}
        vehicle_name = f"{car.get('brand', '')} {car.get('model', '')}".strip() or draft.vehicle.name
        plate = str(car.get("plate_number") or "").strip()
        addon_labels = [addon.label for addon in ADD_ONS if addon.key in draft.addons]
        paid = money_value(reservation.get("amount_paid")) if reservation else 0
        is_paid = (payment is not None) or (paid >= total and total > 0)
        is_cancelled = str(reservation.get("status", "")).lower() == "cancelled"
        can_pay = (
            payment is None
            and self.api is not None
            and bool(reservation.get("id"))
            and not is_paid
            and not is_cancelled
            and total > 0
        )
        issued = datetime.now().strftime("%b %d, %Y %I:%M %p")
        pickup_city = reservation.get("pickup_city") or PICKUP_CITY

        if is_cancelled:
            status_text, status_fg = "CANCELLED", "#B45D4A"
        elif is_paid:
            status_text, status_fg = "PAID", p.muted
        else:
            status_text, status_fg = "UNPAID", "#9B6A10"
        status_bg = p.soft

        lines: list[ft.Control] = [
            ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Text("OFFICIAL RECEIPT", size=10, weight=ft.FontWeight.BOLD, color=p.muted),
                    ft.Container(
                        padding=ft.Padding.symmetric(horizontal=8, vertical=3),
                        bgcolor=status_bg,
                        border_radius=6,
                        content=ft.Text(status_text, size=9, weight=ft.FontWeight.BOLD, color=status_fg),
                    ),
                ],
            ),
            self._receipt_row(p, "Receipt no.", reference, bold=True, value_color=p.primary),
            self._receipt_row(p, "Issued", issued),
            ft.Divider(height=1, color=p.border),
            self._receipt_row(p, "Customer", draft.driver_name or "DriveEase member"),
            self._receipt_row(p, "Contact", draft.driver_phone or "—"),
            self._receipt_row(p, "Vehicle", f"{vehicle_name}{f' · {plate}' if plate else ''}"),
            self._receipt_row(p, "Units", f"{draft.quantity} unit(s)"),
            self._receipt_row(p, "Pick-up", f"{pickup_city}\n{draft.pickup_date} · {draft.pickup_time}"),
            self._receipt_row(p, "Return", f"{pickup_city}\n{draft.dropoff_date} · {draft.dropoff_time}"),
            self._receipt_row(p, "Add-ons", ", ".join(addon_labels) or "None"),
            ft.Divider(height=1, color=p.border),
            self._receipt_row(p, f"Base rental ({draft.quantity} unit(s) × {breakdown.days} × {money(draft.vehicle.price)})", money(breakdown.base)),
            self._receipt_row(p, "Add-ons", money(breakdown.addons)),
            self._receipt_row(p, "VAT (12%)", money(breakdown.taxes)),
            self._receipt_row(p, "Total amount", money(total), bold=True),
        ]
        if payment is not None:
            method_label = str(payment.get("method", "")).replace("_", " ").title() or "Online"
            lines.extend([
                ft.Divider(height=1, color=p.border),
                self._receipt_row(p, "Payment method", f"{method_label} (online)"),
                self._receipt_row(p, "Payment reference", str(payment.get("transaction_reference") or "—")),
                self._receipt_row(p, "Amount paid", money(money_value(payment.get("amount") or total)), bold=True, value_color=p.primary),
            ])
        elif is_paid:
            lines.extend([
                ft.Divider(height=1, color=p.border),
                self._receipt_row(p, "Amount paid", money(paid), bold=True, value_color=p.primary),
            ])
        elif is_cancelled:
            lines.extend([
                self._receipt_row(p, "Status", "Cancelled · no payment due", bold=True, value_color="#B45D4A"),
            ])
        else:
            lines.extend([
                self._receipt_row(p, "Balance due", money(max(0, total - paid)), bold=True, value_color="#9B6A10"),
                ft.Text(
                    "Online payment is in demo mode. No real money is charged.",
                    size=9.5,
                    color=p.muted,
                ),
            ])

        receipt = ft.Container(
            padding=14,
            bgcolor=p.soft,
            border=ft.Border.all(1, p.border),
            border_radius=12,
            content=ft.Column(tight=True, spacing=7, controls=lines),
        )
        actions: list[ft.Control] = []
        if can_pay:
            actions.append(ft.FilledButton(
                "Pay online",
                icon=ft.Icons.PAYMENT,
                on_click=lambda _e: self._open_payment_dialog(draft, breakdown, reservation),
                style=ft.ButtonStyle(bgcolor=p.accent, color=p.on_accent),
            ))
        actions.append(ft.TextButton(
            "Done",
            on_click=lambda _e: close_dialog(self.page),
        ))

        self.page.show_dialog(ft.AlertDialog(
            modal=True,
            scrollable=True,
            bgcolor=p.card_bg,
            shape=ft.RoundedRectangleBorder(radius=18),
            title=ft.Row(
                spacing=10,
                controls=[
                    ft.Icon(ft.Icons.CHECK_CIRCLE, color=p.primary, size=28),
                    ft.Text("Reservation Confirmed!", weight=ft.FontWeight.BOLD, color=p.text),
                ],
            ),
            content=ft.Container(
                width=self._dialog_width(460),
                content=receipt,
            ),
            actions=actions,
        ))

    def _open_payment_dialog(
        self,
        draft: ReservationDraft,
        breakdown: PriceBreakdown,
        reservation: dict[str, Any],
    ) -> None:
        """Static online payment: records the payment without a real gateway."""
        p = self.theme.palette
        total = money_value(reservation.get("total_price") or breakdown.total)
        close_dialog(self.page)

        method = ft.Dropdown(
            expand=True,
            label="Payment method",
            value="gcash",
            options=[
                ft.dropdown.Option("gcash", "GCash"),
                ft.dropdown.Option("card", "Credit / Debit card"),
            ],
            text_size=12,
            height=52,
            border=ft.InputBorder.NONE,
            border_radius=8,
            filled=True,
            fill_color=p.soft,
            color=p.text,
        )
        error_text = ft.Text("", size=10, color="#B45D4A")
        fields_holder = ft.Column(tight=True, spacing=8, horizontal_alignment=ft.CrossAxisAlignment.STRETCH, controls=[])
        inputs: dict[str, ft.TextField] = {}

        def show_error(message: str) -> None:
            error_text.value = message
            try:
                if error_text.page is not None:
                    error_text.update()
            except RuntimeError:
                pass

        def field(label: str, hint: str, key: str) -> ft.TextField:
            text_field = ft.TextField(
                label=label,
                hint_text=hint,
                text_size=12,
                height=50,
                border_radius=8,
                filled=True,
                fill_color=p.soft,
                border_color=p.border,
                color=p.text,
            )
            inputs[key] = text_field
            return text_field

        def build_fields() -> list[ft.Control]:
            inputs.clear()
            if method.value == "card":
                return [
                    field("Card number", "4242 4242 4242 4242", "card_number"),
                    field("Name on card", "JUAN DELA CRUZ", "card_name"),
                    ft.Row(spacing=8, controls=[
                        ft.Container(expand=True, content=field("Expiry (MM/YY)", "12/28", "expiry")),
                        ft.Container(expand=True, content=field("CVV", "123", "cvv")),
                    ]),
                ]
            return [field("GCash mobile number", "09XX XXX XXXX", "phone")]

        def refresh_fields(event: ft.ControlEvent | None = None) -> None:
            selected = getattr(event, "data", None)
            if selected:
                method.value = selected
            fields_holder.controls = build_fields()
            error_text.value = ""
            try:
                if fields_holder.page is not None:
                    fields_holder.update()
            except RuntimeError:
                # Called before the dialog is shown; the values render on open.
                pass

        method.on_select = refresh_fields
        refresh_fields()

        def pay(_event: ft.ControlEvent) -> None:
            method_value = method.value or "gcash"
            error_text.value = ""
            payload: dict[str, Any] = {
                "reservation_id": int(reservation["id"]),
                "method": method_value,
            }
            if method_value == "card":
                number = "".join(ch for ch in (inputs["card_number"].value or "") if ch.isdigit())
                if not (13 <= len(number) <= 19):
                    show_error("Enter a valid card number (13 to 19 digits).")
                    return
                if not (inputs["card_name"].value or "").strip():
                    show_error("Enter the name on the card.")
                    return
                expiry = (inputs["expiry"].value or "").strip()
                month = expiry.split("/")[0] if "/" in expiry else ""
                if not (len(expiry) == 5 and expiry[2] == "/" and month.isdigit() and 1 <= int(month) <= 12 and expiry[3:].isdigit()):
                    show_error("Enter the card expiry date as MM/YY.")
                    return
                cvv = "".join(ch for ch in (inputs["cvv"].value or "") if ch.isdigit())
                if len(cvv) not in (3, 4):
                    show_error("Enter the 3-digit CVV.")
                    return
                payload.update({
                    "card_number": number,
                    "card_name": (inputs["card_name"].value or "").strip(),
                    "card_expiry": expiry,
                    "card_cvv": cvv,
                })
            else:
                phone = "".join(ch for ch in (inputs["phone"].value or "") if ch.isdigit())
                if not (len(phone) == 11 and phone.startswith("09")):
                    show_error("Enter a valid GCash mobile number (09XXXXXXXXX).")
                    return
                payload["gcash_phone"] = phone

            def send_payment() -> None:
                try:
                    payment = self.api.pay_online(payload)
                except ApiError as exc:
                    show_error(str(exc))
                    return
                updated = dict(reservation)
                updated["amount_paid"] = money_value(reservation.get("amount_paid") or 0) + money_value(payment.get("amount") or total)
                updated["payment_status"] = "paid"
                close_dialog(self.page)
                self._show_receipt(draft, breakdown, updated, payment=payment)

            confirm_payment(
                self.page,
                amount_text=money(total),
                account_text=payment_account_label(payload),
                colors={
                    "card": p.card_bg, "text": p.text, "muted": p.muted,
                    "accent": p.accent, "on_accent": p.on_accent,
                },
                on_confirm=send_payment,
            )

        content: list[ft.Control] = [
            ft.Container(
                padding=10,
                bgcolor=p.soft,
                border_radius=10,
                content=ft.Row(
                    spacing=8,
                    vertical_alignment=ft.CrossAxisAlignment.START,
                    controls=[
                        ft.Icon(ft.Icons.INFO_OUTLINE, size=16, color=p.muted),
                        ft.Text(
                            "Demo payment only. This is a static payment screen with no real payment gateway, so no money is charged.",
                            size=10,
                            color=p.muted,
                            expand=True,
                        ),
                    ],
                ),
            ),
            ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Text("Amount due", size=11, color=p.muted),
                    ft.Text(money(total), size=16, weight=ft.FontWeight.BOLD, color=p.text),
                ],
            ),
            method,
            fields_holder,
            error_text,
        ]
        self.page.show_dialog(ft.AlertDialog(
            modal=True,
            scrollable=True,
            bgcolor=p.card_bg,
            shape=ft.RoundedRectangleBorder(radius=18),
            title=ft.Text("Online payment", weight=ft.FontWeight.BOLD, color=p.text),
            content=ft.Container(
                width=self._dialog_width(430),
                content=ft.Column(tight=True, spacing=10, horizontal_alignment=ft.CrossAxisAlignment.STRETCH, controls=content),
            ),
            actions=[
                ft.TextButton("Cancel", on_click=lambda _e: close_dialog(self.page)),
                ft.FilledButton(
                    f"Pay {money(total)}",
                    on_click=pay,
                    style=ft.ButtonStyle(bgcolor=p.accent, color=p.on_accent),
                ),
            ],
        ))

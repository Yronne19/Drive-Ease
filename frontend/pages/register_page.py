"""Modern, responsive backend-connected customer registration screen."""

from __future__ import annotations

from typing import Callable

import flet as ft

from assets.styles import AppTheme
from components.hover_button import HoverButton
from services.api_client import ApiClient, ApiError

BRAND_DARK = "#052A21"
BRAND_MID = "#0D4436"
BRAND_LIME = "#C9F25E"
BRAND_ON_DARK = "#F2F7F3"
BRAND_MUTED_DARK = "#A9C2B8"


class RegisterPage:
    TITLE = "DriveEase | Create account"

    def __init__(
        self,
        page: ft.Page,
        api: ApiClient,
        on_registered: Callable[[dict], None],
        on_login: Callable[[], None],
        on_home: Callable[[], None],
        theme: AppTheme | None = None,
    ) -> None:
        self.page, self.api = page, api
        self.on_registered, self.on_login, self.on_home = on_registered, on_login, on_home
        self.theme = theme or AppTheme()
        self.fields: dict[str, ft.TextField] = {}
        self.message: ft.Text | None = None
        self._busy = False
        self._sync_palette()

    def _sync_palette(self) -> None:
        p = self.theme.palette
        self.BG_GRADIENT = (p.page_bg, p.soft)
        self.ACCENT = p.primary
        self.ACCENT_HOVER = "#2D9B74" if not self.theme.is_dark else "#5CE0AE"
        self.TEXT, self.MUTED = p.text, p.muted
        self.CARD_BG, self.CARD_BORDER = p.card_bg, p.border
        self.SOFT_BG = p.soft

    def _toggle_theme(self, _event: ft.ControlEvent | None = None) -> None:
        saved = {k: f.value for k, f in self.fields.items() if k not in {"password", "confirm_password"}}
        self.theme.toggle()
        self._sync_palette()
        self.page.controls.clear()
        self.mount()
        for key, val in saved.items():
            if key in self.fields and val:
                self.fields[key].value = val
        self.page.update()

    def _field(self, key: str, label: str, hint: str, icon: str, password: bool = False) -> ft.TextField:
        field = ft.TextField(
            label=label,
            hint_text=hint,
            prefix_icon=icon,
            password=password,
            can_reveal_password=password,
            on_submit=self._submit,
            border={
                ft.ControlState.DEFAULT: ft.OutlineInputBorder(
                    border_radius=12,
                    side=ft.BorderSide(color=self.CARD_BORDER),
                ),
                ft.ControlState.FOCUSED: ft.OutlineInputBorder(
                    border_radius=12,
                    side=ft.BorderSide(width=1.5, color=self.ACCENT),
                ),
            },
            bgcolor=self.SOFT_BG,
            color=self.TEXT,
            cursor_color=self.ACCENT,
            label_style=ft.TextStyle(color=self.MUTED, size=12),
            text_style=ft.TextStyle(color=self.TEXT, size=13.5),
            hint_style=ft.TextStyle(color=self.MUTED, size=12),
            error_style=ft.TextStyle(color="#B45D4A", size=11.5),
        )
        self.fields[key] = field
        return field

    def _submit(self, _event: ft.ControlEvent | None = None) -> None:
        if self._busy:
            return
        values = {key: (field.value or "").strip() for key, field in self.fields.items()}
        for field in self.fields.values():
            field.error_text = None
        if len(values["full_name"]) < 2:
            self.fields["full_name"].error_text = "Enter your full name"
        if "@" not in values["email"] or len(values["email"]) < 5:
            self.fields["email"].error_text = "Enter a valid email"
        if len(values["password"]) < 8:
            self.fields["password"].error_text = "Use at least 8 characters"
        if values["password"] != values["confirm_password"]:
            self.fields["confirm_password"].error_text = "Passwords do not match"
        if any(field.error_text for field in self.fields.values()):
            self.page.update()
            return
        self._busy = True
        if self.message is not None:
            self.message.value = "Creating your DriveEase account..."
            self.message.color = self.MUTED
        self.page.update()
        try:
            user = self.api.register(values["full_name"], values["email"], values["password"], values["phone"])
        except ApiError as exc:
            self._busy = False
            if self.message is not None:
                self.message.value = str(exc)
                self.message.color = "#B45D4A"
            self.page.update()
            return
        self._busy = False
        self.on_registered(user)

    def _brand_panel(self) -> ft.Container:
        perks = (
            ("Instant date-aware booking", "See real-time vehicle availability before you reserve."),
            ("Flexible PH payment options", "Pay online via GCash or credit/debit card, or pay cash at the Tagum City pick-up point."),
            ("Manage trips in one place", "Edit upcoming reservations, view receipts, and earn reward points."),
        )
        return ft.Container(
            expand=5,
            padding=38,
            gradient=ft.LinearGradient(
                begin=ft.Alignment(-1, -1),
                end=ft.Alignment(1, 1),
                colors=[BRAND_DARK, BRAND_MID],
            ),
            content=ft.Column(
                expand=True,
                spacing=18,
                controls=[
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Container(
                                padding=ft.Padding.symmetric(horizontal=12, vertical=6),
                                bgcolor="#164A3B",
                                border_radius=20,
                                content=ft.Text("NEW CUSTOMER ACCOUNT", size=10, weight=ft.FontWeight.W_700, color=BRAND_LIME),
                            ),
                            ft.IconButton(
                                icon=ft.Icons.LIGHT_MODE_OUTLINED if self.theme.is_dark else ft.Icons.DARK_MODE_OUTLINED,
                                icon_color=BRAND_ON_DARK,
                                icon_size=18,
                                tooltip="Toggle theme",
                                on_click=self._toggle_theme,
                            ),
                        ],
                    ),
                    ft.Container(expand=True),
                    ft.Text("Drive Ease", size=34, weight=ft.FontWeight.BOLD, color=BRAND_ON_DARK),
                    ft.Text(
                        "Hit the Philippine roads in minutes.",
                        size=22,
                        weight=ft.FontWeight.W_600,
                        color=BRAND_LIME,
                    ),
                    ft.Text(
                        "Create your free DriveEase account to browse verified vehicles, reserve in Tagum City, and track every booking.",
                        size=12.5,
                        color=BRAND_MUTED_DARK,
                    ),
                    ft.Container(height=6),
                    *[
                        ft.Container(
                            padding=12,
                            bgcolor="#123D31",
                            border_radius=12,
                            border=ft.Border.all(1, "#1D5445"),
                            content=ft.Row(
                                spacing=12,
                                controls=[
                                    ft.Icon(ft.Icons.DIRECTIONS_CAR_FILLED, color=BRAND_LIME, size=18),
                                    ft.Column(
                                        spacing=2,
                                        expand=True,
                                        controls=[
                                            ft.Text(title, size=12, weight=ft.FontWeight.W_600, color=BRAND_ON_DARK),
                                            ft.Text(desc, size=10.5, color=BRAND_MUTED_DARK),
                                        ],
                                    ),
                                ],
                            ),
                        )
                        for title, desc in perks
                    ],
                    ft.Container(expand=True),
                    ft.TextButton(
                        "← Back to landing page",
                        on_click=lambda _e: self.on_home(),
                        style=ft.ButtonStyle(color=BRAND_MUTED_DARK, padding=0),
                    ),
                ],
            ),
        )

    def _card(self) -> ft.Container:
        self._field("full_name", "Full name", "Juan Dela Cruz", ft.Icons.PERSON_OUTLINE)
        self._field("email", "Email address", "juan@example.ph", ft.Icons.MAIL_OUTLINE)
        self._field("phone", "Mobile number (optional)", "0917 123 4567", ft.Icons.PHONE_OUTLINED)
        self._field("password", "Password", "At least 8 characters", ft.Icons.LOCK_OUTLINE, password=True)
        self._field("confirm_password", "Confirm password", "Repeat your password", ft.Icons.LOCK_RESET, password=True)
        self.message = ft.Text("", size=12, color=self.MUTED, text_align=ft.TextAlign.CENTER)
        is_compact = (self.page.width or 1200) < 900

        header_row = ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            controls=[
                ft.Column(
                    spacing=3,
                    controls=[
                        ft.Text("Create your account", size=25, weight=ft.FontWeight.BOLD, color=self.TEXT),
                        ft.Text("Start your next journey with DriveEase PH.", size=12.5, color=self.MUTED),
                    ],
                ),
                *(
                    [
                        ft.IconButton(
                            icon=ft.Icons.LIGHT_MODE_OUTLINED if self.theme.is_dark else ft.Icons.DARK_MODE_OUTLINED,
                            icon_color=self.MUTED,
                            tooltip="Toggle theme",
                            on_click=self._toggle_theme,
                        )
                    ]
                    if is_compact
                    else []
                ),
            ],
        )

        return ft.Container(
            width=max(300, min(480, int(self.page.width or 1200) - 48)),
            padding=30,
            bgcolor=self.CARD_BG,
            border=ft.Border.all(1, self.CARD_BORDER),
            border_radius=20,
            shadow=ft.BoxShadow(blur_radius=28, spread_radius=0, color="#14000000", offset=ft.Offset(0, 10)),
            content=ft.Column(
                tight=True,
                spacing=12,
                controls=[
                    header_row,
                    ft.Container(height=2),
                    self.fields["full_name"],
                    self.fields["email"],
                    self.fields["phone"],
                    ft.ResponsiveRow(
                        spacing=10,
                        controls=[
                            ft.Container(col={"xs": 8.7, "sm": 8.7}, content=self.fields["password"]),
                            ft.Container(col={"xs": 8.7, "sm": 8.7}, content=self.fields["confirm_password"]),
                        ],
                    ),
                    self.message,
                    HoverButton(
                        "Create account →",
                        on_click=self._submit,
                        bgcolor=self.ACCENT,
                        hover_bgcolor=self.ACCENT_HOVER,
                        text_color=self.theme.palette.on_primary,
                        radius=10,
                        height=46,
                        font_size=14,
                    ).build(),
                    ft.Divider(height=1, color=self.CARD_BORDER),
                    ft.Row(
                        alignment=ft.MainAxisAlignment.CENTER,
                        spacing=4,
                        controls=[
                            ft.Text("Already have an account?", size=12, color=self.MUTED),
                            ft.TextButton("Log in", on_click=lambda _e: self.on_login()),
                        ],
                    ),
                    *(
                        [
                            ft.Row(
                                alignment=ft.MainAxisAlignment.CENTER,
                                controls=[ft.TextButton("Back to home", on_click=lambda _e: self.on_home())],
                            )
                        ]
                        if is_compact
                        else []
                    ),
                ],
            ),
        )

    def mount(self) -> None:
        self.page.title = self.TITLE
        self.page.padding = 0
        self.theme.apply(self.page)
        self.page.add(self.build())
        self.page.update()

    def build(self) -> ft.Control:
        is_compact = (self.page.width or 1200) < 900
        if is_compact:
            return ft.Container(
                expand=True,
                alignment=ft.Alignment(0, 0),
                padding=20,
                gradient=ft.LinearGradient(
                    begin=ft.Alignment(-1, -1),
                    end=ft.Alignment(1, 1),
                    colors=list(self.BG_GRADIENT),
                ),
                content=ft.Column(
                    expand=True,
                    alignment=ft.MainAxisAlignment.CENTER,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    scroll=ft.ScrollMode.AUTO,
                    controls=[self._card()],
                ),
            )
        return ft.Row(
            expand=True,
            spacing=0,
            controls=[
                self._brand_panel(),
                ft.Container(
                    expand=6,
                    alignment=ft.Alignment(0, 0),
                    padding=28,
                    gradient=ft.LinearGradient(
                        begin=ft.Alignment(-1, -1),
                        end=ft.Alignment(1, 1),
                        colors=list(self.BG_GRADIENT),
                    ),
                    content=ft.Column(
                        expand=True,
                        alignment=ft.MainAxisAlignment.CENTER,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        scroll=ft.ScrollMode.AUTO,
                        controls=[self._card()],
                    ),
                ),
            ],
        )

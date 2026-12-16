"""Modern, responsive backend-connected login screen for DriveEase PH."""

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


class LoginPage:
    TITLE = "DriveEase | Log in"

    def __init__(
        self,
        page: ft.Page,
        api: ApiClient,
        on_logged_in: Callable[[dict], None],
        on_register: Callable[[], None],
        on_home: Callable[[], None],
        theme: AppTheme | None = None,
    ) -> None:
        self.page = page
        self.api = api
        self.on_logged_in = on_logged_in
        self.on_register = on_register
        self.on_home = on_home
        self.theme = theme or AppTheme()
        self.email: ft.TextField | None = None
        self.password: ft.TextField | None = None
        self.message: ft.Text | None = None
        self._busy = False
        self._sync_palette()

    def _sync_palette(self) -> None:
        p = self.theme.palette
        self.BG_GRADIENT = (p.page_bg, p.soft)
        self.ACCENT = p.primary
        self.ACCENT_HOVER = "#2D9B74" if not self.theme.is_dark else "#5CE0AE"
        self.ACCENT_TEXT = p.on_primary
        self.TEXT, self.MUTED = p.text, p.muted
        self.CARD_BG, self.CARD_BORDER = p.card_bg, p.border
        self.SOFT_BG = p.soft

    def _toggle_theme(self, _event: ft.ControlEvent | None = None) -> None:
        saved_email = self.email.value if self.email else ""
        self.theme.toggle()
        self._sync_palette()
        self.page.controls.clear()
        self.mount()
        if self.email is not None and saved_email:
            self.email.value = saved_email
            self.page.update()

    def _field(self, label: str, hint: str, icon: str, password: bool = False) -> ft.TextField:
        return ft.TextField(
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

    def _submit(self, _event: ft.ControlEvent | None = None) -> None:
        if self._busy or self.email is None or self.password is None:
            return
        email = (self.email.value or "").strip()
        password = self.password.value or ""
        self.email.error_text = "Enter your email address" if not email else None
        self.password.error_text = "Enter your password" if not password else None
        if not email or not password:
            self.page.update()
            return
        self._busy = True
        if self.message is not None:
            self.message.value = "Signing in to DriveEase..."
            self.message.visible = True
            self.message.color = self.MUTED
        self.page.update()
        try:
            user = self.api.login(email, password)
        except ApiError as exc:
            self._busy = False
            if self.message is not None:
                self.message.value = str(exc)
                self.message.visible = True
                self.message.color = "#B45D4A"
            self.page.update()
            return
        self._busy = False
        self.on_logged_in(user)

    def _brand_panel(self) -> ft.Container:
        highlights = (
            ("Live fleet availability", "Reserve sedans, SUVs, and vans across Tagum City."),
            ("Transparent PHP billing", "12% VAT breakdown, Cash, GCash, and Card."),
            ("Role-based workspaces", "Dedicated desks for customers, rental staff, and admins."),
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
                                content=ft.Text("DRIVEEASE PHILIPPINES", size=10, weight=ft.FontWeight.W_700, color=BRAND_LIME),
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
                        "One rental desk for every trip.",
                        size=22,
                        weight=ft.FontWeight.W_600,
                        color=BRAND_LIME,
                    ),
                    ft.Text(
                        "Sign in with your customer, staff, or administrator account to manage bookings, handovers, and payments.",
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
                                    ft.Icon(ft.Icons.CHECK_CIRCLE_OUTLINE, color=BRAND_LIME, size=18),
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
                        for title, desc in highlights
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
        self.email = self._field("Email address", "you@driveease.ph", ft.Icons.MAIL_OUTLINE)
        self.password = self._field("Password", "Enter your password", ft.Icons.LOCK_OUTLINE, password=True)
        self.message = ft.Text("", size=12, color=self.MUTED, text_align=ft.TextAlign.CENTER, visible=False)
        is_compact = (self.page.width or 1200) < 900

        header_row = ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            controls=[
                ft.Column(
                    spacing=3,
                    controls=[
                        ft.Text("Welcome back", size=26, weight=ft.FontWeight.BOLD, color=self.TEXT),
                        ft.Text("Log in to open your DriveEase workspace.", size=12.5, color=self.MUTED),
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

        login_button = HoverButton(
            "Log in →",
            on_click=self._submit,
            bgcolor=self.ACCENT,
            hover_bgcolor=self.ACCENT_HOVER,
            text_color=self.ACCENT_TEXT,
            radius=10,
            height=46,
            font_size=14,
        ).build()
        login_button.expand = True

        return ft.Container(
            width=max(300, min(430, int(self.page.width or 1200) - 48)),
            padding=32,
            bgcolor=self.CARD_BG,
            border=ft.Border.all(1, self.CARD_BORDER),
            border_radius=20,
            shadow=ft.BoxShadow(blur_radius=28, spread_radius=0, color="#14000000", offset=ft.Offset(0, 10)),
            content=ft.Column(
                tight=True,
                spacing=14,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                controls=[
                    header_row,
                    ft.Container(height=2),
                    self.email,
                    self.password,
                    self.message,
                    ft.Container(height=2),
                    ft.Row(controls=[login_button]),
                    ft.Container(height=2),
                    ft.Divider(height=1, color=self.CARD_BORDER),
                    ft.Row(
                        alignment=ft.MainAxisAlignment.CENTER,
                        spacing=4,
                        controls=[
                            ft.Text("New to DriveEase?", size=12, color=self.MUTED),
                            ft.TextButton("Create an account", on_click=lambda _e: self.on_register()),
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
                    padding=32,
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

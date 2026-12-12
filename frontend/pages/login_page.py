"""Backend-connected login screen."""

from __future__ import annotations

from typing import Callable

import flet as ft

from assets.styles import AppTheme
from components.hover_button import HoverButton
from services.api_client import ApiClient, ApiError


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
        self.BACKGROUND = (p.page_bg, p.soft)
        self.ACCENT = p.primary
        self.ACCENT_HOVER = "#2D9B74" if not self.theme.is_dark else "#5CE0AE"
        self.ACCENT_TEXT = p.on_primary
        self.TEXT, self.MUTED = p.text, p.muted
        self.CARD_BG, self.CARD_BORDER = p.card_bg, p.border

    def _field(self, label: str, hint: str, icon: str, password: bool = False) -> ft.TextField:
        return ft.TextField(
            label=label, hint_text=hint, prefix_icon=icon,
            password=password, can_reveal_password=password,
            border={
                ft.ControlState.DEFAULT: ft.OutlineInputBorder(
                    border_radius=12,
                    side=ft.BorderSide(color=self.CARD_BORDER),
                ),
                ft.ControlState.FOCUSED: ft.OutlineInputBorder(
                    border_radius=12,
                    side=ft.BorderSide(color=self.ACCENT),
                ),
            },
            bgcolor=self.CARD_BG,
            color=self.TEXT, cursor_color=self.ACCENT,
            label_style=ft.TextStyle(color=self.MUTED, size=13),
            text_style=ft.TextStyle(color=self.TEXT, size=14),
            hint_style=ft.TextStyle(color=self.MUTED, size=13),
            error_style=ft.TextStyle(color="#B45D4A", size=12),
        )

    def _submit(self, _event: ft.ControlEvent | None = None) -> None:
        if self._busy or self.email is None or self.password is None:
            return
        email, password = (self.email.value or "").strip(), self.password.value or ""
        self.email.error_text = "Enter your email" if not email else None
        self.password.error_text = "Enter your password" if not password else None
        if not email or not password:
            self.page.update()
            return
        self._busy = True
        self.message.value, self.message.color = "Signing in...", self.MUTED
        self.page.update()
        try:
            user = self.api.login(email, password)
        except ApiError as exc:
            self._busy = False
            self.message.value, self.message.color = str(exc), "#B45D4A"
            self.page.update()
            return
        self.on_logged_in(user)

    def _card(self) -> ft.Container:
        self.email = self._field("Email", "you@driveease.com", ft.Icons.MAIL_OUTLINE)
        self.password = self._field("Password", "Your password", ft.Icons.LOCK_OUTLINE, password=True)
        self.message = ft.Text("", size=12, color=self.MUTED, text_align=ft.TextAlign.CENTER)
        return ft.Container(
            width=430, padding=34, bgcolor=self.CARD_BG,
            border=ft.Border.all(1, self.CARD_BORDER), border_radius=22,
            content=ft.Column(tight=True, spacing=15, controls=[
                ft.Text("Welcome back", size=26, weight=ft.FontWeight.BOLD, color=self.TEXT),
                ft.Text("Log in to open your rental desk.", size=13, color=self.MUTED),
                ft.Container(height=3), self.email, self.password, self.message,
                HoverButton("Log in", on_click=self._submit, bgcolor=self.ACCENT,
                    hover_bgcolor=self.ACCENT_HOVER, text_color=self.ACCENT_TEXT,
                    radius=10, height=46, font_size=14).build(),
                ft.Row(alignment=ft.MainAxisAlignment.CENTER, controls=[
                    ft.Text("New to DriveEase?", size=12, color=self.MUTED),
                    ft.TextButton("Create an account", on_click=lambda _e: self.on_register()),
                ]),
                ft.Row(alignment=ft.MainAxisAlignment.CENTER, controls=[
                    ft.TextButton("Back to home", on_click=lambda _e: self.on_home())
                ]),
            ]),
        )

    def mount(self) -> None:
        self.page.title, self.page.padding = self.TITLE, 0
        self.theme.apply(self.page)
        self.page.add(self.build())
        self.page.update()

    def build(self) -> ft.Container:
        return ft.Container(expand=True, alignment=ft.Alignment(0, 0), padding=24,
            gradient=ft.LinearGradient(begin=ft.Alignment(-1, -1), end=ft.Alignment(1, 1), colors=list(self.BACKGROUND)),
            content=self._card())

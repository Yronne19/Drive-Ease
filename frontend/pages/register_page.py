"""Backend-connected customer registration screen."""

from __future__ import annotations

from typing import Callable

import flet as ft

from assets.styles import AppTheme
from components.hover_button import HoverButton
from services.api_client import ApiClient, ApiError


class RegisterPage:
    TITLE = "DriveEase | Create account"

    def __init__(self, page: ft.Page, api: ApiClient, on_registered: Callable[[dict], None],
                 on_login: Callable[[], None], on_home: Callable[[], None], theme: AppTheme | None = None) -> None:
        self.page, self.api = page, api
        self.on_registered, self.on_login, self.on_home = on_registered, on_login, on_home
        self.theme = theme or AppTheme()
        self.fields: dict[str, ft.TextField] = {}
        self.message: ft.Text | None = None
        self._busy = False
        self._sync_palette()

    def _sync_palette(self) -> None:
        p = self.theme.palette
        self.BACKGROUND, self.ACCENT = (p.page_bg, p.soft), p.primary
        self.ACCENT_HOVER, self.TEXT, self.MUTED = ("#2D9B74" if not self.theme.is_dark else "#5CE0AE"), p.text, p.muted
        self.CARD_BG, self.CARD_BORDER = p.card_bg, p.border

    def _field(self, key: str, label: str, hint: str, icon: str, password: bool = False) -> ft.TextField:
        field = ft.TextField(label=label, hint_text=hint, prefix_icon=icon,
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
            bgcolor=self.CARD_BG, color=self.TEXT, cursor_color=self.ACCENT,
            label_style=ft.TextStyle(color=self.MUTED, size=13),
            text_style=ft.TextStyle(color=self.TEXT, size=14), hint_style=ft.TextStyle(color=self.MUTED, size=13),
            error_style=ft.TextStyle(color="#B45D4A", size=12))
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
        if "@" not in values["email"]:
            self.fields["email"].error_text = "Enter a valid email"
        if len(values["password"]) < 8:
            self.fields["password"].error_text = "Use at least 8 characters"
        if values["password"] != values["confirm_password"]:
            self.fields["confirm_password"].error_text = "Passwords do not match"
        if any(field.error_text for field in self.fields.values()):
            self.page.update()
            return
        self._busy = True
        self.message.value, self.message.color = "Creating your account...", self.MUTED
        self.page.update()
        try:
            user = self.api.register(values["full_name"], values["email"], values["password"], values["phone"])
        except ApiError as exc:
            self._busy = False
            self.message.value, self.message.color = str(exc), "#B45D4A"
            self.page.update()
            return
        self.on_registered(user)

    def _card(self) -> ft.Container:
        self._field("full_name", "Full name", "Alex Morgan", ft.Icons.PERSON_OUTLINE)
        self._field("email", "Email", "you@driveease.com", ft.Icons.MAIL_OUTLINE)
        self._field("phone", "Phone (optional)", "0917 123 4567", ft.Icons.PHONE_OUTLINED)
        self._field("password", "Password", "At least 8 characters", ft.Icons.LOCK_OUTLINE, password=True)
        self._field("confirm_password", "Confirm password", "Repeat your password", ft.Icons.LOCK_RESET, password=True)
        self.message = ft.Text("", size=12, color=self.MUTED, text_align=ft.TextAlign.CENTER)
        return ft.Container(width=470, padding=34, bgcolor=self.CARD_BG,
            border=ft.Border.all(1, self.CARD_BORDER), border_radius=22,
            content=ft.Column(tight=True, spacing=13, controls=[
                ft.Text("Create your account", size=26, weight=ft.FontWeight.BOLD, color=self.TEXT),
                ft.Text("Start planning your next drive with DriveEase.", size=13, color=self.MUTED),
                ft.Container(height=2), self.fields["full_name"], self.fields["email"], self.fields["phone"],
                ft.Row(spacing=10, controls=[self.fields["password"], self.fields["confirm_password"]]), self.message,
                HoverButton("Create account", on_click=self._submit, bgcolor=self.ACCENT,
                    hover_bgcolor=self.ACCENT_HOVER, text_color=self.theme.palette.on_primary,
                    radius=10, height=46, font_size=14).build(),
                ft.Row(alignment=ft.MainAxisAlignment.CENTER, controls=[
                    ft.Text("Already have an account?", size=12, color=self.MUTED),
                    ft.TextButton("Log in", on_click=lambda _e: self.on_login()),
                ]),
                ft.Row(alignment=ft.MainAxisAlignment.CENTER, controls=[ft.TextButton("Back to home", on_click=lambda _e: self.on_home())]),
            ]))

    def mount(self) -> None:
        self.page.title, self.page.padding = self.TITLE, 0
        self.theme.apply(self.page)
        self.page.add(self.build())
        self.page.update()

    def build(self) -> ft.Container:
        return ft.Container(expand=True, alignment=ft.Alignment(0, 0), padding=24,
            gradient=ft.LinearGradient(begin=ft.Alignment(-1, -1), end=ft.Alignment(1, 1), colors=list(self.BACKGROUND)),
            content=ft.Column(expand=True, alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER, scroll=ft.ScrollMode.AUTO,
                controls=[self._card()]))

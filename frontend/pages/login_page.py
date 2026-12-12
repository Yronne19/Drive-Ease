"""The login screen of DriveEase."""

from __future__ import annotations

from typing import Callable

import flet as ft

from assets.styles import AppTheme
from components.hover_button import HoverButton


class LoginPage:
    """Email and password screen. It is a UI only, it calls no backend."""

    TITLE = "DriveEase | Log in"

    def __init__(
        self,
        page: ft.Page,
        on_logged_in: Callable[[], None],
        on_home: Callable[[], None],
        theme: AppTheme | None = None,
    ) -> None:
        self.page = page
        self.on_logged_in = on_logged_in
        self.on_home = on_home
        self.theme = theme or AppTheme()
        self.email: ft.TextField | None = None
        self.password: ft.TextField | None = None
        self._sync_palette()

    def _sync_palette(self) -> None:
        palette = self.theme.palette
        self.BACKGROUND = (palette.page_bg, palette.soft)
        self.ACCENT = palette.primary
        self.ACCENT_HOVER = "#2D9B74" if not self.theme.is_dark else "#5CE0AE"
        self.ACCENT_TEXT = palette.on_primary
        self.ON_HERO = palette.text
        self.MUTED_ON_HERO = palette.muted
        self.CARD_BG = palette.card_bg
        self.CARD_BORDER = palette.border
        self.FIELD_BG = palette.card_bg

    # ----- parts -----

    def _field(self, label: str, hint: str, icon: str, password: bool = False) -> ft.TextField:
        return ft.TextField(
            label=label,
            hint_text=hint,
            prefix_icon=icon,
            password=password,
            can_reveal_password=password,
            border_radius=12,
            border_color=self.CARD_BORDER,
            focused_border_color=self.ACCENT,
            bgcolor=self.FIELD_BG,
            color=self.ON_HERO,
            cursor_color=self.ACCENT,
            label_style=ft.TextStyle(color=self.MUTED_ON_HERO, size=13),
            text_style=ft.TextStyle(color=self.ON_HERO, size=14),
            hint_style=ft.TextStyle(color=self.MUTED_ON_HERO, size=13),
            error_style=ft.TextStyle(color="#FF9B8A", size=12),
        )

    def _card(self) -> ft.Container:
        self.email = self._field("Email", "you@driveease.com", ft.Icons.MAIL_OUTLINE)
        self.password = self._field(
            "Password", "Your password", ft.Icons.LOCK_OUTLINE, password=True
        )
        return ft.Container(
            width=420,
            padding=34,
            bgcolor=self.CARD_BG,
            border=ft.Border.all(1, self.CARD_BORDER),
            border_radius=22,
            content=ft.Column(
                tight=True,
                spacing=16,
                controls=[
                    ft.Text("Welcome back", size=26, weight=ft.FontWeight.BOLD, color=self.ON_HERO),
                    ft.Text(
                        "Log in to open your rental desk.",
                        size=13,
                        color=self.MUTED_ON_HERO,
                    ),
                    ft.Container(height=4),
                    self.email,
                    self.password,
                    ft.Container(height=4),
                    HoverButton(
                        "Log in",
                        on_click=self._submit,
                        bgcolor=self.ACCENT,
                        hover_bgcolor=self.ACCENT_HOVER,
                        text_color=self.ACCENT_TEXT,
                        radius=10,
                        height=46,
                        font_size=14,
                    ).build(),
                    ft.Row(
                        alignment=ft.MainAxisAlignment.CENTER,
                        controls=[
                            HoverButton(
                                "Back to home",
                                on_click=lambda _event: self.on_home(),
                                text_color=self.MUTED_ON_HERO,
                                hover_text_color=self.ON_HERO,
                                radius=8,
                                height=36,
                                font_size=12,
                            ).build()
                        ],
                    ),
                ],
            ),
        )

    # ----- actions -----

    def _submit(self, _event: ft.ControlEvent | None = None) -> None:
        """Check that both fields have text, then open the app."""
        email = (self.email.value or "").strip()
        password = (self.password.value or "").strip()
        self.email.error_text = "Enter your email" if not email else None
        self.password.error_text = "Enter your password" if not password else None
        self.page.update()
        if not email or not password:
            return
        self.on_logged_in()

    # ----- lifecycle -----

    def mount(self) -> None:
        """Show the login screen in the window."""
        self.page.title = self.TITLE
        self.page.padding = 0
        self.theme.apply(self.page)
        self.page.add(self.build())
        self.page.update()

    def build(self) -> ft.Container:
        """Return the whole login screen."""
        return ft.Container(
            expand=True,
            alignment=ft.Alignment(0, 0),
            padding=24,
            gradient=ft.LinearGradient(
                begin=ft.Alignment(-1, -1),
                end=ft.Alignment(1, 1),
                colors=list(self.BACKGROUND),
            ),
            content=self._card(),
        )

"""Colour palettes and theme state for DriveEase."""

from __future__ import annotations

from dataclasses import dataclass

import flet as ft


# The app font is shipped inside the project, so it looks the same on every PC.
FONT_FAMILY = "Inter"
FONT_FILES = {FONT_FAMILY: "fonts/InterVariable.ttf"}


@dataclass(frozen=True)
class Palette:
    """The colours of one theme."""

    name: str
    primary: str
    text: str
    muted: str
    page_bg: str
    card_bg: str
    border: str
    soft: str
    summary_bg: str
    avatar_bg: str
    on_primary: str


LIGHT = Palette(
    name="light",
    primary="#176B52",
    text="#17352D",
    muted="#718078",
    page_bg="#F4F7F5",
    card_bg="#FFFFFF",
    border="#DDE6E0",
    soft="#EAF4EF",
    summary_bg="#F0F5F2",
    avatar_bg="#E4EFE9",
    on_primary="#FFFFFF",
)

DARK = Palette(
    name="dark",
    primary="#3FCF9B",
    text="#E8F1EC",
    muted="#94A79D",
    page_bg="#0F1714",
    card_bg="#18241F",
    border="#2B3B34",
    soft="#1F3A30",
    summary_bg="#1D2A24",
    avatar_bg="#213A31",
    on_primary="#0F1714",
)


class AppTheme:
    """Holds the active theme and switches between light and dark."""

    def __init__(self, dark: bool = False) -> None:
        self._dark = dark

    @property
    def is_dark(self) -> bool:
        return self._dark

    @property
    def palette(self) -> Palette:
        return DARK if self._dark else LIGHT

    @property
    def theme_mode(self) -> ft.ThemeMode:
        return ft.ThemeMode.DARK if self._dark else ft.ThemeMode.LIGHT

    def toggle(self) -> None:
        self._dark = not self._dark

    def apply(self, page: ft.Page) -> None:
        """Copy the active theme to the Flet page."""
        page.theme_mode = self.theme_mode
        page.fonts = dict(FONT_FILES)
        page.theme = ft.Theme(font_family=FONT_FAMILY)
        page.bgcolor = self.palette.page_bg

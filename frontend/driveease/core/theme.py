"""Light and dark color palettes plus small style helpers."""

import flet as ft

from driveease.core.constants import AVAILABLE, RESERVED, RENTED, MAINTENANCE


class Theme:
    """Components read colors like Theme.PRIMARY when they build, so switching
    the palette with Theme.use(dark=True) and rebuilding the UI re-colors everything.
    """

    LIGHT = {
        "BG": "#F3F6F4",              # app background
        "SURFACE": "#FFFFFF",         # sidebar, cards, dialogs
        "PRIMARY": "#1E6B52",         # buttons, active text, icons
        "PRIMARY_STRONG": "#1B3B32",  # pressed / selected button
        "ON_PRIMARY": "#FFFFFF",      # text on PRIMARY
        "MINT": "#E2F1EA",            # tags, active nav, image area
        "TEXT": "#1E2925",
        "TEXT_SOFT": "#4A5550",
        "MUTED": "#6E7873",
        "BORDER": "#E4EAE7",
        "DISABLED": "#C9D6D0",
        "BRAND": "#1B3B32",           # "DriveEase" logo text
        "BANNER": "#1B3B32",          # compare bar background
        "BANNER_SOFT": "#B9D3C8",     # secondary text on the banner
        "STAR": "#F0A51B",
        "HEART": "#D64545",
        # (background, text) for each availability status
        "STATUS_STYLES": {
            AVAILABLE: ("#E2F1EA", "#1E6B52"),
            RESERVED: ("#FFF4DE", "#9A6400"),
            RENTED: ("#E6EEF9", "#2F5D9A"),
            MAINTENANCE: ("#FBE7E7", "#B23B3B"),
        },
    }

    DARK = {
        "BG": "#101A17",
        "SURFACE": "#18231F",
        "PRIMARY": "#34C98A",
        "PRIMARY_STRONG": "#1F8A5F",
        "ON_PRIMARY": "#0D1A15",
        "MINT": "#22322C",
        "TEXT": "#E8EFEC",
        "TEXT_SOFT": "#B8C4BF",
        "MUTED": "#8C9A94",
        "BORDER": "#26332E",
        "DISABLED": "#2E3B36",
        "BRAND": "#E8EFEC",
        "BANNER": "#1F3A30",
        "BANNER_SOFT": "#9CC7B4",
        "STAR": "#F5B83D",
        "HEART": "#F06A6A",
        "STATUS_STYLES": {
            AVAILABLE: ("#1E3A2F", "#5FD3A0"),
            RESERVED: ("#3A3020", "#F2C063"),
            RENTED: ("#1E2C40", "#7FA8E0"),
            MAINTENANCE: ("#3D2224", "#F08A8A"),
        },
    }

    FONT = "Segoe UI"
    CENTER = ft.Alignment(0, 0)
    is_dark = False

    @classmethod
    def use(cls, dark):
        """Switch every color token to the light or dark palette."""
        cls.is_dark = dark
        for name, value in (cls.DARK if dark else cls.LIGHT).items():
            setattr(cls, name, value)

    @classmethod
    def apply_to_page(cls, page):
        page.bgcolor = cls.BG
        page.theme_mode = ft.ThemeMode.DARK if cls.is_dark else ft.ThemeMode.LIGHT
        page.theme = ft.Theme(color_scheme_seed=cls.LIGHT["PRIMARY"], font_family=cls.FONT)
        page.dark_theme = ft.Theme(color_scheme_seed=cls.DARK["PRIMARY"], font_family=cls.FONT)

    @staticmethod
    def pad(h=0, v=0):
        return ft.Padding(left=h, top=v, right=h, bottom=v)

    @staticmethod
    def outline(color=None, width=1):
        side = ft.BorderSide(width, color or Theme.BORDER)
        return ft.Border(left=side, top=side, right=side, bottom=side)

    @staticmethod
    def text(value, size=14, color=None, weight=ft.FontWeight.W_600, **kwargs):
        return ft.Text(value, size=size, color=color or Theme.TEXT, weight=weight, **kwargs)

    @staticmethod
    def muted(value, size=13, **kwargs):
        return ft.Text(value, size=size, color=Theme.MUTED, **kwargs)

    @staticmethod
    def card(content, padding=20, **kwargs):
        return ft.Container(content=content, bgcolor=Theme.SURFACE, border_radius=16,
                            border=Theme.outline(), padding=padding, **kwargs)

    @staticmethod
    def link(label, on_click, icon=None, color=None):
        parts = [ft.Icon(icon, size=16, color=color or Theme.PRIMARY)] if icon else []
        parts.append(Theme.text(label, 13, color or Theme.PRIMARY))
        return ft.Container(content=ft.Row(parts, spacing=4, tight=True),
                            padding=Theme.pad(6, 4), border_radius=8, ink=True,
                            on_click=on_click)


Theme.use(dark=False)   # start in light mode

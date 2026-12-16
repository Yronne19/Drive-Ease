"""The landing screen of DriveEase."""

from __future__ import annotations

import asyncio
import time
from typing import Callable

import flet as ft

from assets.styles import AppTheme
from components.hover_button import HoverButton

# Brand colours: these stay the same in light and dark mode.
BRAND_DARK = "#07362B"
BRAND_DARKER = "#052A21"
BRAND_SOFT = "#0D4436"
BRAND_LINE = "#1D5445"
HERO_DARK = "#052A21"
LIME = "#C9F25E"
LIME_HOVER = "#DCFF84"
ON_BRAND = "#F2F7F3"
ON_BRAND_MUTED = "#A9C2B8"
INK = "#0B2E24"

NAV_LINKS = (
    ("How it works", "how-it-works"),
    ("FAQ", "faq"),
)

# The photos of the hero carousel, in the order they slide.
HERO_SLIDES = (
    "images/hero.jpg",
    "images/hero-2.jpg",
    "images/hero-3.jpg",
)

# The sections that fade in while the user scrolls down.
REVEAL_ORDER = ("fleet", "how-it-works", "faq")

FLEET = (
    (
        "images/fleet-city.jpg",
        "FOR THE CITY",
        "Made for everyday plans",
        "An easygoing choice for quick trips and full days out.",
    ),
    (
        "images/fleet-coast.jpg",
        "TAKE THE SCENIC WAY",
        "Take the long way",
        "Find a little more room to make the journey part of the day.",
    ),
    (
        "images/fleet-lake.jpg",
        "ROOM FOR THE ROAD",
        "Make a weekend of it",
        "Pick a car that feels right for the road ahead.",
    ),
)

STEPS = (
    (
        "STEP 01",
        "Find your car",
        "Browse the options and choose a car that suits your plans.",
    ),
    (
        "STEP 02",
        "Add your details",
        "Choose your rental dates and pick-up time in Tagum City.",
    ),
    (
        "STEP 03",
        "Review and go",
        "Check your choices, then confirm your reservation.",
    ),
)

QUESTIONS = (
    (
        "Where do I pick up and return the car?",
        "At the DriveEase pick-up point in Tagum City, Davao del Norte. Choose your rental dates and times when you reserve.",
    ),
    (
        "Can I add extras to my rental?",
        "Reservation options include extras such as a child seat or an additional driver.",
    ),
    (
        "Need help before you set off?",
        "Contact Drive Ease support if you have a question about your rental.",
    ),
)

COLUMNS = {"xs": 12, "sm": 6, "md": 4}


class LandingPage:
    """Landing screen: hero, fleet, how it works, FAQ, call to action and footer."""

    TITLE = "Drive Ease"
    HEADLINE = "Your next drive"
    HEADLINE_ACCENT = "starts here."
    SUBTEXT = (
        "Find a car for the journey ahead in Tagum City, Davao del Norte. "
        "Choose your dates and explore the Drive Ease fleet."
    )
    # The layout switches to the narrow version below this window width.
    COMPACT_WIDTH = 900
    FADE = ft.Animation(600, ft.AnimationCurve.EASE_OUT)
    MENU_ANIM = ft.Animation(220, ft.AnimationCurve.EASE_OUT)
    # Starts moving at once and slows down gently near the section.
    SCROLL = ft.AnimationCurve.EASE_OUT_CUBIC
    SCROLL_MS = 850
    # Seconds between two automatic carousel slides.
    SLIDE_SECONDS = 6.0

    def __init__(
        self,
        page: ft.Page,
        on_open_app: Callable[[], None],
        on_login: Callable[[], None],
        compact: bool | None = None,
        theme: AppTheme | None = None,
    ) -> None:
        self.page = page
        self.on_open_app = on_open_app
        self.on_login = on_login
        self.theme = theme or AppTheme()
        self.compact = self._wants_compact() if compact is None else compact
        self._entrances: list[tuple[ft.Control, float]] = []
        self._pending: list[ft.Control] = []
        self._reveal_done = 0
        # True while a menu or button scroll is animating.
        self._auto_scrolling = False
        self._scroll: ft.Column | None = None
        self._hero_box: ft.Container | None = None
        self._arrow_box: ft.Container | None = None
        self._slides: list[ft.Container] = []
        self._slide_index = 0
        self._carousel_gen = 0
        self._last_slide = time.monotonic()
        self._panel: ft.Container | None = None
        self._menu_box: ft.Container | None = None
        self._menu_open = False
        self._sync_palette()

    def _sync_palette(self) -> None:
        """Pick the colours of the page for the active theme."""
        if self.theme.is_dark:
            self.SECTION_BG = "#0F1714"
            self.SECTION_CARD = "#18241F"
            self.SECTION_BORDER = "#2B3B34"
            self.SECTION_TEXT = "#E8F1EC"
            self.SECTION_MUTED = "#94A79D"
            self.SECTION_CHIP = "#26382C"
            self.CTA_BG = "#0B1F19"
            self.CTA_TEXT = "#E8F1EC"
            self.CTA_MUTED = "#94A79D"
            self.CTA_BUTTON = LIME
            self.CTA_BUTTON_HOVER = LIME_HOVER
            self.CTA_BUTTON_TEXT = INK
        else:
            self.SECTION_BG = "#F5F6F1"
            self.SECTION_CARD = "#FFFFFF"
            self.SECTION_BORDER = "#E1E6DC"
            self.SECTION_TEXT = "#14251F"
            self.SECTION_MUTED = "#5F6B63"
            self.SECTION_CHIP = "#E9EFDD"
            self.CTA_BG = LIME
            self.CTA_TEXT = INK
            self.CTA_MUTED = "#2A4436"
            self.CTA_BUTTON = BRAND_DARK
            self.CTA_BUTTON_HOVER = BRAND_SOFT
            self.CTA_BUTTON_TEXT = ON_BRAND

    # ----- responsive -----

    def _wants_compact(self) -> bool:
        """True when the window is too narrow for the wide layout."""
        width = self.page.width or 0
        return 0 < width < self.COMPACT_WIDTH

    def _pad(self) -> int:
        """Side padding for the wide and narrow layouts."""
        return 20 if self.compact else 56

    def _bar_height(self) -> int:
        """Return the space of the floating menu button."""
        return 76 if self.compact else 88

    def _hero_height(self) -> int:
        """Make the hero as tall as the window, so nothing below it shows."""
        height = self.page.height or 0
        return int(height) + 12 if height > 400 else 620

    def _handle_resize(self, _event: ft.ControlEvent | None = None) -> None:
        """Keep the hero full height, and rebuild at the layout breakpoint."""
        hero = self._hero_box
        if hero is not None and self._is_on_page(hero):
            hero.height = self._hero_height()
            try:
                hero.update()
            except RuntimeError:
                pass
            self._place_arrows()
            if self._arrow_box is not None:
                try:
                    self._arrow_box.update()
                except RuntimeError:
                    pass
        compact = self._wants_compact()
        if compact == self.compact:
            return
        shown = self._reveal_done
        self.compact = compact
        self.page.controls.clear()
        self.page.add(self.build())
        self._reveal_up_to(shown)
        self.animate_in()

    def _toggle_theme(self, _event: ft.ControlEvent | None = None) -> None:
        """Switch the shared theme and redraw the landing page."""
        menu_was_open = self._menu_open
        shown = self._reveal_done
        self.theme.toggle()
        self.theme.apply(self.page)
        self._sync_palette()
        self.page.controls.clear()
        self.page.add(self.build())
        self._reveal_up_to(shown)
        self.page.update()
        self.animate_in()
        if menu_was_open:
            self.page.run_task(self._animate_menu, True)

    def _scroll_to(self, key: str) -> None:
        """Scroll the page down to one section."""
        self._reveal_up_to(self._sections_before(key))
        if self._scroll is None or not self._is_on_page(self._scroll):
            return
        self.page.run_task(self._scroll_safely, key)

    async def _scroll_safely(self, key: str) -> None:
        """Scroll to the key and ignore it if the page was replaced meanwhile."""
        # Pause scroll-driven updates and the carousel while the page glides,
        # so no other redraw lands in the middle of the animation.
        self._auto_scrolling = True
        try:
            await self._scroll.scroll_to(
                scroll_key=ft.ScrollKey(key), duration=self.SCROLL_MS, curve=self.SCROLL
            )
            await asyncio.sleep(self.SCROLL_MS / 1000 + 0.1)
        except RuntimeError:
            pass
        finally:
            self._auto_scrolling = False
        # Scroll events were skipped during the glide, so show the sections
        # that are now in view (everything below the target is near the end).
        self._reveal_up_to(len(self._pending))

    @staticmethod
    def _is_on_page(control: ft.Control) -> bool:
        """True when the control is still shown in the window."""
        try:
            return control.page is not None
        except RuntimeError:
            return False

    # ----- animation -----

    def animate_in(self, reset_scroll: bool = False) -> None:
        """Start the entrance animation of the hero and the carousel."""
        self.page.run_task(self._play_entrance, reset_scroll)
        self.start_carousel()

    async def _play_entrance(self, reset_scroll: bool = False) -> None:
        """Reveal each hero part one after the other."""
        if reset_scroll:
            await self._scroll_to_top()
        await asyncio.sleep(0.05)
        elapsed = 0.0
        for control, delay in list(self._entrances):
            if delay > elapsed:
                await asyncio.sleep(delay - elapsed)
                elapsed = delay
            control.opacity = 1
            control.offset = ft.Offset(0, 0)
            self.page.update()

    async def _scroll_to_top(self) -> None:
        """Put the page back at the first section."""
        try:
            await self._scroll.scroll_to(offset=0, duration=0)
        except RuntimeError:
            pass

    def _fade_in(self, control: ft.Control, delay: float = 0.0) -> ft.Control:
        """Make the control slide up and fade in."""
        control.opacity = 0
        control.offset = ft.Offset(0, 0.10)
        control.animate_opacity = self.FADE
        control.animate_offset = self.FADE
        self._entrances.append((control, delay))
        return control

    def _reveal(self, control: ft.Control) -> ft.Control:
        """Hide a section until the user scrolls near it."""
        control.opacity = 0
        control.offset = ft.Offset(0, 0.06)
        control.animate_opacity = self.FADE
        control.animate_offset = self.FADE
        self._pending.append(control)
        return control

    def _sections_before(self, key: str) -> int:
        """How many sections must be shown to reach this one."""
        if key not in REVEAL_ORDER:
            return len(self._pending)
        return REVEAL_ORDER.index(key) + 1

    def _reveal_up_to(self, count: int) -> None:
        """Fade in every hidden section up to the given number."""
        count = min(count, len(self._pending))
        if count <= self._reveal_done:
            return
        shown = self._pending[self._reveal_done:count]
        for control in shown:
            control.opacity = 1
            control.offset = ft.Offset(0, 0)
        self._reveal_done = count
        # Update only the revealed sections, not the whole page.
        for control in shown:
            try:
                control.update()
            except RuntimeError:
                pass

    def _reset_reveal(self) -> None:
        """Hide the sections again, so the next scroll animates them."""
        if not self._pending or self._reveal_done == 0:
            return
        for control in self._pending:
            control.opacity = 0
            control.offset = ft.Offset(0, 0.06)
        self._reveal_done = 0
        try:
            self.page.update()
        except RuntimeError:
            pass

    def _on_scroll(self, event: ft.ControlEvent) -> None:
        """Show the next section as the user scrolls down."""
        if self._auto_scrolling:
            return
        pixels = float(getattr(event, "pixels", 0) or 0)
        if pixels <= 4:
            self._reset_reveal()
            return
        if self._reveal_done >= len(self._pending):
            return
        viewport = float(getattr(event, "viewport_dimension", 0) or 0)
        if viewport <= 0:
            viewport = float(self.page.height or 700)
        reach = float(getattr(event, "max_scroll_extent", 0) or 0)
        if reach > viewport and pixels >= reach - viewport * 0.3:
            count = len(self._pending)
        else:
            count = 1 + int(pixels / (viewport * 0.55))
        self._reveal_up_to(count)

    # ----- small parts -----

    def _eyebrow(self, text: str, color: str, size: int = 9) -> ft.Text:
        """Small uppercase label with wide letter spacing."""
        return ft.Text(
            text,
            size=size,
            style=ft.TextStyle(
                letter_spacing=1.4,
                weight=ft.FontWeight.W_600,
                color=color,
            ),
        )

    def _brand(self) -> ft.Column:
        """The stacked wordmark used in the hero and the footer."""
        return ft.Column(
            tight=True,
            spacing=1,
            controls=[
                ft.Text(
                    "Drive Ease",
                    size=19 if self.compact else 21,
                    weight=ft.FontWeight.BOLD,
                    color=ON_BRAND,
                    style=ft.TextStyle(letter_spacing=0.4, color=ON_BRAND),
                ),
                self._eyebrow("CAR RENTAL SERVICE", ON_BRAND_MUTED, 7),
            ],
        )

    # ----- menu -----

    def _theme_button(self) -> ft.Container:
        return ft.Container(
            width=42,
            height=42,
            alignment=ft.Alignment(0, 0),
            bgcolor=BRAND_DARK,
            border=ft.Border.all(1, BRAND_LINE),
            border_radius=10,
            tooltip="Switch to light mode" if self.theme.is_dark else "Switch to dark mode",
            on_click=self._toggle_theme,
            animate=ft.Animation(160, ft.AnimationCurve.EASE_OUT),
            content=ft.Icon(
                ft.Icons.LIGHT_MODE if self.theme.is_dark else ft.Icons.DARK_MODE,
                color=ON_BRAND,
                size=18,
            ),
        )

    def _menu_button(self) -> ft.Container:
        """The round button that opens the menu, at the top right."""
        self._menu_box = ft.Container(
            width=42,
            height=42,
            alignment=ft.Alignment(0, 0),
            bgcolor=LIME,
            border_radius=10,
            tooltip="Close menu" if self._menu_open else "Open menu",
            on_click=lambda _event: self.page.run_task(self._animate_menu, not self._menu_open),
            animate=ft.Animation(160, ft.AnimationCurve.EASE_OUT),
            content=ft.Icon(
                ft.Icons.CLOSE if self._menu_open else ft.Icons.MENU,
                color=INK,
                size=22,
            ),
        )
        return self._menu_box

    def _menu_row(self, label: str, key: str) -> ft.Container:
        """One full-width link inside the menu panel."""
        box = ft.Container(
            height=40,
            border_radius=8,
            padding=ft.Padding.symmetric(horizontal=10),
            animate=ft.Animation(140, ft.AnimationCurve.EASE_OUT),
            on_click=lambda _event, target=key: self._go(target),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Text(label, size=12.5, weight=ft.FontWeight.W_600, color=ON_BRAND),
                    ft.Icon(ft.Icons.ARROW_OUTWARD, size=13, color=ON_BRAND_MUTED),
                ],
            ),
        )
        box.on_hover = lambda event: self._hover_box(event, box, "#0F4A3B")
        return box

    @staticmethod
    def _hover_box(event: ft.ControlEvent, box: ft.Container, color: str) -> None:
        """Fill a menu row while the mouse is over it."""
        hovered = str(getattr(event, "data", "")).lower() == "true"
        box.bgcolor = color if hovered else None
        try:
            box.update()
        except RuntimeError:
            pass

    def _menu_panel(self) -> ft.Container:
        """The drop-down panel with the navigation links and the theme switch."""
        header = ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                self._eyebrow("MENU", ON_BRAND_MUTED, 8),
                self._theme_button(),
            ],
        )
        items: list[ft.Control] = [header, ft.Container(height=4)]
        items += [self._menu_row(label, key) for label, key in NAV_LINKS]
        items += [
            ft.Container(height=10),
            ft.Container(height=1, bgcolor=BRAND_LINE),
            ft.Container(height=10),
        ]
        items += [
            HoverButton(
                "Sign in",
                on_click=lambda _event: self.on_login(),
                text_color=ON_BRAND_MUTED,
                hover_text_color=ON_BRAND,
                hover_bgcolor=BRAND_SOFT,
                radius=8,
                height=38,
                font_size=12,
                horizontal_padding=12,
            ).build(),
            HoverButton(
                "Create an account \u2197",
                on_click=lambda _event: self.on_open_app(),
                bgcolor=LIME,
                hover_bgcolor=LIME_HOVER,
                text_color=INK,
                radius=8,
                height=42,
                font_size=12,
                horizontal_padding=14,
            ).build(),
        ]
        self._panel = ft.Container(
            width=280 if self.compact else 300,
            padding=14,
            bgcolor=BRAND_DARKER,
            border=ft.Border.all(1, BRAND_LINE),
            border_radius=16,
            shadow=ft.BoxShadow(
                blur_radius=26,
                spread_radius=0,
                color=ft.Colors.with_opacity(0.45, "#000000"),
                offset=ft.Offset(0, 10),
            ),
            animate_opacity=self.MENU_ANIM,
            animate_offset=self.MENU_ANIM,
            opacity=0,
            offset=ft.Offset(0, -0.12),
            visible=False,
            content=ft.Column(tight=True, spacing=2, controls=items),
        )
        return self._panel

    async def _animate_menu(self, open: bool) -> None:
        """Slide the menu panel open or closed."""
        panel = self._panel
        button = self._menu_box
        if panel is None or button is None:
            return
        self._menu_open = open
        button.content = ft.Icon(
            ft.Icons.CLOSE if open else ft.Icons.MENU,
            color=INK,
            size=22,
        )
        button.tooltip = "Close menu" if open else "Open menu"
        if open:
            panel.visible = True
            panel.opacity = 0
            panel.offset = ft.Offset(0, -0.12)
            self.page.update()
            await asyncio.sleep(0.02)
            panel.opacity = 1
            panel.offset = ft.Offset(0, 0)
        else:
            panel.opacity = 0
            panel.offset = ft.Offset(0, -0.12)
        try:
            self.page.update()
        except RuntimeError:
            return
        if not open:
            await asyncio.sleep(0.24)
            if not self._menu_open and self._panel is panel:
                panel.visible = False
                try:
                    self.page.update()
                except RuntimeError:
                    pass

    def _go(self, key: str) -> None:
        """Close the menu, then scroll to a section."""
        self.page.run_task(self._go_async, key)

    async def _go_async(self, key: str) -> None:
        if self._menu_open:
            await self._animate_menu(False)
        self._scroll_to(key)

    # ----- hero -----

    def _hero_text(self) -> ft.Column:
        """The hero copy: label, two-line headline, text and buttons."""
        size = 38 if self.compact else 64
        label = self._fade_in(
            ft.Container(
                padding=ft.Padding.symmetric(horizontal=16, vertical=8),
                bgcolor=ft.Colors.with_opacity(0.22, "#FFFFFF"),
                border_radius=18,
                content=self._eyebrow("A BETTER WAY TO GET THERE", "#D8F5B4", 11),
            ),
            0.15,
        )
        headline = self._fade_in(
            ft.Column(
                tight=True,
                spacing=2,
                controls=[
                    ft.Text(
                        self.HEADLINE,
                        size=size,
                        weight=ft.FontWeight.BOLD,
                        color=ON_BRAND,
                    ),
                    ft.Text(
                        self.HEADLINE_ACCENT,
                        size=size,
                        weight=ft.FontWeight.BOLD,
                        color=LIME,
                    ),
                ],
            ),
            0.25,
        )
        subtext = self._fade_in(
            ft.Text(
                self.SUBTEXT,
                size=15 if self.compact else 18,
                color="#D3E4DA",
                width=None if self.compact else 600,
            ),
            0.40,
        )
        buttons = self._fade_in(self._hero_buttons(), 0.50)
        controls: list[ft.Control] = [label, headline, subtext, buttons]
        if self.compact:
            controls += [ft.Container(height=4), self._fade_in(self._hero_ctrl_row(), 0.60)]
        return ft.Column(
            tight=True,
            spacing=20 if self.compact else 28,
            controls=controls,
        )

    def _hero_buttons(self) -> ft.Row:
        """The hero call to action."""
        return ft.Row(
            controls=[
                HoverButton(
                    "How it works \u2193",
                    on_click=lambda _event: self._scroll_to("how-it-works"),
                    bgcolor=LIME,
                    hover_bgcolor=LIME_HOVER,
                    text_color=INK,
                    radius=10,
                    height=48 if self.compact else 56,
                    font_size=15 if self.compact else 17,
                    horizontal_padding=24 if self.compact else 30,
                ).build(),
            ],
        )

    def _show_slide(self, index: int) -> None:
        """Fade to one photo of the hero carousel."""
        slides = self._slides
        if not slides:
            return
        index %= len(slides)
        if index == self._slide_index:
            return
        for position, slide in enumerate(slides):
            try:
                slide.opacity = 1 if position == index else 0
            except RuntimeError:
                return
        self._slide_index = index
        self._last_slide = time.monotonic()
        try:
            self.page.update()
        except RuntimeError:
            pass

    def _step_slide(self, step: int) -> None:
        """Move the carousel one photo back or forward."""
        self._show_slide(self._slide_index + step)

    async def _auto_slide(self, generation: int) -> None:
        """Change the hero photo on its own, until the page is rebuilt."""
        while generation == self._carousel_gen:
            await asyncio.sleep(0.4)
            if generation != self._carousel_gen:
                return
            hero = self._hero_box
            if hero is None or not self._is_on_page(hero):
                return
            if self._auto_scrolling or time.monotonic() - self._last_slide < self.SLIDE_SECONDS:
                continue
            self._show_slide(self._slide_index + 1)

    def _hover_arrow(self, event: ft.ControlEvent, box: ft.Container) -> None:
        """Light up a carousel arrow while the mouse is over it."""
        hovered = str(getattr(event, "data", "")).lower() == "true"
        box.bgcolor = ft.Colors.with_opacity(0.62 if hovered else 0.32, HERO_DARK)
        try:
            box.update()
        except RuntimeError:
            pass

    def _hero_arrow(self, icon: str, step: int, tooltip: str) -> ft.Container:
        """One round arrow that moves the hero carousel."""
        size = 38 if self.compact else 44
        box = ft.Container(
            width=size,
            height=size,
            border_radius=size / 2,
            alignment=ft.Alignment(0, 0),
            bgcolor=ft.Colors.with_opacity(0.32, HERO_DARK),
            border=ft.Border.all(1, ft.Colors.with_opacity(0.45, "#FFFFFF")),
            tooltip=tooltip,
            on_click=lambda _event: self._step_slide(step),
            animate=ft.Animation(160, ft.AnimationCurve.EASE_OUT),
            content=ft.Icon(icon, color=ON_BRAND, size=18 if self.compact else 20),
        )
        box.on_hover = lambda event: self._hover_arrow(event, box)
        return box

    def _place_arrows(self) -> None:
        """Keep the side arrows at the side of the hero, clear of the text."""
        box = self._arrow_box
        if box is None:
            return
        height = self._hero_height()
        # Only a thin strip at arrow height, so the box never covers the
        # hero text and buttons and steals their clicks.
        strip = 56
        box.top = max(0, int(height * 0.35) - strip // 2)
        box.height = strip
        box.padding = ft.Padding.symmetric(horizontal=14)

    def _hero_ctrl_row(self) -> ft.Row:
        """The two carousel arrows, used on a narrow window."""
        return ft.Row(
            tight=True,
            spacing=8,
            controls=[
                self._hero_arrow(ft.Icons.CHEVRON_LEFT, -1, "Previous photo"),
                self._hero_arrow(ft.Icons.CHEVRON_RIGHT, 1, "Next photo"),
            ],
        )

    def _hero(self) -> ft.Container:
        """Full-width photo hero with the brand, the headline and the carousel."""
        self._slides = [
            ft.Container(
                expand=True,
                image=ft.DecorationImage(src=src, fit=ft.BoxFit.COVER),
                opacity=1 if position == 0 else 0,
                animate_opacity=ft.Animation(900, ft.AnimationCurve.EASE_IN_OUT),
            )
            for position, src in enumerate(HERO_SLIDES)
        ]
        self._slide_index = 0
        self._last_slide = time.monotonic()
        self._arrow_box = None
        scrim = ft.Container(
            expand=True,
            gradient=ft.LinearGradient(
                begin=ft.Alignment(-1, -1),
                end=ft.Alignment(0.7, 0.8),
                colors=[
                    ft.Colors.with_opacity(0.92, HERO_DARK),
                    ft.Colors.with_opacity(0.62, HERO_DARK),
                    ft.Colors.with_opacity(0.16, HERO_DARK),
                ],
            ),
        )
        content = ft.Container(
            expand=True,
            padding=ft.Padding.only(
                left=self._pad(),
                right=self._pad(),
                top=20,
                bottom=30 if self.compact else 40,
            ),
            content=ft.Column(
                spacing=0,
                controls=[
                    self._brand(),
                    ft.Container(expand=True),
                    self._hero_text(),
                ],
            ),
        )
        layers: list[ft.Control] = [*self._slides, scrim, content]
        if not self.compact:
            self._arrow_box = ft.Container(
                left=0,
                right=0,
                content=ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        self._hero_arrow(ft.Icons.CHEVRON_LEFT, -1, "Previous photo"),
                        self._hero_arrow(ft.Icons.CHEVRON_RIGHT, 1, "Next photo"),
                    ],
                ),
            )
            self._place_arrows()
            layers.append(self._fade_in(self._arrow_box, 0.60))
        self._hero_box = ft.Container(
            key=ft.ScrollKey("home"),
            height=self._hero_height(),
            bgcolor=HERO_DARK,
            content=ft.Stack(expand=True, controls=layers),
        )
        return self._hero_box

    # ----- sections -----

    def _section_label(self, text: str) -> ft.Text:
        return self._eyebrow(text, self.SECTION_MUTED, 8)

    def _section_heading(self, text: str) -> ft.Text:
        return ft.Text(
            text,
            size=23 if self.compact else 30,
            weight=ft.FontWeight.BOLD,
            color=self.SECTION_TEXT,
        )

    def _section_text(self, text: str) -> ft.Text:
        return ft.Text(
            text,
            size=12 if self.compact else 13,
            color=self.SECTION_MUTED,
            width=None if self.compact else 520,
        )

    def _section(self, key: str, label: str, heading: str, text: str, body: ft.Control) -> ft.Container:
        box = ft.Container(
            key=ft.ScrollKey(key),
            bgcolor=self.SECTION_BG,
            padding=ft.Padding.symmetric(
                horizontal=self._pad(),
                vertical=34 if self.compact else 52,
            ),
            content=ft.Column(
                spacing=12 if self.compact else 14,
                controls=[
                    self._section_label(label),
                    self._section_heading(heading),
                    self._section_text(text),
                    ft.Container(height=8),
                    body,
                ],
            ),
        )
        return self._reveal(box)

    def _fleet_card(self, image: str, label: str, title: str, text: str) -> ft.Container:
        """One car card with a photo, a small label, a title and a line of text."""
        return ft.Container(
            col=COLUMNS,
            bgcolor=self.SECTION_CARD,
            border=ft.Border.all(1, self.SECTION_BORDER),
            border_radius=12,
            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
            content=ft.Column(
                tight=True,
                spacing=0,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                controls=[
                    ft.Container(
                        height=150,
                        image=ft.DecorationImage(src=image, fit=ft.BoxFit.COVER),
                    ),
                    ft.Container(
                        padding=ft.Padding.symmetric(horizontal=16, vertical=14),
                        content=ft.Column(
                            tight=True,
                            spacing=6,
                            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                            controls=[
                                self._section_label(label),
                                ft.Text(
                                    title,
                                    size=13.5,
                                    weight=ft.FontWeight.W_600,
                                    color=self.SECTION_TEXT,
                                ),
                                ft.Text(text, size=11.5, color=self.SECTION_MUTED),
                            ],
                        ),
                    ),
                ],
            ),
        )

    def _fleet(self) -> ft.Container:
        cards = ft.ResponsiveRow(
            spacing=14,
            run_spacing=14,
            controls=[self._fleet_card(*car) for car in FLEET],
        )
        return self._section(
            "fleet",
            "EXPLORE THE FLEET",
            "Find your kind of drive.",
            "From a city day to a weekend away, start with the car that fits your plans.",
            cards,
        )

    def _step(self, label: str, title: str, text: str) -> ft.Container:
        return ft.Container(
            col={"xs": 12, "sm": 6, "md": 4},
            padding=ft.Padding.only(top=12),
            border=ft.Border.only(top=ft.BorderSide(1, self.SECTION_BORDER)),
            content=ft.Column(
                tight=True,
                spacing=8,
                controls=[
                    self._section_label(label),
                    ft.Text(title, size=14, weight=ft.FontWeight.W_600, color=self.SECTION_TEXT),
                    ft.Text(text, size=11.5, color=self.SECTION_MUTED),
                ],
            ),
        )

    def _how_it_works(self) -> ft.Container:
        steps = ft.ResponsiveRow(
            spacing=20,
            run_spacing=22,
            controls=[self._step(label, title, text) for label, title, text in STEPS],
        )
        return self._section(
            "how-it-works",
            "A SIMPLE WAY TO GET GOING",
            "Your rental made simple.",
            "A few clear steps between your search and the open road.",
            steps,
        )

    def _question(self, question: str, answer: str) -> ft.Container:
        return ft.Container(
            padding=ft.Padding.symmetric(vertical=14),
            border=ft.Border.only(bottom=ft.BorderSide(1, self.SECTION_BORDER)),
            content=ft.Column(
                tight=True,
                spacing=5,
                controls=[
                    ft.Text(question, size=12, weight=ft.FontWeight.W_600, color=self.SECTION_TEXT),
                    ft.Text(answer, size=11.5, color=self.SECTION_MUTED),
                ],
            ),
        )

    def _faq(self) -> ft.Container:
        intro = ft.Column(
            tight=True,
            spacing=10,
            controls=[
                self._section_label("GOOD TO KNOW"),
                self._section_heading("FAQ"),
                ft.Text(
                    "A few details to help you get on your way.",
                    size=12,
                    color=self.SECTION_MUTED,
                    width=None if self.compact else 280,
                ),
            ],
        )
        questions = ft.Column(
            spacing=0,
            controls=[self._question(question, answer) for question, answer in QUESTIONS],
        )
        body: ft.Control
        if self.compact:
            body = ft.Column(spacing=22, controls=[intro, questions])
        else:
            body = ft.Row(
                spacing=40,
                vertical_alignment=ft.CrossAxisAlignment.START,
                controls=[
                    ft.Container(width=320, content=intro),
                    ft.Container(expand=True, content=questions),
                ],
            )
        box = ft.Container(
            key=ft.ScrollKey("faq"),
            bgcolor=self.SECTION_CARD if self.theme.is_dark else self.SECTION_BG,
            padding=ft.Padding.symmetric(
                horizontal=self._pad(),
                vertical=30 if self.compact else 46,
            ),
            content=body,
        )
        return self._reveal(box)

    # ----- call to action and footer -----

    def _final_cta(self) -> ft.Container:
        text = ft.Column(
            tight=True,
            spacing=8,
            controls=[
                self._eyebrow("YOUR NEXT JOURNEY", self.CTA_MUTED, 8),
                ft.Text(
                    "Your next journey starts here.",
                    size=21 if self.compact else 28,
                    weight=ft.FontWeight.BOLD,
                    color=self.CTA_TEXT,
                ),
                ft.Text(
                    "Find a car that fits your plans.",
                    size=11.5,
                    color=self.CTA_MUTED,
                ),
            ],
        )
        button = HoverButton(
            "Find a car \u2197",
            on_click=lambda _event: self.on_login(),
            bgcolor=self.CTA_BUTTON,
            hover_bgcolor=self.CTA_BUTTON_HOVER,
            text_color=self.CTA_BUTTON_TEXT,
            radius=8,
            height=44,
            font_size=12,
            horizontal_padding=18,
        ).build()
        box = ft.Container(
            bgcolor=self.CTA_BG,
            padding=ft.Padding.symmetric(
                horizontal=self._pad(),
                vertical=28 if self.compact else 36,
            ),
            content=ft.Row(
                wrap=True,
                spacing=20,
                run_spacing=20,
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[ft.Container(content=text), button],
            ),
        )
        return self._reveal(box)

    def _footer_link(self, label: str, on_click: Callable[[ft.ControlEvent], None]) -> ft.Container:
        return HoverButton(
            label,
            on_click=on_click,
            text_color=ON_BRAND_MUTED,
            hover_text_color=ON_BRAND,
            radius=4,
            height=28,
            font_size=10.5,
            horizontal_padding=6,
        ).build()

    def _footer(self) -> ft.Container:
        links = ft.Row(
            tight=True,
            spacing=4,
            controls=[
                #self._footer_link("Cars", lambda _event: self._scroll_to("fleet")),
                self._footer_link("Help", lambda _event: self._scroll_to("how-it-works")),
                #self._footer_link("Manager sign in", lambda _event: self.on_login()),
            ],
        )
        return ft.Container(
            bgcolor="#071A15" if self.theme.is_dark else BRAND_DARK,
            border=ft.Border.only(top=ft.BorderSide(1, BRAND_LINE)) if self.theme.is_dark else None,
            padding=ft.Padding.symmetric(
                horizontal=self._pad(),
                vertical=22,
            ),
            content=ft.Column(
                spacing=18,
                controls=[
                    ft.Row(
                        wrap=True,
                        spacing=20,
                        run_spacing=12,
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Container(content=self._brand()),
                            ft.Container(
                                content=ft.Text(
                                    "Find your road with Drive Ease.",
                                    size=10.5,
                                    color=ON_BRAND_MUTED,
                                ),
                            ),
                            links,
                        ],
                    ),
                    ft.Container(height=1, bgcolor=BRAND_LINE),
                    ft.Text(
                        "\u00a9 2026 DriveEase. All rights reserved.",
                        size=10,
                        color=ON_BRAND_MUTED,
                    ),
                ],
            ),
        )

    # ----- lifecycle -----

    def build(self) -> ft.Container:
        """Return the whole landing screen, filling the window to the edges."""
        self._entrances = []
        self._pending = []
        self._reveal_done = 0
        self._menu_open = False
        self._scroll = ft.Column(
            expand=True,
            scroll=ft.ScrollMode.AUTO,
            spacing=0,
            on_scroll=self._on_scroll,
            scroll_interval=80,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            controls=[
                self._hero(),
                self._fleet(),
                self._how_it_works(),
                self._faq(),
                self._final_cta(),
                self._footer(),
            ],
        )
        top_bar = ft.Container(
            top=20 if not self.compact else 16,
            right=self._pad(),
            content=ft.Row(tight=True, controls=[self._menu_button()]),
        )
        panel = ft.Container(
            top=self._bar_height(),
            right=self._pad(),
            content=self._menu_panel(),
        )
        return ft.Container(
            expand=True,
            bgcolor=self.SECTION_BG,
            content=ft.Stack(
                expand=True,
                controls=[self._scroll, top_bar, panel],
            ),
        )

    def start_carousel(self) -> None:
        """Start the automatic slide timer for the current build."""
        self._carousel_gen += 1
        self.page.run_task(self._auto_slide, self._carousel_gen)

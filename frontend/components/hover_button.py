"""A flat button that changes colour when the mouse is over it."""

from __future__ import annotations

from typing import Callable

import flet as ft


class HoverButton:
    """Flat button with a smooth hover state.

    Use it on the dark brand screens, where the palette of the app
    (light or dark theme) does not apply.
    """

    def __init__(
        self,
        label: str,
        on_click: Callable[[ft.ControlEvent], None] | None = None,
        *,
        bgcolor: str | None = None,
        hover_bgcolor: str | None = None,
        text_color: str = "#FFFFFF",
        hover_text_color: str | None = None,
        border_color: str | None = None,
        hover_border_color: str | None = None,
        icon: str | None = None,
        radius: int = 10,
        height: int = 44,
        horizontal_padding: int = 18,
        font_size: int = 13,
    ) -> None:
        self.label = label
        self.on_click = on_click
        self.bgcolor = bgcolor
        self.hover_bgcolor = hover_bgcolor if hover_bgcolor is not None else bgcolor
        self.text_color = text_color
        self.hover_text_color = hover_text_color or text_color
        self.border_color = border_color
        self.hover_border_color = hover_border_color or border_color
        self.icon = icon
        self.radius = radius
        self.height = height
        self.horizontal_padding = horizontal_padding
        self.font_size = font_size
        self.box: ft.Container | None = None
        self.text: ft.Text | None = None

    # ----- events -----

    @staticmethod
    def _is_hover(event: ft.ControlEvent) -> bool:
        return str(getattr(event, "data", "")).lower() == "true"

    def _handle_hover(self, event: ft.ControlEvent) -> None:
        """Swap the colours while the mouse is over the button."""
        hovered = self._is_hover(event)
        if self.box is None:
            return
        self.box.bgcolor = self.hover_bgcolor if hovered else self.bgcolor
        if self.border_color is not None:
            self.box.border = ft.Border.all(
                1, self.hover_border_color if hovered else self.border_color
            )
        if self.text is not None:
            self.text.color = self.hover_text_color if hovered else self.text_color
        self._refresh(self.text, self.box)

    @staticmethod
    def _refresh(*controls: ft.Control) -> None:
        """Push the new colours. Skip controls that are not on the page yet."""
        for control in controls:
            if control is None:
                continue
            try:
                control.update()
            except RuntimeError:
                pass

    def _handle_click(self, event: ft.ControlEvent) -> None:
        if self.on_click is not None:
            self.on_click(event)

    # ----- build -----

    def build(self) -> ft.Container:
        """Return the button control."""
        parts: list[ft.Control] = []
        if self.icon is not None:
            parts.append(ft.Icon(self.icon, size=17, color=self.text_color))
        self.text = ft.Text(
            self.label,
            size=self.font_size,
            weight=ft.FontWeight.W_600,
            color=self.text_color,
        )
        parts.append(self.text)

        self.box = ft.Container(
            height=self.height,
            padding=ft.Padding.symmetric(horizontal=self.horizontal_padding),
            border_radius=self.radius,
            bgcolor=self.bgcolor,
            border=ft.Border.all(1, self.border_color) if self.border_color else None,
            animate=ft.Animation(160, ft.AnimationCurve.EASE_OUT),
            on_click=self._handle_click,
            on_hover=self._handle_hover,
            content=ft.Row(
                tight=True,
                spacing=8,
                alignment=ft.MainAxisAlignment.CENTER,
                controls=parts,
            ),
        )
        return self.box

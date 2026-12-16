"""Input controls that follow the active palette."""

from __future__ import annotations

import flet as ft

from assets.styles import Palette


class StyledTextField(ft.TextField):
    """A text field with the DriveEase border and colours."""

    def __init__(self, palette: Palette, **kwargs) -> None:
        super().__init__(
            border={
                ft.ControlState.DEFAULT: ft.OutlineInputBorder(
                    border_radius=12,
                    side=ft.BorderSide(color=palette.border),
                ),
                ft.ControlState.FOCUSED: ft.OutlineInputBorder(
                    border_radius=12,
                    side=ft.BorderSide(color=palette.primary),
                ),
            },
            bgcolor=palette.card_bg,
            color=palette.text,
            label_style=ft.TextStyle(color=palette.muted, size=13),
            text_style=ft.TextStyle(color=palette.text, size=14),
            hint_style=ft.TextStyle(color=palette.muted, size=13),
            **kwargs,
        )


class StyledDropdown(ft.Dropdown):
    """A dropdown with the DriveEase border and colours."""

    def __init__(self, palette: Palette, **kwargs) -> None:
        super().__init__(
            border={
                ft.ControlState.DEFAULT: ft.OutlineInputBorder(
                    border_radius=12,
                    side=ft.BorderSide(color=palette.border),
                ),
                ft.ControlState.FOCUSED: ft.OutlineInputBorder(
                    border_radius=12,
                    side=ft.BorderSide(color=palette.primary),
                ),
            },
            bgcolor=palette.card_bg,
            color=palette.text,
            label_style=ft.TextStyle(color=palette.muted, size=13),
            text_style=ft.TextStyle(color=palette.text, size=14),
            **kwargs,
        )


class StyledCheckbox(ft.Checkbox):
    """A checkbox with the DriveEase accent colour."""

    def __init__(self, palette: Palette, **kwargs) -> None:
        super().__init__(
            active_color=palette.accent,
            label_style=ft.TextStyle(color=palette.text, size=13),
            **kwargs,
        )


class NumberField(ft.TextField):
    """A numeric input that only accepts digits."""

    def __init__(self, **kwargs) -> None:
        kwargs.setdefault("keyboard_type", ft.KeyboardType.NUMBER)
        kwargs.setdefault("input_filter", ft.NumbersOnlyInputFilter())
        super().__init__(**kwargs)


class StyledSlider(ft.Slider):
    """A slider with the DriveEase accent colour."""

    def __init__(self, palette: Palette, **kwargs) -> None:
        super().__init__(active_color=palette.accent, **kwargs)

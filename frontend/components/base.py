"""Base class for the DriveEase components."""

from __future__ import annotations

from abc import ABC, abstractmethod

import flet as ft

from assets.styles import Palette


class Component(ABC):
    """A part of a screen that knows the active palette."""

    def __init__(self, palette: Palette) -> None:
        self.palette = palette

    @abstractmethod
    def build(self) -> ft.Control:
        """Return the Flet control of this component."""
        raise NotImplementedError

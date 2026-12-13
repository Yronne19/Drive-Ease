from abc import ABC, abstractmethod

import flet as ft


class Component(ABC):
    """Base class: every UI piece knows how to build its Flet control."""

    @abstractmethod
    def build(self) -> ft.Control: ...

from abc import abstractmethod

import flet as ft

from driveease.core.compat import Compat
from driveease.core.theme import Theme
from driveease.ui.component import Component
from driveease.ui.components.outline_button import OutlineButton


class Dialog(Component):
    """Base for pop-up dialogs: subclasses provide title, body and actions."""

    width = 760

    def __init__(self, page):
        self.page = page
        self.dialog = None

    @abstractmethod
    def title(self) -> str: ...

    @abstractmethod
    def body(self) -> ft.Control: ...

    def actions(self):
        return [OutlineButton("Close", on_click=lambda e: self.close()).build()]

    def build(self):
        self.dialog = ft.AlertDialog(
            modal=False,
            bgcolor=Theme.SURFACE,
            shape=ft.RoundedRectangleBorder(radius=18),
            title=Theme.text(self.title(), 20, weight=ft.FontWeight.BOLD),
            content=ft.Container(width=self.width, content=self.body()),
            actions=self.actions(),
            actions_alignment=ft.MainAxisAlignment.END,
        )
        return self.dialog

    def show(self):
        Compat.open(self.page, self.build())

    def close(self):
        if self.dialog is not None:
            Compat.close(self.page, self.dialog)

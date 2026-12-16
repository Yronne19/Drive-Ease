"""Short pop-up messages (snack bars) and dialog closing for Flet 1.x."""

from __future__ import annotations

from typing import Optional

import flet as ft


def show_snack(page: ft.Page, message: str) -> None:
    """Show a short message at the bottom of the window.

    Flet 1.x no longer reads ``page.snack_bar``; a SnackBar has to be shown
    through ``page.show_dialog``.
    """
    try:
        page.show_dialog(ft.SnackBar(ft.Text(message)))
    except RuntimeError:
        pass


def close_dialog(page: ft.Page) -> Optional[ft.DialogControl]:
    """Close the top open dialog, skipping any message (SnackBar) still shown.

    ``page.pop_dialog()`` closes whatever was opened last. While a message from
    ``show_snack`` is still on screen that would be the message, and the form
    dialog the user is working in would stay open.
    """
    try:
        stack = list(page._dialogs.controls)  # Flet's own dialog stack
    except AttributeError:
        return page.pop_dialog()
    dialog = next(
        (
            dlg for dlg in reversed(stack)
            if getattr(dlg, "open", False) and not isinstance(dlg, ft.SnackBar)
        ),
        None,
    )
    if dialog is None:
        return None
    dialog.open = False
    dialog.update()
    return dialog

"""Hides API differences between older Flet (0.2x) and Flet 1.0+."""

from datetime import datetime

import flet as ft

# Works with both new (ft.Icons) and older (ft.icons) Flet versions
Icons = getattr(ft, "Icons", None) or ft.icons


class Compat:
    @staticmethod
    def open(page, control):
        if hasattr(page, "show_dialog"):        # Flet 1.0+
            page.show_dialog(control)
        elif hasattr(page, "open"):             # Flet 0.23+
            page.open(control)
        else:                                   # older Flet
            if isinstance(control, ft.SnackBar):
                page.snack_bar = control
            else:
                page.dialog = control
            control.open = True
            page.update()

    @staticmethod
    def close(page, control):
        if hasattr(page, "pop_dialog"):         # Flet 1.0+
            page.pop_dialog()
        elif hasattr(page, "close"):            # Flet 0.23+
            page.close(control)
        else:
            control.open = False
            page.update()

    @staticmethod
    def pick_date(page, picker):
        if hasattr(page, "show_dialog") or hasattr(page, "open"):
            Compat.open(page, picker)
        else:                                   # older Flet
            page.overlay.append(picker)
            page.update()
            picker.pick_date()

    @staticmethod
    def to_date(value):
        if value is None:
            return None
        return value.date() if isinstance(value, datetime) else value

    @staticmethod
    def toast(page, message):
        Compat.open(page, ft.SnackBar(ft.Text(message)))

    @staticmethod
    def set_window(page, size, min_size):
        try:                                    # Flet 0.23+
            page.window.width, page.window.height = size
            page.window.min_width, page.window.min_height = min_size
        except AttributeError:                  # older Flet
            page.window_width, page.window_height = size

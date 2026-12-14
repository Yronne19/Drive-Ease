"""DriveEase entry point, including the My bookings page.

Install:  pip install flet
Run:      python main.py
"""

import flet as ft

from driveease.routed_app import RoutedDriveEaseApp


def main(page: ft.Page):
    RoutedDriveEaseApp(page)


if __name__ == "__main__":
    if hasattr(ft, "run"):
        ft.run(main)      # Flet 1.0+
    else:
        ft.app(main)      # older Flet
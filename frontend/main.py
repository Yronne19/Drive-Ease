"""DriveEase entry point.

Install:  pip install flet
Run:      python main.py
"""

import flet as ft

from driveease.app import DriveEaseApp


def main(page: ft.Page):
    DriveEaseApp(page)


if __name__ == "__main__":
    if hasattr(ft, "run"):
        ft.run(main)      # Flet 1.0+
    else:
        ft.app(main)      # older Flet

"""Single entry point for the DriveEase desktop frontend.

Run this file from the ``frontend`` folder:

    python main.py
"""

from __future__ import annotations

import flet as ft

from app import DriveEaseApp


def main(page: ft.Page) -> None:
    """Start the full app. The account role picks the workspace."""
    DriveEaseApp().start(page)


if __name__ == "__main__":
    ft.run(main)
    # if hasattr(ft, "run"):
    #     ft.run(main)
    # else:
    #     ft.app(main)

"""Entry point of the DriveEase frontend."""

import flet as ft

from app import DriveEaseApp


def main(page: ft.Page) -> None:
    DriveEaseApp().start(page)


if __name__ == "__main__":
    ft.run(main)

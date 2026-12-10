
import flet as ft

from auth_pages import LoginPage, SignupPage


# ==========================================
# DRIVE EASE COLOR PALETTE
# ==========================================

GREEN = "#176B52"
DARK = "#17352D"
MUTED = "#718078"
PAGE_BG = "#F4F7F5"
CARD_BG = "#FFFFFF"

LIGHT_GREEN = "#E8F2ED"
BORDER = "#E5EBE7"
WHITE = "#FFFFFF"


def main(page: ft.Page):

    page.title = "Drive Ease | Customer Portal"
    page.bgcolor = PAGE_BG
    page.padding = 0
    page.spacing = 0
    page.theme_mode = ft.ThemeMode.LIGHT

    page.window.width = 1250
    page.window.height = 800
    page.window.min_width = 950
    page.window.min_height = 650

    colors = {
        "GREEN": GREEN,
        "DARK": DARK,
        "MUTED": MUTED,
        "PAGE_BG": PAGE_BG,
        "CARD_BG": CARD_BG,
        "LIGHT_GREEN": LIGHT_GREEN,
        "BORDER": BORDER,
        "WHITE": WHITE,
    }

    def show_page(page_name):

        page.controls.clear()

        if page_name == "login":
            login = LoginPage(page, show_page, colors)
            page.add(login.build())

        elif page_name == "signup":
            signup = SignupPage(page, show_page, colors)
            page.add(signup.build())

        page.update()

    show_page("login")


ft.run(main)

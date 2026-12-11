import flet as ft

from admin_settings import admin_settings
from customer_settings import customer_settings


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


# ==========================================
# SETTINGS MENU PAGE (choose account type)
# route name: "menu"
# Page pattern: main_settings(page, show_page, colors).build()
#     page_obj = main_settings(page, show_page, colors)
#     page.add(page_obj.build())
# ==========================================

class main_settings:

    def __init__(self, page: ft.Page, show_page, colors: dict):

        self.page = page
        self.show_page = show_page
        self.c = colors

    # =========================
    # CREATE ROLE CARD
    # =========================

    def create_role_card(
        self,
        icon,
        title,
        description,
        button_text,
        page_name
    ):

        c = self.c

        return ft.Container(
            content=ft.Column(
                [
                    ft.Container(
                        content=ft.Icon(
                            icon,
                            size=35,
                            color=c["GREEN"]
                        ),
                        bgcolor=c["LIGHT_GREEN"],
                        padding=18,
                        border_radius=12
                    ),

                    ft.Text(
                        title,
                        size=19,
                        weight=ft.FontWeight.BOLD,
                        color=c["DARK"],
                        text_align=ft.TextAlign.CENTER
                    ),

                    ft.Text(
                        description,
                        size=12,
                        color=c["MUTED"],
                        text_align=ft.TextAlign.CENTER
                    ),

                    ft.Container(height=5),

                    ft.Button(
                        content=button_text,
                        on_click=lambda e: self.show_page(page_name),
                        bgcolor=c["GREEN"],
                        color=c["WHITE"],
                        width=220,
                        height=45,
                        style=ft.ButtonStyle(
                            shape=ft.RoundedRectangleBorder(
                                radius=9
                            )
                        )
                    )
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=15
            ),

            width=300,
            padding=30,
            bgcolor=c["CARD_BG"],
            border=ft.Border.all(1, c["BORDER"]),
            border_radius=16
        )

    # =========================
    # BUILD PAGE
    # =========================

    def build(self):

        c = self.c

        return ft.Container(
            content=ft.Column(
                [
                    # LOGO

                    ft.Column(
                        [
                            ft.Text(
                                "drive ease",
                                size=32,
                                weight=ft.FontWeight.BOLD,
                                color=c["DARK"]
                            ),

                            ft.Text(
                                "CAR RENTAL SERVICE",
                                size=10,
                                color=c["MUTED"]
                            )
                        ],
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=2
                    ),

                    ft.Container(height=25),

                    # HEADING

                    ft.Text(
                        "Settings Management",
                        size=27,
                        weight=ft.FontWeight.BOLD,
                        color=c["DARK"],
                        text_align=ft.TextAlign.CENTER
                    ),

                    ft.Text(
                        "Select an account type to manage its settings.",
                        size=13,
                        color=c["MUTED"],
                        text_align=ft.TextAlign.CENTER
                    ),

                    ft.Container(height=25),

                    # ROLE CARDS

                    ft.Row(
                        [
                            self.create_role_card(
                                ft.Icons.ADMIN_PANEL_SETTINGS_OUTLINED,
                                "Admin / Staff",
                                "Manage profiles, workspace, notifications, security, and billing settings.",
                                "Open Admin Settings",
                                "admin_settings"
                            ),

                            self.create_role_card(
                                ft.Icons.PERSON_OUTLINE,
                                "Customer",
                                "Manage personal information, preferences, notifications, and account security.",
                                "Open Customer Settings",
                                "customer_settings"
                            )
                        ],
                        alignment=ft.MainAxisAlignment.CENTER,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        wrap=True,
                        spacing=25
                    ),

                    ft.Container(height=30),

                    # FOOTER

                    ft.Text(
                        "Drive Ease Management System",
                        size=11,
                        color=c["MUTED"]
                    )
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                alignment=ft.MainAxisAlignment.CENTER,
                spacing=10,
                scroll=ft.ScrollMode.AUTO
            ),

            expand=True,
            alignment=ft.Alignment.CENTER,
            padding=30
        )


# ==========================================
# MAIN APP
# ==========================================

def main(page: ft.Page):

    page.title = "Drive Ease | Settings"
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

    # Other names that lead to the same page
    ALIASES = {
        "login": "menu",          # "Log out" returns to the account type screen
        "settings": "customer_settings",
        "customer": "customer_settings",
        "customer_dashboard": "customer_settings",
        "dashboard": "customer_settings",
        "admin": "admin_settings",
        "staff": "admin_settings",
        "admin_dashboard": "admin_settings",
    }

    def show_page(page_name):

        page_name = ALIASES.get(page_name, page_name)

        page.controls.clear()

        if page_name == "customer_settings":
            customer = customer_settings(page, show_page, colors)
            page.add(customer.build())

        elif page_name == "admin_settings":
            admin = admin_settings(page, show_page, colors)
            page.add(admin.build())

        elif page_name == "menu":
            page.title = "Drive Ease | Settings"
            menu = main_settings(page, show_page, colors)
            page.add(menu.build())

        page.update()

    show_page("menu")


# ==========================================
# RUN WEB APPLICATION
# ==========================================

if __name__ == "__main__":

    # WEB BASED: runs in the browser at http://localhost:8550
    ft.run(main, view=ft.AppView.WEB_BROWSER, port=8550)
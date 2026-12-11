import flet as ft

GREEN = "#176B52"
DARK = "#17352D"
MUTED = "#718078"
PAGE_BG = "#F4F7F5"
CARD_BG = "#FFFFFF"


def stat_card(label: str, value: str, icon: str, dark_mode=False):
    card_bg = "#1E1E1E" if dark_mode else CARD_BG
    text_color = "#F1F1F1" if dark_mode else DARK
    muted_color = "#B0B0B0" if dark_mode else MUTED
    icon_bg = "#294238" if dark_mode else "#EAF4EF"
    return ft.Container(
        expand=True,
        padding=18,
        bgcolor=card_bg,
        border_radius=16,
        content=ft.Row(
            spacing=14,
            controls=[
                ft.Container(
                    width=42,
                    height=42,
                    alignment=ft.Alignment(0, 0),
                    bgcolor="#EAF4EF",
                    border_radius=12,
                    content=ft.Icon(icon, color=GREEN, size=21),
                ),
                ft.Column(
                    spacing=3,
                    controls=[
                        ft.Text(label, size=12, color=muted_color),
                        ft.Text(value, size=21, weight=ft.FontWeight.BOLD, color=text_color),
                    ],
                ),
            ],
        ),
    )


class StaffDashboard:
    """Separate dashboard class for DriveEase staff."""

    def __init__(self, page: ft.Page):
        self.page = page

    def build(self):
        dark_mode = self.page.theme_mode == ft.ThemeMode.DARK
        text_color = "#F1F1F1" if dark_mode else DARK
        muted_color = "#B0B0B0" if dark_mode else MUTED
        card_color = "#1E1E1E" if dark_mode else CARD_BG
        return ft.Column(
            expand=True,
            scroll=ft.ScrollMode.AUTO,
            spacing=20,
            controls=[
                ft.Text("Staff Dashboard", size=28, weight=ft.FontWeight.BOLD, color=text_color),
                ft.Text("Handle daily car rental operations and customer bookings.", color=muted_color),
                ft.Row(
                    spacing=14,
                    controls=[
                        stat_card("Today's bookings", "12", ft.Icons.EVENT_AVAILABLE, dark_mode),
                        stat_card("Cars available", "18", ft.Icons.DIRECTIONS_CAR_FILLED, dark_mode),
                        stat_card("Pickups today", "5", ft.Icons.KEY, dark_mode),
                    ],
                ),
                ft.Container(
                    padding=20,
                    bgcolor=card_color,
                    border_radius=16,
                    content=ft.Column(
                        spacing=12,
                        controls=[
                            ft.Text("Staff Operations", size=20, weight=ft.FontWeight.BOLD, color=text_color),
                            ft.Row(
                                wrap=True,
                                controls=[
                                    ft.FilledButton("View Bookings", icon=ft.Icons.BOOKMARK, on_click=lambda e: self.show_message("View Bookings selected")),
                                    ft.FilledButton("Customer Check-in", icon=ft.Icons.LOGIN, on_click=lambda e: self.show_message("Customer Check-in selected")),
                                    ft.FilledButton("Car Availability", icon=ft.Icons.DIRECTIONS_CAR, on_click=lambda e: self.show_message("Car Availability selected")),
                                ],
                            ),
                        ],
                    ),
                ),
            ],
        )

    def show_message(self, message):
        self.page.snack_bar = ft.SnackBar(ft.Text(message))
        self.page.snack_bar.open = True
        self.page.update()

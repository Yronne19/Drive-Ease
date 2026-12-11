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


class AdminDashboard:
    """Separate dashboard class for the DriveEase administrator."""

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
                ft.Text("Admin Dashboard", size=28, weight=ft.FontWeight.BOLD, color=text_color),
                ft.Text("Manage the DriveEase system, users, cars, and bookings.", color=muted_color),
                ft.Row(
                    spacing=14,
                    controls=[
                        stat_card("Total bookings", "128", ft.Icons.BOOKMARK, dark_mode),
                        stat_card("Registered users", "56", ft.Icons.PEOPLE, dark_mode),
                        stat_card("Cars in fleet", "18", ft.Icons.DIRECTIONS_CAR_FILLED, dark_mode),
                        stat_card("Pending approvals", "7", ft.Icons.PENDING, dark_mode),
                    ],
                ),
                ft.Container(
                    padding=20,
                    bgcolor=card_color,
                    border_radius=16,
                    content=ft.Column(
                        spacing=12,
                        controls=[
                            ft.Text("Admin Management", size=20, weight=ft.FontWeight.BOLD, color=text_color),
                            ft.Row(
                                wrap=True,
                                controls=[
                                    ft.FilledButton("Manage Staff", icon=ft.Icons.GROUP, on_click=lambda e: self.show_message("Manage Staff selected")),
                                    ft.FilledButton("Manage Cars", icon=ft.Icons.DIRECTIONS_CAR, on_click=lambda e: self.show_message("Manage Cars selected")),
                                    ft.FilledButton("Manage Bookings", icon=ft.Icons.EVENT_NOTE, on_click=lambda e: self.show_message("Manage Bookings selected")),
                                    ft.FilledButton("View Reports", icon=ft.Icons.BAR_CHART, on_click=lambda e: self.show_message("Reports selected")),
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

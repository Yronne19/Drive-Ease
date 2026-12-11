import flet as ft

GREEN = "#176B52"
DARK = "#17352D"
MUTED = "#718078"
CARD_BG = "#FFFFFF"


def stat_card(label: str, value: str, icon, dark_mode=False):
    """Reusable statistic card for dashboard summaries."""
    card_color = "#1A2622" if dark_mode else CARD_BG
    text_color = "#F1F5F3" if dark_mode else DARK
    muted_color = "#9AA9A2" if dark_mode else MUTED
    icon_background = "#1F3A30" if dark_mode else "#EAF4EF"
    return ft.Container(
        expand=True,
        padding=18,
        bgcolor=card_color,
        border_radius=16,
        content=ft.Row(
            spacing=14,
            controls=[
                ft.Container(
                    width=42,
                    height=42,
                    alignment=ft.Alignment(0, 0),
                    bgcolor=icon_background,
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
    """Dashboard view for DriveEase staff."""

    def __init__(self, page: ft.Page):
        self.page = page
        self.active_item = "dashboard"
        self.content_area = None
        self.root = None

    def build_layout(self):
        self.content_area = ft.Container(
            expand=True,
            padding=28,
            content=self.build(),
        )
        self.root = ft.Row(
            expand=True,
            spacing=0,
            controls=[self.build_sidebar(), self.content_area],
        )
        return self.root

    def build_sidebar(self):
        items = [
            ("dashboard", "Dashboard", ft.Icons.DASHBOARD),
            ("bookings", "Bookings", ft.Icons.BOOKMARK_BORDER),
            ("checkin", "Customer check-in", ft.Icons.LOGIN),
            ("availability", "Car availability", ft.Icons.DIRECTIONS_CAR_FILLED),
        ]
        dark_mode = self.page.theme_mode == ft.ThemeMode.DARK
        colors = {
            "side_bg": "#16211D" if dark_mode else "#FFFFFF",
            "soft_bg": "#20302A" if dark_mode else "#F0F5F2",
            "border": "#2A3A34" if dark_mode else "#DDE6E0",
            "text": "#F1F5F3" if dark_mode else DARK,
            "muted": "#9AA9A2" if dark_mode else MUTED,
            "accent": "#3CCB8F" if dark_mode else GREEN,
            "on_accent": "#0F1F19" if dark_mode else "#FFFFFF",
            "accent_soft": "#1F3A30" if dark_mode else "#EAF4EF",
        }
        nav_items = []
        for key, label, icon in items:
            selected = key == self.active_item
            color = colors["accent"] if selected else colors["muted"]
            nav_items.append(
                ft.Container(
                    padding=ft.Padding.symmetric(horizontal=14, vertical=12),
                    border_radius=12,
                    bgcolor=colors["accent_soft"] if selected else None,
                    ink=True,
                    on_click=lambda _, item=key: self.select_item(item),
                    content=ft.Row(
                        spacing=12,
                        controls=[
                            ft.Icon(icon, size=19, color=color),
                            ft.Text(
                                label,
                                size=14,
                                color=color,
                                weight=ft.FontWeight.W_600 if selected else None,
                            ),
                        ],
                    ),
                )
            )
        return ft.Container(
            width=220,
            padding=22,
            bgcolor=colors["side_bg"],
            content=ft.Column(
                expand=True,
                spacing=12,
                controls=[
                    ft.Row(
                        spacing=10,
                        controls=[
                            ft.Container(
                                width=38,
                                height=38,
                                alignment=ft.Alignment(0, 0),
                                bgcolor=colors["accent"],
                                border_radius=12,
                                content=ft.Icon(
                                    ft.Icons.DIRECTIONS_CAR_FILLED,
                                    color=colors["on_accent"],
                                    size=22,
                                ),
                            ),
                            ft.Column(
                                spacing=0,
                                controls=[
                                    ft.Text(
                                        "DriveEase",
                                        size=20,
                                        weight=ft.FontWeight.BOLD,
                                        color=colors["text"],
                                    ),
                                    ft.Text("Staff portal", size=10, color=colors["muted"]),
                                ],
                            ),
                        ],
                    ),
                    ft.Column(spacing=7, controls=nav_items),
                    ft.Container(expand=True),
                    ft.Container(
                        padding=ft.Padding.symmetric(horizontal=14, vertical=8),
                        border_radius=14,
                        border=ft.Border.all(1, colors["border"]),
                        content=ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                ft.Row(
                                    spacing=10,
                                    controls=[
                                        ft.Icon(ft.Icons.DARK_MODE, size=18, color=colors["accent"]),
                                        ft.Text("Dark mode", size=13, color=colors["text"]),
                                    ],
                                ),
                                ft.Switch(
                                    value=dark_mode,
                                    active_color=colors["accent"],
                                    on_change=self.toggle_theme,
                                ),
                            ],
                        ),
                    ),
                    ft.Container(
                        padding=14,
                        bgcolor=colors["soft_bg"],
                        border_radius=14,
                        content=ft.Column(
                            spacing=6,
                            controls=[
                                ft.Text(
                                    "Need a hand?",
                                    size=13,
                                    weight=ft.FontWeight.W_600,
                                    color=colors["text"],
                                ),
                                ft.Text(
                                    "Our team is here to help.",
                                    size=11,
                                    color=colors["muted"],
                                ),
                                ft.TextButton(
                                    "Contact support",
                                    on_click=lambda e: self.show_message("Contact support selected"),
                                ),
                            ],
                        ),
                    ),
                ],
            ),
        )

    def select_item(self, item):
        self.active_item = item
        if self.content_area is not None:
            self.content_area.content = self.build()
            self.root.controls[0] = self.build_sidebar()
        if item != "dashboard":
            self.show_message(f"{item.replace('_', ' ').title()} selected")
        else:
            self.page.update()

    def toggle_theme(self, e=None):
        self.page.theme_mode = (
            ft.ThemeMode.DARK
            if self.page.theme_mode == ft.ThemeMode.LIGHT
            else ft.ThemeMode.LIGHT
        )
        self.page.bgcolor = "#111916" if self.page.theme_mode == ft.ThemeMode.DARK else "#F4F7F5"
        if self.content_area is not None:
            self.content_area.content = self.build()
            self.root.controls[0] = self.build_sidebar()
        self.page.update()

    def build(self):
        dark_mode = self.page.theme_mode == ft.ThemeMode.DARK
        text_color = "#F1F5F3" if dark_mode else DARK
        muted_color = "#9AA9A2" if dark_mode else MUTED
        card_color = "#1A2622" if dark_mode else CARD_BG
        return ft.Column(
            expand=True,
            scroll=ft.ScrollMode.AUTO,
            spacing=20,
            controls=[
                ft.Text("Staff Dashboard", size=28, weight=ft.FontWeight.BOLD, color=text_color),
                ft.Text(
                    "Handle daily car rental operations and customer bookings.",
                    color=muted_color,
                ),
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
                            ft.Text(
                                "Staff Operations",
                                size=20,
                                weight=ft.FontWeight.BOLD,
                                color=text_color,
                            ),
                            ft.Row(
                                wrap=True,
                                controls=[
                                    ft.FilledButton(
                                        "View Bookings",
                                        icon=ft.Icons.BOOKMARK,
                                        on_click=lambda e: self.show_message("View Bookings selected"),
                                    ),
                                    ft.FilledButton(
                                        "Customer Check-in",
                                        icon=ft.Icons.LOGIN,
                                        on_click=lambda e: self.show_message("Customer Check-in selected"),
                                    ),
                                    ft.FilledButton(
                                        "Car Availability",
                                        icon=ft.Icons.DIRECTIONS_CAR,
                                        on_click=lambda e: self.show_message("Car Availability selected"),
                                    ),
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


def main(page: ft.Page):
    page.title = "DriveEase | Staff Dashboard"
    page.padding = 0
    page.bgcolor = "#F4F7F5"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.add(StaffDashboard(page).build_layout())


if __name__ == "__main__":
    ft.run(main)

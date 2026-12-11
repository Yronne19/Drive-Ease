import flet as ft
from AdminDashboard import AdminDashboard
from StaffDashboard import StaffDashboard

# ---------- Theme palettes ----------
LIGHT = {
    "page_bg": "#F4F7F5",
    "side_bg": "#FFFFFF",
    "card_bg": "#FFFFFF",
    "soft_bg": "#F0F5F2",      # inner tiles, support box
    "border": "#DDE6E0",
    "text": "#17352D",
    "muted": "#718078",
    "accent": "#176B52",
    "on_accent": "#FFFFFF",
    "accent_soft": "#EAF4EF",  # selected nav / icon chips
    "hero_bg": "#17352D",
    "hero_text": "#FFFFFF",
    "hero_sub": "#D0DDD7",
    "hero_icon": "#9BCBB5",
}

DARK = {
    "page_bg": "#111916",
    "side_bg": "#16211D",
    "card_bg": "#1A2622",
    "soft_bg": "#20302A",
    "border": "#2A3A34",
    "text": "#F1F5F3",
    "muted": "#9AA9A2",
    "accent": "#3CCB8F",
    "on_accent": "#0F1F19",
    "accent_soft": "#1F3A30",
    "hero_bg": "#1F3A30",
    "hero_text": "#FFFFFF",
    "hero_sub": "#B8CCC3",
    "hero_icon": "#3CCB8F",
}


class DriveEaseApp:
    """Main application class. Admin and Staff dashboards are separate classes."""

    def __init__(self, page: ft.Page):
        self.page = page
        self.page.title = "DriveEase | Car Rentals"
        self.page.padding = 0
        self.page.theme_mode = ft.ThemeMode.LIGHT
        self.current_screen = "customer"

        self.admin_dashboard = AdminDashboard(page)
        self.staff_dashboard = StaffDashboard(page)

        self.content_area = ft.Container(expand=True, padding=28)
        self.status_message = ft.Text("", size=13)
        self.vehicle_list = ft.Row(spacing=16, wrap=True)

        self.root = ft.Row(expand=True, spacing=0, controls=[ft.Container(), self.content_area])
        self.page.add(self.root)

        self.apply_theme()
        self.show_customer_dashboard()

    # ---------- Theme ----------
    @property
    def is_dark(self):
        return self.page.theme_mode == ft.ThemeMode.DARK

    @property
    def c(self):
        return DARK if self.is_dark else LIGHT

    def apply_theme(self):
        c = self.c
        self.page.bgcolor = c["page_bg"]
        scheme = ft.ColorScheme(primary=c["accent"], on_primary=c["on_accent"])
        self.page.theme = ft.Theme(color_scheme=scheme)
        self.page.dark_theme = ft.Theme(color_scheme=scheme)
        self.status_message.color = c["accent"]
        self.root.controls[0] = self.build_sidebar()

    def toggle_theme(self, e=None):
        self.page.theme_mode = ft.ThemeMode.LIGHT if self.is_dark else ft.ThemeMode.DARK
        self.apply_theme()
        self.refresh_screen()

    def refresh_screen(self):
        screens = {
            "admin": self.show_admin,
            "staff": self.show_staff,
            "cars": self.show_cars,
        }
        screens.get(self.current_screen, self.show_customer_dashboard)()

    # ---------- Sidebar ----------
    def nav_item(self, label, icon, on_click, key=None):
        c = self.c
        selected = key is not None and key == self.current_screen
        color = c["accent"] if selected else c["muted"]
        return ft.Container(
            padding=ft.Padding.symmetric(horizontal=14, vertical=12),
            border_radius=12,
            bgcolor=c["accent_soft"] if selected else None,
            ink=True,
            on_click=on_click,
            content=ft.Row(
                spacing=12,
                controls=[
                    ft.Icon(icon, size=19, color=color),
                    ft.Text(label, size=14, color=color,
                            weight=ft.FontWeight.W_600 if selected else None),
                ],
            ),
        )

    def build_sidebar(self):
        c = self.c
        return ft.Container(
            width=220,
            padding=22,
            bgcolor=c["side_bg"],
            content=ft.Column(
                expand=True,
                spacing=20,
                controls=[
                    ft.Row(
                        spacing=10,
                        controls=[
                            ft.Container(
                                width=38,
                                height=38,
                                alignment=ft.Alignment(0, 0),
                                bgcolor=c["accent"],
                                border_radius=12,
                                content=ft.Icon(ft.Icons.DIRECTIONS_CAR_FILLED, color=c["on_accent"], size=22),
                            ),
                            ft.Text("DriveEase", size=20, weight=ft.FontWeight.BOLD, color=c["text"]),
                        ],
                    ),
                    ft.Column(
                        spacing=7,
                        controls=[
                            self.nav_item("Dashboard", ft.Icons.DASHBOARD, self.show_customer_dashboard, "customer"),
                            self.nav_item("Browse cars", ft.Icons.DIRECTIONS_CAR_FILLED, self.show_cars, "cars"),
                            self.nav_item("My bookings", ft.Icons.BOOKMARK_BORDER, lambda e: self.show_message("My bookings selected")),
                            self.nav_item("Settings", ft.Icons.SETTINGS, lambda e: self.show_message("Settings selected")),
                            ft.Divider(color=c["border"]),
                            self.nav_item("Admin Dashboard", ft.Icons.ADMIN_PANEL_SETTINGS, self.show_admin, "admin"),
                            self.nav_item("Staff Dashboard", ft.Icons.BADGE, self.show_staff, "staff"),
                        ],
                    ),
                    ft.Container(expand=True),
                    # Dark mode switch card
                    ft.Container(
                        padding=ft.Padding.symmetric(horizontal=14, vertical=8),
                        border_radius=14,
                        border=ft.Border.all(1, c["border"]),
                        content=ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                ft.Row(
                                    spacing=10,
                                    controls=[
                                        ft.Icon(ft.Icons.DARK_MODE, size=18, color=c["accent"]),
                                        ft.Text("Dark mode", size=13, color=c["text"]),
                                    ],
                                ),
                                ft.Switch(
                                    value=self.is_dark,
                                    active_color=c["accent"],
                                    on_change=self.toggle_theme,
                                ),
                            ],
                        ),
                    ),
                    ft.Container(
                        padding=14,
                        bgcolor=c["soft_bg"],
                        border_radius=14,
                        content=ft.Column(
                            spacing=6,
                            controls=[
                                ft.Text("Need a hand?", size=13, weight=ft.FontWeight.W_600, color=c["text"]),
                                ft.Text("Our team is here to help.", size=11, color=c["muted"]),
                                ft.TextButton("Contact support", on_click=lambda e: self.show_message("Contact support selected")),
                            ],
                        ),
                    ),
                ],
            ),
        )

    def set_screen(self, name):
        """Mark a screen as current and redraw the sidebar so the highlight moves."""
        self.current_screen = name
        self.root.controls[0] = self.build_sidebar()

    # ---------- Screens ----------
    def show_customer_dashboard(self, e=None):
        c = self.c
        self.set_screen("customer")
        self.vehicle_list.controls = self.build_vehicle_cards()
        self.content_area.content = ft.Column(
            expand=True,
            scroll=ft.ScrollMode.AUTO,
            spacing=22,
            controls=[
                ft.Column(
                    spacing=4,
                    controls=[
                        ft.Text("Dashboard", size=26, weight=ft.FontWeight.BOLD, color=c["text"]),
                        ft.Text("Welcome back! Ready for your next drive?", size=13, color=c["muted"]),
                    ],
                ),
                ft.Container(
                    padding=26,
                    bgcolor=c["hero_bg"],
                    border_radius=20,
                    content=ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Column(
                                spacing=8,
                                controls=[
                                    ft.Text("Your next trip starts here", size=24, weight=ft.FontWeight.BOLD, color=c["hero_text"]),
                                    ft.Text("Find the right car and enjoy the ride.", size=14, color=c["hero_sub"]),
                                ],
                            ),
                            ft.Icon(ft.Icons.DIRECTIONS_CAR_FILLED, size=58, color=c["hero_icon"]),
                        ],
                    ),
                ),
                ft.Row(
                    spacing=14,
                    controls=[
                        self.stat_card("Active bookings", "2", ft.Icons.EVENT_AVAILABLE),
                        self.stat_card("Cars available", "18", ft.Icons.DIRECTIONS_CAR_FILLED),
                        self.stat_card("Reward points", "640", ft.Icons.STAR),
                    ],
                ),
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Column(
                            spacing=4,
                            controls=[
                                ft.Text("Popular cars", size=20, weight=ft.FontWeight.BOLD, color=c["text"]),
                                ft.Text("Handpicked rides for your next trip", size=12, color=c["muted"]),
                            ],
                        ),
                        ft.TextButton("View all", on_click=self.show_cars),
                    ],
                ),
                self.vehicle_list,
                self.status_message,
            ],
        )
        self.page.update()

    def show_cars(self, e=None):
        c = self.c
        self.set_screen("cars")
        search_field = ft.TextField(
            hint_text="Search cars or categories",
            prefix_icon=ft.Icons.SEARCH,
            border_radius=12,
            border_color=c["border"],
            focused_border_color=c["accent"],
            bgcolor=c["card_bg"],
            color=c["text"],
            hint_style=ft.TextStyle(color=c["muted"]),
            width=310,
            on_change=self.search_vehicles,
        )
        self.vehicle_list.controls = self.build_vehicle_cards()
        self.content_area.content = ft.Column(
            expand=True,
            scroll=ft.ScrollMode.AUTO,
            spacing=18,
            controls=[
                ft.Text("Browse cars", size=26, weight=ft.FontWeight.BOLD, color=c["text"]),
                search_field,
                self.vehicle_list,
                self.status_message,
            ],
        )
        self.page.update()

    def show_admin(self, e=None):
        self.set_screen("admin")
        self.content_area.content = self.admin_dashboard.build()
        self.page.update()

    def show_staff(self, e=None):
        self.set_screen("staff")
        self.content_area.content = self.staff_dashboard.build()
        self.page.update()

    def show_message(self, message):
        self.page.snack_bar = ft.SnackBar(ft.Text(message))
        self.page.snack_bar.open = True
        self.page.update()

    def search_vehicles(self, e):
        query = (e.control.value or "").strip().casefold()
        matches = [
            v for v in VEHICLES
            if query in v["name"].casefold() or query in v["category"].casefold()
        ]
        self.vehicle_list.controls = (
            self.build_vehicle_cards(matches)
            if matches
            else [ft.Text("No cars match your search.", color=self.c["muted"])]
        )
        self.status_message.value = f"{len(matches)} car(s) found." if query else ""
        self.page.update()

    # ---------- Reusable pieces ----------
    def build_vehicle_cards(self, vehicles=None):
        c = self.c
        if vehicles is None:
            vehicles = VEHICLES
        return [
            ft.Container(
                width=240,
                padding=18,
                bgcolor=c["card_bg"],
                border_radius=18,
                content=ft.Column(
                    spacing=12,
                    controls=[
                        ft.Container(
                            height=100,
                            alignment=ft.Alignment(0, 0),
                            bgcolor=c["soft_bg"],
                            border_radius=14,
                            content=ft.Icon(vehicle["icon"], size=54, color=c["accent"]),
                        ),
                        ft.Text(vehicle["name"], size=16, weight=ft.FontWeight.W_600, color=c["text"]),
                        ft.Text(f'{vehicle["category"]} · {vehicle["seats"]}', size=12, color=c["muted"]),
                        ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                ft.Text(vehicle["price"], size=18, weight=ft.FontWeight.BOLD, color=c["text"]),
                                ft.FilledButton(
                                    "Select",
                                    on_click=lambda e, name=vehicle["name"]: self.show_message(f"{name} selected."),
                                ),
                            ],
                        ),
                    ],
                ),
            )
            for vehicle in vehicles
        ]

    def stat_card(self, label, value, icon):
        c = self.c
        return ft.Container(
            expand=True,
            padding=18,
            bgcolor=c["card_bg"],
            border_radius=16,
            content=ft.Row(
                spacing=14,
                controls=[
                    ft.Container(
                        width=42,
                        height=42,
                        alignment=ft.Alignment(0, 0),
                        bgcolor=c["accent_soft"],
                        border_radius=12,
                        content=ft.Icon(icon, color=c["accent"], size=21),
                    ),
                    ft.Column(
                        spacing=3,
                        controls=[
                            ft.Text(label, size=12, color=c["muted"]),
                            ft.Text(value, size=21, weight=ft.FontWeight.BOLD, color=c["text"]),
                        ],
                    ),
                ],
            ),
        )


VEHICLES = [
    {"name": "Toyota Vios", "category": "Sedan", "transmission": "Automatic", "seats": "5 seats",
     "price": "₱89", "rating": "5.0", "icon": ft.Icons.DIRECTIONS_CAR_FILLED},
    {"name": "Mitsubishi Mirage G4", "category": "Sedan", "transmission": "Automatic", "seats": "5 seats",
     "price": "₱69", "rating": "4.9", "icon": ft.Icons.DIRECTIONS_CAR_FILLED},
    {"name": "Mitsubishi Xpander", "category": "MPV", "transmission": "Automatic", "seats": "7 seats",
     "price": "₱129", "rating": "5.0", "icon": ft.Icons.DIRECTIONS_CAR_FILLED},
    {"name": "Suzuki Every Wagon", "category": "Van", "transmission": "Automatic", "seats": "4 seats",
     "price": "₱99", "rating": "4.8", "icon": ft.Icons.AIRPORT_SHUTTLE},
    {"name": "Toyota Wigo", "category": "Hatchback", "transmission": "Automatic", "seats": "5 seats",
     "price": "₱59", "rating": "4.9", "icon": ft.Icons.DIRECTIONS_CAR_FILLED},
]


if __name__ == "__main__":
    ft.run(DriveEaseApp)

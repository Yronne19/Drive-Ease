import flet as ft


GREEN = "#176B52"
DARK = "#17352D"
MUTED = "#718078"
PAGE_BG = "#F4F7F5"
CARD_BG = "#FFFFFF"

VEHICLES = [
    {
        "name": "Toyota Vios",
        "category": "Sedan",
        "transmission": "Automatic",
        "seats": "5 seats",
        "price": "₱89",
        "rating": "5.0",
        "icon": ft.Icons.DIRECTIONS_CAR_FILLED,
    },
    {
        "name": "Mitsubishi Mirage G4",
        "category": "Sedan",
        "transmission": "Automatic",
        "seats": "5 seats",
        "price": "₱69",
        "rating": "4.9",
        "icon": ft.Icons.DIRECTIONS_CAR_FILLED,
    },
    {
        "name": "Mitsubishi Xpander",
        "category": "MPV",
        "transmission": "Automatic",
        "seats": "7 seats",
        "price": "₱129",
        "rating": "5.0",
        "icon": ft.Icons.DIRECTIONS_CAR_FILLED,
    },
    {
        "name": "Suzuki Every Wagon",
        "category": "Van",
        "transmission": "Automatic",
        "seats": "4 seats",
        "price": "₱99",
        "rating": "4.8",
        "icon": ft.Icons.AIRPORT_SHUTTLE,

    },
    {
        "name": "Toyota Wigo",
        "category": "Hatchback",
        "transmission": "Automatic",
        "seats": "5 seats",
        "price": "₱59",
        "rating": "4.9",
        "icon": ft.Icons.DIRECTIONS_CAR_FILLED,
    }
]


def main(page: ft.Page):
    page.title = "DriveEase | Car rentals"
    page.bgcolor = PAGE_BG
    page.padding = 0
    page.theme_mode = ft.ThemeMode.LIGHT

    status_message = ft.Text("", color=GREEN, size=13)
    vehicle_list = ft.Row(spacing=16, wrap=True)

    def select_vehicle(name: str):
        status_message.value = f"{name} selected. Booking details will be available soon."
        page.update()

    def vehicle_card(vehicle: dict):
        return ft.Container(
            width=250,
            padding=18,
            bgcolor=CARD_BG,
            border_radius=18,
            content=ft.Column(
                spacing=14,
                controls=[
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Container(
                                padding=ft.Padding.symmetric(horizontal=10, vertical=6),
                                bgcolor="#EAF4EF",
                                border_radius=20,
                                content=ft.Text(
                                    vehicle["category"],
                                    size=11,
                                    color=GREEN,
                                    weight=ft.FontWeight.W_600,
                                ),
                            ),
                            ft.Icon(
                                ft.Icons.FAVORITE_BORDER,
                                size=20,
                                color=MUTED,
                            ),
                        ],
                    ),
                    ft.Container(
                        height=112,
                        alignment=ft.Alignment(0, 0),
                        bgcolor="#F0F5F2",
                        border_radius=14,
                        content=ft.Icon(vehicle["icon"], size=62, color=GREEN),
                    ),
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Text(
                                vehicle["name"],
                                size=16,
                                weight=ft.FontWeight.W_600,
                                color=DARK,
                            ),
                            ft.Row(
                                spacing=4,
                                controls=[
                                    ft.Icon(ft.Icons.STAR, size=15, color="#E6A93A"),
                                    ft.Text(vehicle["rating"], size=12, color=DARK),
                                ],
                            ),
                        ],
                    ),
                    ft.Text(
                        f'{vehicle["transmission"]}  ·  {vehicle["seats"]}',
                        size=12,
                        color=MUTED,
                    ),
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Text(
                                vehicle["price"],
                                size=20,
                                weight=ft.FontWeight.BOLD,
                                color=DARK,
                            ),
                            ft.Text("/ day", size=12, color=MUTED),
                            ft.FilledButton(
                                "Select",
                                on_click=lambda _, name=vehicle["name"]: select_vehicle(name),
                                style=ft.ButtonStyle(
                                    bgcolor=GREEN,
                                    color=CARD_BG,
                                    shape=ft.RoundedRectangleBorder(radius=10),
                                ),
                            ),
                        ],
                    ),
                ],
            ),
        )

    def search_vehicles(_=None):
        query = search_field.value.strip().casefold()
        matches = [
            vehicle
            for vehicle in VEHICLES
            if query in vehicle["name"].casefold()
            or query in vehicle["category"].casefold()
        ]
        vehicle_list.controls = [vehicle_card(vehicle) for vehicle in matches]
        if not matches:
            vehicle_list.controls = [
                ft.Text("No cars match your search. Try another name or category.", color=MUTED)
            ]
        status_message.value = f"{len(matches)} car(s) found." if query else ""
        page.update()

    search_field = ft.TextField(
        hint_text="Search cars or categories",
        prefix_icon=ft.Icons.SEARCH,
        border_radius=12,
        border_color="#DDE6E0",
        focused_border_color=GREEN,
        bgcolor=CARD_BG,
        width=310,
        on_submit=search_vehicles,
    )

    def nav_item(label: str, icon: str, selected: bool = False):
        return ft.Container(
            padding=ft.Padding.symmetric(horizontal=14, vertical=12),
            border_radius=12,
            bgcolor="#EAF4EF" if selected else None,
            content=ft.Row(
                spacing=12,
                controls=[
                    ft.Icon(icon, size=19, color=GREEN if selected else MUTED),
                    ft.Text(
                        label,
                        size=14,
                        color=GREEN if selected else MUTED,
                        weight=ft.FontWeight.W_600 if selected else ft.FontWeight.NORMAL,
                    ),
                ],
            ),
        )

    sidebar = ft.Container(
        width=220,
        padding=22,
        bgcolor=CARD_BG,
        content=ft.Column(
            expand=True,
            spacing=24,
            controls=[
                ft.Row(
                    spacing=10,
                    controls=[
                        ft.Container(
                            width=38,
                            height=38,
                            alignment=ft.Alignment(0, 0),
                            bgcolor=GREEN,
                            border_radius=12,
                            content=ft.Icon(
                                ft.Icons.DIRECTIONS_CAR_FILLED,
                                color=CARD_BG,
                                size=22,
                            ),
                        ),
                        ft.Text("DriveEase", size=20, weight=ft.FontWeight.BOLD, color=DARK),
                    ],
                ),
                ft.Column(
                    spacing=7,
                    controls=[
                        nav_item("Dashboard", ft.Icons.DASHBOARD, selected=True),
                        nav_item("Browse cars", ft.Icons.DIRECTIONS_CAR_FILLED),
                        nav_item("My bookings", ft.Icons.BOOKMARK_BORDER),
                        nav_item("Settings", ft.Icons.SETTINGS),
                    ],
                ),
                ft.Container(expand=True),
                ft.Container(
                    padding=14,
                    bgcolor="#F4F7F5",
                    border_radius=14,
                    content=ft.Column(
                        spacing=6,
                        controls=[
                            ft.Text("Need a hand?", size=13, weight=ft.FontWeight.W_600, color=DARK),
                            ft.Text("Our team is here to help.", size=11, color=MUTED),
                            ft.TextButton("Contact support", style=ft.ButtonStyle(color=GREEN)),
                        ],
                    ),
                ),
            ],
        ),
    )

    hero = ft.Container(
        padding=26,
        bgcolor=DARK,
        border_radius=20,
        content=ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            controls=[
                ft.Column(
                    spacing=8,
                    controls=[
                        ft.Text("Your next trip starts here", size=24, weight=ft.FontWeight.BOLD, color=CARD_BG),
                        ft.Text(
                            "Find the right car and enjoy the ride.",
                            size=14,
                            color="#D0DDD7",
                        ),
                    ],
                ),
                ft.Icon(ft.Icons.DIRECTIONS_CAR_FILLED, size=58, color="#9BCBB5"),
            ],
        ),
    )

    content = ft.Column(
        expand=True,
        scroll=ft.ScrollMode.AUTO,
        spacing=22,
        controls=[
            ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Column(
                        spacing=4,
                        controls=[
                            ft.Text("Dashboard", size=26, weight=ft.FontWeight.BOLD, color=DARK),
                            ft.Text("Welcome back! Ready for your next drive?", size=13, color=MUTED),
                        ],
                    ),
                    ft.Row(
                        spacing=14,
                        controls=[
                            search_field,
                            ft.Container(
                                width=40,
                                height=40,
                                alignment=ft.Alignment(0, 0),
                                bgcolor="#E4EFE9",
                                border_radius=20,
                                content=ft.Text("JD", size=13, weight=ft.FontWeight.W_600, color=GREEN),
                            ),
                        ],
                    ),
                ],
            ),
            hero,
            ft.Row(
                spacing=14,
                controls=[
                    stat_card("Active bookings", "2", ft.Icons.EVENT_AVAILABLE),
                    stat_card("Cars available", "18", ft.Icons.DIRECTIONS_CAR_FILLED),
                    stat_card("Reward points", "640", ft.Icons.STAR),
                ],
            ),
            ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Column(
                        spacing=4,
                        controls=[
                            ft.Text("Popular cars", size=20, weight=ft.FontWeight.BOLD, color=DARK),
                            ft.Text("Handpicked rides for your next trip", size=12, color=MUTED),
                        ],
                    ),
                    ft.TextButton("View all", on_click=search_vehicles, style=ft.ButtonStyle(color=GREEN)),
                ],
            ),
            vehicle_list,
            status_message,
        ],
    )

    vehicle_list.controls = [vehicle_card(vehicle) for vehicle in VEHICLES]
    page.add(
        ft.Row(
            expand=True,
            spacing=0,
            controls=[
                sidebar,
                ft.Container(
                    expand=True,
                    padding=28,
                    content=content,
                ),
            ],
        )
    )


def stat_card(label: str, value: str, icon: str):
    return ft.Container(
        expand=True,
        padding=18,
        bgcolor=CARD_BG,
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
                        ft.Text(label, size=12, color=MUTED),
                        ft.Text(value, size=21, weight=ft.FontWeight.BOLD, color=DARK),
                    ],
                ),
            ],
        ),
    )


if __name__ == "__main__":
    ft.run(main)

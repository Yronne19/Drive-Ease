

import flet as ft


Icons = getattr(ft, "Icons", None) or ft.icons


BG = "#F3F6F4"             # app background
SURFACE = "#FFFFFF"        # sidebar and cards
PRIMARY = "#1E6B52"        # buttons, active text, icons
DARK = "#1B3B32"           # hero banner green
MINT = "#E2F1EA"           # tags, active nav, image area
TEXT = "#1E2925"
MUTED = "#6E7873"
BORDER = "#E4EAE7"
STAR = "#F0A51B"
HEART = "#D64545"

CATEGORIES = ["All", "Economy", "Comfort", "SUV", "Luxury", "Sports",
              "Electric", "Van", "Pickup", "Convertible"]

SORT_OPTIONS = ["Popular", "Price: low to high", "Price: high to low", "Top rated"]


CATEGORY_ICONS = {
    "Economy": Icons.DIRECTIONS_CAR,
    "Comfort": Icons.DIRECTIONS_CAR,
    "SUV": Icons.DIRECTIONS_CAR_FILLED,
    "Luxury": Icons.DIRECTIONS_CAR_FILLED,
    "Sports": Icons.SPORTS_SCORE,
    "Electric": Icons.ELECTRIC_CAR,
    "Van": Icons.AIRPORT_SHUTTLE,
    "Pickup": Icons.LOCAL_SHIPPING,
    "Convertible": Icons.WB_SUNNY,
}

CARS = [
    {"name": "Honda Civic", "category": "Economy", "trans": "Automatic", "seats": 5, "fuel": "Gasoline", "price": 48, "rating": 4.8},
    {"name": "Toyota Vios", "category": "Economy", "trans": "Manual", "seats": 5, "fuel": "Gasoline", "price": 35, "rating": 4.6},
    {"name": "Mitsubishi Mirage", "category": "Economy", "trans": "Automatic", "seats": 5, "fuel": "Gasoline", "price": 30, "rating": 4.4},
    {"name": "Toyota Camry", "category": "Comfort", "trans": "Automatic", "seats": 5, "fuel": "Hybrid", "price": 65, "rating": 4.9},
    {"name": "Honda Accord", "category": "Comfort", "trans": "Automatic", "seats": 5, "fuel": "Gasoline", "price": 62, "rating": 4.7},
    {"name": "Mazda 6", "category": "Comfort", "trans": "Automatic", "seats": 5, "fuel": "Gasoline", "price": 58, "rating": 4.6},
    {"name": "Jeep Wrangler", "category": "SUV", "trans": "Automatic", "seats": 5, "fuel": "Gasoline", "price": 89, "rating": 5.0},
    {"name": "Toyota Fortuner", "category": "SUV", "trans": "Automatic", "seats": 7, "fuel": "Diesel", "price": 79, "rating": 4.8},
    {"name": "Ford Everest", "category": "SUV", "trans": "Automatic", "seats": 7, "fuel": "Diesel", "price": 82, "rating": 4.7},
    {"name": "Mercedes-Benz E-Class", "category": "Luxury", "trans": "Automatic", "seats": 5, "fuel": "Gasoline", "price": 150, "rating": 4.9},
    {"name": "BMW 5 Series", "category": "Luxury", "trans": "Automatic", "seats": 5, "fuel": "Gasoline", "price": 145, "rating": 4.8},
    {"name": "Ford Mustang", "category": "Sports", "trans": "Automatic", "seats": 4, "fuel": "Gasoline", "price": 120, "rating": 4.8},
    {"name": "Porsche 911", "category": "Sports", "trans": "Automatic", "seats": 4, "fuel": "Gasoline", "price": 220, "rating": 4.9},
    {"name": "Tesla Model 3", "category": "Electric", "trans": "Automatic", "seats": 5, "fuel": "Electric", "price": 95, "rating": 4.9},
    {"name": "BYD Atto 3", "category": "Electric", "trans": "Automatic", "seats": 5, "fuel": "Electric", "price": 70, "rating": 4.6},
    {"name": "Toyota HiAce", "category": "Van", "trans": "Manual", "seats": 12, "fuel": "Diesel", "price": 110, "rating": 4.7},
    {"name": "Kia Carnival", "category": "Van", "trans": "Automatic", "seats": 8, "fuel": "Diesel", "price": 100, "rating": 4.8},
    {"name": "Toyota Hilux", "category": "Pickup", "trans": "Manual", "seats": 5, "fuel": "Diesel", "price": 75, "rating": 4.7},
    {"name": "Ford Ranger", "category": "Pickup", "trans": "Automatic", "seats": 5, "fuel": "Diesel", "price": 78, "rating": 4.6},
    {"name": "Mazda MX-5 Miata", "category": "Convertible", "trans": "Manual", "seats": 2, "fuel": "Gasoline", "price": 105, "rating": 4.8},
]


# ------------------------------------------------------------------
# Small helpers
# ------------------------------------------------------------------
def pad(h=0, v=0):
   
    return ft.Padding(left=h, top=v, right=h, bottom=v)


def outline(color=BORDER, width=1):
    side = ft.BorderSide(width, color)
    return ft.Border(left=side, top=side, right=side, bottom=side)


def B(text, size=14, color=TEXT, weight=ft.FontWeight.W_600):
    return ft.Text(text, size=size, color=color, weight=weight)


# ------------------------------------------------------------------
# App
# ------------------------------------------------------------------
def main(page: ft.Page):
    page.title = "DriveEase | Car Rentals"
    page.bgcolor = BG
    page.padding = 0
    page.theme_mode = ft.ThemeMode.LIGHT
    page.theme = ft.Theme(color_scheme_seed=PRIMARY, font_family="Segoe UI")
    try:                                   # Flet 0.23+
        page.window.width, page.window.height = 1320, 840
        page.window.min_width, page.window.min_height = 1000, 640
    except AttributeError:                 # older Flet
        page.window_width, page.window_height = 1320, 840

    state = {
        "category": "All",
        "sort": "Popular",
        "query": "",
        "favorites": set(),
        "fav_only": False,
        "selected": None,
    }

    # -------------------- sidebar --------------------
    def nav_item(label, icon, active=False):
        def clicked(e):
            if not active:
                set_status(f"{label} isn't part of this demo. Hook it up to your own page.")
        return ft.Container(
            content=ft.Row(
                [ft.Icon(icon, color=PRIMARY if active else MUTED, size=22),
                 ft.Text(label, size=15, color=PRIMARY if active else "#4A5550",
                         weight=ft.FontWeight.W_600 if active else ft.FontWeight.NORMAL)],
                spacing=14,
            ),
            bgcolor=MINT if active else None,
            border_radius=12,
            padding=pad(18, 14),
            ink=True,
            on_click=clicked,
        )

    support_link = ft.Container(
        content=B("Contact support", 15, PRIMARY),
        on_click=lambda e: set_status("Support request sent. We'll reach out soon."),
        padding=pad(0, 4),
    )

    sidebar = ft.Container(
        width=270,
        bgcolor=SURFACE,
        padding=ft.Padding(left=26, top=28, right=26, bottom=28),
        content=ft.Column(
            [
                ft.Row(
                    [ft.Container(
                        content=ft.Icon(Icons.DIRECTIONS_CAR, color="white", size=26),
                        width=48, height=48, bgcolor=PRIMARY, border_radius=12,
                        alignment=ft.Alignment(0, 0),
                     ),
                     ft.Text("DriveEase", size=22, weight=ft.FontWeight.BOLD, color=DARK)],
                    spacing=12,
                ),
                ft.Container(height=24),
                nav_item("Dashboard", Icons.DASHBOARD),
                nav_item("Browse cars", Icons.DIRECTIONS_CAR, active=True),
                nav_item("My bookings", Icons.BOOKMARK_BORDER),
                nav_item("Settings", Icons.SETTINGS),
                ft.Container(expand=True),
                ft.Container(
                    bgcolor=BG,
                    border_radius=14,
                    padding=pad(18, 16),
                    content=ft.Column(
                        [B("Need a hand?", 14),
                         ft.Text("Our team is here to help.", size=12, color=MUTED),
                         support_link],
                        spacing=4,
                    ),
                ),
            ],
            spacing=6,
            expand=True,
        ),
    )

    # -------------------- header --------------------
    search = ft.TextField(
        hint_text="Search cars or categories",
        prefix_icon=Icons.SEARCH,
        width=380,
        height=52,
        border_radius=12,
        bgcolor=SURFACE,
        border_color=BORDER,
        focused_border_color=PRIMARY,
        cursor_color=PRIMARY,
        text_size=15,
        content_padding=pad(14, 12),
        on_change=lambda e: (state.update(query=e.control.value.strip().lower()), refresh()),
    )

    avatar = ft.Container(
        content=B("JD", 13, PRIMARY, ft.FontWeight.BOLD),
        width=46, height=46, bgcolor=MINT, border_radius=23,
        alignment=ft.Alignment(0, 0),
    )

    header = ft.Row(
        [
            ft.Column(
                [ft.Text("Browse cars", size=30, weight=ft.FontWeight.BOLD, color=TEXT),
                 ft.Text("Find the perfect ride for every kind of trip.", size=14, color=MUTED)],
                spacing=2,
            ),
            ft.Row([search, avatar], spacing=16),
        ],
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        vertical_alignment=ft.CrossAxisAlignment.START,
    )

    # -------------------- chips --------------------
    def chip(label, selected, on_click, icon=None):
        parts = []
        if icon:
            parts.append(ft.Icon(icon, size=16, color="white" if selected else PRIMARY))
        parts.append(B(label, 13, "white" if selected else PRIMARY))
        return ft.Container(
            content=ft.Row(parts, spacing=6, tight=True),
            bgcolor=PRIMARY if selected else MINT,
            border_radius=20,
            padding=pad(16, 9),
            ink=True,
            on_click=on_click,
        )

    category_row = ft.Row(wrap=True, spacing=10, run_spacing=10)
    sort_row = ft.Row(spacing=8, wrap=True)
    fav_holder = ft.Container()

    def build_chips():
        category_row.controls = [
            chip(c, c == state["category"],
                 lambda e, c=c: (state.update(category=c), refresh()),
                 None if c == "All" else CATEGORY_ICONS.get(c))
            for c in CATEGORIES
        ]
        sort_row.controls = [
            chip(s, s == state["sort"], lambda e, s=s: (state.update(sort=s), refresh()))
            for s in SORT_OPTIONS
        ]
        on = state["fav_only"]
        fav_holder.content = ft.Container(
            content=ft.Row(
                [ft.Icon(Icons.FAVORITE if on else Icons.FAVORITE_BORDER, size=16,
                         color="white" if on else HEART),
                 B("Favorites only", 13, "white" if on else PRIMARY)],
                spacing=6, tight=True,
            ),
            bgcolor=PRIMARY if on else SURFACE,
            border=None if on else outline(),
            border_radius=20,
            padding=pad(16, 9),
            ink=True,
            on_click=lambda e: (state.update(fav_only=not state["fav_only"]), refresh()),
        )

    count_text = ft.Text("", size=14, color=MUTED)
    status = ft.Text("", size=14, color=PRIMARY)

    # -------------------- cards --------------------
    grid = ft.GridView(
        expand=True,
        max_extent=310,
        child_aspect_ratio=0.68,
        spacing=20,
        run_spacing=20,
    )

    def toggle_fav(name):
        favs = state["favorites"]
        favs.discard(name) if name in favs else favs.add(name)
        refresh()

    def select_car(car):
        state["selected"] = car["name"]
        set_status(f"{car['name']} selected. Booking details will be available soon.", update=False)
        refresh()

    def car_card(car):
        fav = car["name"] in state["favorites"]
        chosen = car["name"] == state["selected"]
        spec = f"{car['trans']} · {car['seats']} seats · {car['fuel']}"

        select_btn = ft.Container(
            content=ft.Row(
                ([ft.Icon(Icons.CHECK, color="white", size=16)] if chosen else [])
                + [B("Selected" if chosen else "Select", 14, "white")],
                spacing=4, tight=True,
            ),
            bgcolor=DARK if chosen else PRIMARY,
            border_radius=10,
            padding=pad(22, 10),
            ink=True,
            on_click=lambda e, c=car: select_car(c),
        )

        return ft.Container(
            bgcolor=SURFACE,
            border_radius=18,
            border=outline(PRIMARY, 2) if chosen else outline(),
            padding=20,
            content=ft.Column(
                [
                    # tag + heart
                    ft.Row(
                        [ft.Container(
                            content=B(car["category"], 12, PRIMARY),
                            bgcolor=MINT, border_radius=16, padding=pad(12, 6),
                         ),
                         ft.IconButton(
                            icon=Icons.FAVORITE if fav else Icons.FAVORITE_BORDER,
                            icon_color=HEART if fav else MUTED,
                            icon_size=22,
                            tooltip="Remove from favorites" if fav else "Add to favorites",
                            on_click=lambda e, n=car["name"]: toggle_fav(n),
                         )],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    # image area
                    ft.Container(
                        content=ft.Icon(CATEGORY_ICONS.get(car["category"], Icons.DIRECTIONS_CAR),
                                        color=PRIMARY, size=72),
                        bgcolor=MINT,
                        border_radius=14,
                        height=130,
                        alignment=ft.Alignment(0, 0),
                    ),
                    # name + rating
                    ft.Row(
                        [ft.Text(car["name"], size=16, weight=ft.FontWeight.W_600, color=TEXT,
                                 expand=True, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                         ft.Row([ft.Icon(Icons.STAR, color=STAR, size=16),
                                 ft.Text(f"{car['rating']:.1f}", size=13, color=TEXT)],
                                spacing=3, tight=True)],
                    ),
                    ft.Text(spec, size=12, color=MUTED),
                    ft.Container(expand=True),
                    # price + select
                    ft.Row(
                        [ft.Column([ft.Text(f"${car['price']}", size=22,
                                            weight=ft.FontWeight.BOLD, color=TEXT),
                                    ft.Text("/ day", size=12, color=MUTED)],
                                   spacing=0),
                         select_btn],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                ],
                spacing=10,
            ),
        )

    empty_state = ft.Container(
        visible=False,
        padding=pad(0, 40),
        content=ft.Column(
            [ft.Icon(Icons.SEARCH_OFF, color=MUTED, size=40),
             B("No cars match your filters", 17),
             ft.Text("Try another category or clear your search.", size=14, color=MUTED)],
            spacing=6,
        ),
    )

    # -------------------- filtering --------------------
    def filtered_cars():
        q = state["query"]
        cars = [
            c for c in CARS
            if (state["category"] == "All" or c["category"] == state["category"])
            and (not state["fav_only"] or c["name"] in state["favorites"])
            and (not q or any(q in c[k].lower() for k in ("name", "category", "fuel")))
        ]
        if state["sort"] == "Price: low to high":
            cars.sort(key=lambda c: c["price"])
        elif state["sort"] == "Price: high to low":
            cars.sort(key=lambda c: c["price"], reverse=True)
        elif state["sort"] == "Top rated":
            cars.sort(key=lambda c: c["rating"], reverse=True)
        return cars

    def refresh():
        build_chips()
        cars = filtered_cars()
        grid.controls = [car_card(c) for c in cars]
        grid.visible = bool(cars)
        empty_state.visible = not cars
        where = "" if state["category"] == "All" else f" in {state['category']}"
        count_text.value = f"Showing {len(cars)} {'car' if len(cars) == 1 else 'cars'}{where}"
        page.update()

    def set_status(text, update=True):
        status.value = text
        if update:
            page.update()

    # -------------------- layout --------------------
    content = ft.Container(
        expand=True,
        padding=ft.Padding(left=36, top=28, right=36, bottom=18),
        content=ft.Column(
            [
                header,
                ft.Container(height=14),
                B("Categories", 17),
                category_row,
                ft.Container(height=4),
                ft.Row(
                    [count_text,
                     ft.Row([fav_holder, ft.Text("Sort by", size=14, color=MUTED), sort_row],
                            spacing=10)],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                grid,
                empty_state,
                status,
            ],
            spacing=12,
            expand=True,
        ),
    )

    page.add(ft.Row([sidebar, content], spacing=0, expand=True,
                    vertical_alignment=ft.CrossAxisAlignment.STRETCH))
    refresh()


if __name__ == "__main__":
    if hasattr(ft, "run"):
        ft.run(main)      # Flet 1.0+
    else:
        ft.app(main)      # older Flet
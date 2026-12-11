"""Drive Ease - Fleet management screen (Flet, OOP structure)."""
from dataclasses import dataclass

import flet as ft


# --------------------------------------------------------------------------- #
# Theme
# --------------------------------------------------------------------------- #
class Theme:
    SIDEBAR_BG = "#163A2E"
    SIDEBAR_ACTIVE = "#21493B"
    PAGE_BG = "#F4F6F3"
    CARD_BG = "#FFFFFF"
    BORDER = "#E6EAE6"
    ACCENT = "#C6F135"
    TEXT = "#14201B"
    MUTED = "#8A948E"
    SIDEBAR_TEXT = "#B7C7BF"

    STATUS = {  # status -> (background, foreground)
        "Available": ("#E3F6E8", "#2E8B4E"),
        "On rent": ("#E4EEFB", "#3567B5"),
        "Maintenance": ("#FCEFD6", "#B7791F"),
    }


# --------------------------------------------------------------------------- #
# Models / data
# --------------------------------------------------------------------------- #
@dataclass
class Vehicle:
    name: str
    vehicle_id: str
    plate: str
    category: str
    daily_rate: int
    odometer: int
    status: str


class VehicleRepository:
    """Single place the UI gets vehicle data from (swap for an API/DB later)."""

    def __init__(self) -> None:
        self._vehicles = [
            Vehicle("Toyota Corolla", "DE-104", "ABC 124", "Sedan · Automatic", 65, 18240, "Available"),
            Vehicle("Honda CR-V", "DE-108", "DEF 482", "SUV · Automatic", 85, 24100, "On rent"),
            Vehicle("Hyundai Tucson", "DE-126", "GHI 703", "SUV · Automatic", 55, 15680, "Available"),
            Vehicle("Kia Sportage", "DE-118", "JKL 832", "SUV · Automatic", 80, 21120, "Available"),
            Vehicle("Nissan Almera", "DE-112", "MNO 238", "Sedan · Manual", 55, 32800, "Maintenance"),
            Vehicle("Toyota Fortuner", "DE-132", "PQR 918", "SUV · Automatic", 105, 12460, "On rent"),
            Vehicle("Suzuki Swift", "DE-115", "STU 529", "Hatchback · Auto", 55, 19340, "Available"),
            Vehicle("Honda Civic", "DE-121", "VWX 671", "Sedan · Automatic", 70, 28900, "Maintenance"),
        ]

    def search(self, query: str = "", status: str = "All vehicles") -> list[Vehicle]:
        query = query.strip().lower()
        result = []
        for v in self._vehicles:
            if status != "All vehicles" and v.status != status:
                continue
            haystack = f"{v.name} {v.vehicle_id} {v.plate}".lower()
            if query and query not in haystack:
                continue
            result.append(v)
        return result

    def total(self) -> int:
        return len(self._vehicles)


# --------------------------------------------------------------------------- #
# Small reusable components
# --------------------------------------------------------------------------- #
class StatusBadge(ft.Container):
    def __init__(self, status: str):
        bg, fg = Theme.STATUS.get(status, ("#EEE", "#555"))
        super().__init__(
            content=ft.Text(status, size=11, color=fg, weight=ft.FontWeight.W_500),
            bgcolor=bg,
            padding=ft.Padding.symmetric(horizontal=10, vertical=3),
            border_radius=6,
        )


class PrimaryButton(ft.Container):
    def __init__(self, text: str, icon=ft.Icons.ADD, on_click=None):
        super().__init__(
            content=ft.Row(
                [ft.Icon(icon, size=14, color=Theme.TEXT), ft.Text(text, size=12, weight=ft.FontWeight.W_600, color=Theme.TEXT)],
                spacing=6,
                tight=True,
            ),
            bgcolor=Theme.ACCENT,
            padding=ft.Padding.symmetric(horizontal=16, vertical=10),
            border_radius=8,
            on_click=on_click,
            ink=True,
        )


class OutlineChip(ft.Container):
    def __init__(self, text: str, icon=None, on_click=None):
        row = [ft.Text(text, size=12, color=Theme.TEXT)]
        if icon:
            row.append(ft.Icon(icon, size=14, color=Theme.TEXT))
        super().__init__(
            content=ft.Row(row, spacing=6, tight=True),
            bgcolor=Theme.CARD_BG,
            border=ft.Border.all(1, Theme.BORDER),
            border_radius=8,
            padding=ft.Padding.symmetric(horizontal=14, vertical=9),
            on_click=on_click,
            ink=True,
        )


class StatCard(ft.Container):
    def __init__(self, label: str, value: str, caption: str):
        super().__init__(
            expand=True,
            bgcolor=Theme.CARD_BG,
            border=ft.Border.all(1, Theme.BORDER),
            border_radius=12,
            padding=20,
            content=ft.Column(
                [
                    ft.Text(label, size=12, color=Theme.MUTED),
                    ft.Text(value, size=28, weight=ft.FontWeight.BOLD, color=Theme.TEXT),
                    ft.Text(caption, size=11, color=Theme.MUTED),
                ],
                spacing=6,
            ),
        )


# --------------------------------------------------------------------------- #
# Layout pieces
# --------------------------------------------------------------------------- #
class Sidebar(ft.Container):
    NAV_ITEMS = [
        ("Overview", ft.Icons.GRID_VIEW_OUTLINED),
        ("Reservations", ft.Icons.CALENDAR_MONTH_OUTLINED),
        ("Fleet management", ft.Icons.DIRECTIONS_CAR_OUTLINED),
        ("Transactions", ft.Icons.RECEIPT_LONG_OUTLINED),
        ("Rental history", ft.Icons.HISTORY),
        ("Team & access", ft.Icons.PERSON_OUTLINE),
        ("Settings", ft.Icons.SETTINGS_OUTLINED),
    ]

    def __init__(self, active: str = "Fleet management", on_navigate=None):
        super().__init__(width=240, bgcolor=Theme.SIDEBAR_BG, padding=ft.Padding.symmetric(horizontal=16, vertical=24))
        self.active = active
        self.on_navigate = on_navigate
        self.content = ft.Column(
            [
                self._brand(),
                ft.Container(height=24),
                ft.Text("WORKSPACE", size=10, color=Theme.SIDEBAR_TEXT),
                *[self._nav_item(label, icon) for label, icon in self.NAV_ITEMS],
                ft.Container(expand=True),
                self._promo(),
                self._profile(),
            ],
            spacing=4,
            expand=True,
        )

    def _brand(self) -> ft.Control:
        return ft.Column(
            [
                ft.Text("drive ease", size=22, weight=ft.FontWeight.BOLD, color="white"),
                ft.Text("CAR RENTAL MANAGER", size=8, color=Theme.SIDEBAR_TEXT),
            ],
            spacing=0,
        )

    def _nav_item(self, label: str, icon) -> ft.Container:
        is_active = label == self.active
        color = "white" if is_active else Theme.SIDEBAR_TEXT
        return ft.Container(
            content=ft.Row([ft.Icon(icon, size=16, color=color), ft.Text(label, size=12, color=color)], spacing=12),
            bgcolor=Theme.SIDEBAR_ACTIVE if is_active else None,
            border=ft.Border.only(left=ft.BorderSide(3, Theme.ACCENT)) if is_active else None,
            border_radius=8,
            padding=ft.Padding.symmetric(horizontal=12, vertical=11),
            on_click=lambda e, name=label: self.on_navigate and self.on_navigate(name),
            ink=True,
        )

    def _promo(self) -> ft.Container:
        return ft.Container(
            bgcolor=Theme.SIDEBAR_ACTIVE,
            border_radius=12,
            padding=16,
            content=ft.Column(
                [
                    ft.Text("A little less admin.", size=12, weight=ft.FontWeight.W_600, color="white"),
                    ft.Text("A lot more open road.", size=10, color=Theme.SIDEBAR_TEXT),
                    ft.Text("Explore your plan ↗", size=11, weight=ft.FontWeight.W_600, color=Theme.ACCENT),
                ],
                spacing=4,
            ),
        )

    def _profile(self) -> ft.Container:
        return ft.Container(
            padding=ft.Padding.only(top=12),
            content=ft.Row(
                [
                    ft.Column(
                        [
                            ft.Text("Alex Morgan", size=12, weight=ft.FontWeight.W_600, color="white"),
                            ft.Text("Workspace manager", size=10, color=Theme.SIDEBAR_TEXT),
                        ],
                        spacing=0,
                    ),
                    ft.Icon(ft.Icons.NORTH_EAST, size=14, color=Theme.SIDEBAR_TEXT),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            ),
        )


class TopBar(ft.Container):
    def __init__(self, crumbs: tuple[str, str]):
        super().__init__(
            bgcolor=Theme.CARD_BG,
            border=ft.Border.only(bottom=ft.BorderSide(1, Theme.BORDER)),
            padding=ft.Padding.symmetric(horizontal=32, vertical=14),
            content=ft.Row(
                [
                    ft.Row(
                        [
                            ft.Text(crumbs[0], size=11, color=Theme.MUTED),
                            ft.Text("/", size=11, color=Theme.MUTED),
                            ft.Text(crumbs[1], size=11, color=Theme.TEXT),
                        ],
                        spacing=10,
                    ),
                    ft.Row(
                        [
                            ft.TextField(
                                hint_text="Search anything...",
                                prefix_icon=ft.Icons.SEARCH,
                                width=260,
                                height=38,
                                text_size=12,
                                content_padding=ft.Padding.symmetric(horizontal=10),
                                border_radius=10,
                                border_color=Theme.BORDER,
                                bgcolor=Theme.PAGE_BG,
                            ),
                            ft.Icon(ft.Icons.HELP_OUTLINE, size=18, color=Theme.MUTED),
                            ft.Icon(ft.Icons.NOTIFICATIONS_NONE, size=18, color=Theme.MUTED),
                            ft.Text("HQ ⌄", size=12, color=Theme.TEXT),
                        ],
                        spacing=16,
                    ),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            ),
        )


# --------------------------------------------------------------------------- #
# Vehicle table
# --------------------------------------------------------------------------- #
class VehicleTable(ft.Column):
    """Column header + body rows; call `.refresh(vehicles)` to re-render."""

    # (header, flex)
    COLUMNS = [
        ("VEHICLE", 3), ("VEHICLE ID / PLATE", 3), ("CATEGORY", 3),
        ("DAILY RATE", 2), ("ODOMETER", 2), ("STATUS", 2),
    ]

    def __init__(self, vehicles: list[Vehicle]):
        super().__init__(spacing=0)
        self.body = ft.Column(spacing=0)
        self.footer_text = ft.Text("", size=11, color=Theme.MUTED)
        self.controls = [self._header(), self.body, self._footer()]
        self.refresh(vehicles, update=False)

    # -- builders
    def _header(self) -> ft.Container:
        cells = [ft.Container(ft.Text(t, size=10, color=Theme.MUTED, weight=ft.FontWeight.W_600), expand=f) for t, f in self.COLUMNS]
        cells.append(ft.Container(width=30))
        return ft.Container(
            ft.Row(cells),
            padding=ft.Padding.symmetric(horizontal=20, vertical=12),
            border=ft.Border.only(bottom=ft.BorderSide(1, Theme.BORDER)),
        )

    def _row(self, v: Vehicle) -> ft.Container:
        def cell(text: str, flex: int, bold=False):
            return ft.Container(
                ft.Text(text, size=12, color=Theme.TEXT, weight=ft.FontWeight.W_600 if bold else None),
                expand=flex,
            )

        return ft.Container(
            ft.Row(
                [
                    cell(v.name, 3, bold=True),
                    cell(f"{v.vehicle_id} · {v.plate}", 3),
                    cell(v.category, 3),
                    cell(f"${v.daily_rate} / day", 2),
                    cell(f"{v.odometer:,} km", 2),
                    ft.Container(ft.Row([StatusBadge(v.status)]), expand=2),
                    ft.Icon(ft.Icons.MORE_HORIZ, size=16, color=Theme.MUTED),
                ],
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            padding=ft.Padding.symmetric(horizontal=20, vertical=14),
            border=ft.Border.only(bottom=ft.BorderSide(1, Theme.BORDER)),
            ink=True,
        )

    def _footer(self) -> ft.Container:
        pager = ft.Row(
            [
                ft.Text("← Previous", size=11, color=Theme.MUTED),
                ft.Container(ft.Text("1", size=11, weight=ft.FontWeight.W_600), bgcolor=Theme.ACCENT,
                             border_radius=6, padding=ft.Padding.symmetric(horizontal=9, vertical=4)),
                ft.Text("2", size=11, color=Theme.MUTED),
                ft.Text("3", size=11, color=Theme.MUTED),
                ft.Text("Next →", size=11, color=Theme.TEXT),
            ],
            spacing=14,
        )
        return ft.Container(
            ft.Row([self.footer_text, pager], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            padding=ft.Padding.symmetric(horizontal=20, vertical=14),
        )

    # -- public API
    def refresh(self, vehicles: list[Vehicle], total: int | None = None, update: bool = True) -> None:
        self.body.controls = [self._row(v) for v in vehicles]
        self.footer_text.value = f"Showing 1-{len(vehicles)} of {total or len(vehicles)} results"
        if update:
            self.update()


# --------------------------------------------------------------------------- #
# Fleet management page
# --------------------------------------------------------------------------- #
class FleetTabs(ft.Row):
    TABS = ["All vehicles", "Available", "On rent", "Maintenance"]

    def __init__(self, on_change):
        super().__init__(spacing=28)
        self.on_change = on_change
        self.selected = self.TABS[0]
        self._render()

    def _render(self) -> None:
        self.controls = [self._tab(t) for t in self.TABS]

    def _tab(self, name: str) -> ft.Container:
        active = name == self.selected
        return ft.Container(
            ft.Text(name, size=12, color=Theme.TEXT if active else Theme.MUTED,
                    weight=ft.FontWeight.W_600 if active else None),
            padding=ft.Padding.only(bottom=10),
            border=ft.Border.only(bottom=ft.BorderSide(2, Theme.ACCENT if active else "transparent")),
            on_click=lambda e, n=name: self._select(n),
        )

    def _select(self, name: str) -> None:
        self.selected = name
        self._render()
        self.update()
        self.on_change(name)


class FleetManagementPage(ft.Container):
    def __init__(self, repo: VehicleRepository):
        super().__init__(expand=True, bgcolor=Theme.PAGE_BG)
        self.repo = repo
        self.status_filter = "All vehicles"

        self.search_field = ft.TextField(
            hint_text="Search by name, ID, or vehicle",
            prefix_icon=ft.Icons.SEARCH,
            height=40, text_size=12, expand=True,
            border_radius=8, border_color=Theme.BORDER, bgcolor=Theme.PAGE_BG,
            content_padding=ft.Padding.symmetric(horizontal=10),
            on_change=self._on_filter_change,
        )
        self.tabs = FleetTabs(on_change=self._on_tab_change)
        self.table = VehicleTable(self.repo.search())

        self.content = ft.Column(
            [
                TopBar(("Operations", "Fleet management")),
                ft.Container(
                    expand=True,
                    padding=32,
                    content=ft.Column(
                        [self._title_row(), self._stats_row(), self._table_card()],
                        spacing=24,
                        scroll=ft.ScrollMode.AUTO,
                    ),
                ),
            ],
            spacing=0,
        )

    def _title_row(self) -> ft.Row:
        return ft.Row(
            [
                ft.Column(
                    [
                        ft.Text("Fleet management", size=26, weight=ft.FontWeight.BOLD, color=Theme.TEXT),
                        ft.Text("Keep every vehicle ready for its next journey.", size=12, color=Theme.MUTED),
                    ],
                    spacing=2,
                ),
                PrimaryButton("Add vehicle"),
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        )

    def _stats_row(self) -> ft.Row:
        return ft.Row(
            [
                StatCard("Total vehicles", "56", "Across 3 branches"),
                StatCard("Available now", "18", "Ready to rent"),
                StatCard("On rent", "32", "57% of your fleet"),
                StatCard("In maintenance", "06", "2 due back today"),
            ],
            spacing=16,
        )

    def _table_card(self) -> ft.Container:
        toolbar = ft.Row(
            [
                self.search_field,
                OutlineChip("Status", ft.Icons.KEYBOARD_ARROW_DOWN),
                OutlineChip("Jun 01 – Jun 30", ft.Icons.KEYBOARD_ARROW_DOWN),
                OutlineChip("Export", ft.Icons.FILE_DOWNLOAD_OUTLINED),
            ],
            spacing=10,
        )
        return ft.Container(
            bgcolor=Theme.CARD_BG,
            border=ft.Border.all(1, Theme.BORDER),
            border_radius=12,
            content=ft.Column(
                [
                    ft.Container(
                        padding=ft.Padding.only(left=20, right=20, top=18, bottom=0),
                        content=ft.Column([self.tabs, toolbar], spacing=14),
                    ),
                    self.table,
                ],
                spacing=8,
            ),
        )

    # -- events
    def _on_tab_change(self, name: str) -> None:
        self.status_filter = name
        self._apply_filters()

    def _on_filter_change(self, e) -> None:
        self._apply_filters()

    def _apply_filters(self) -> None:
        vehicles = self.repo.search(self.search_field.value or "", self.status_filter)
        self.table.refresh(vehicles, total=self.repo.total())


# --------------------------------------------------------------------------- #
# App shell
# --------------------------------------------------------------------------- #
class DriveEaseApp:
    def __init__(self, page: ft.Page):
        self.page = page
        self.repo = VehicleRepository()
        self._configure_page()
        self._build()

    def _configure_page(self) -> None:
        self.page.title = "Drive Ease"
        self.page.padding = 0
        self.page.bgcolor = Theme.PAGE_BG
        self.page.window.width = 1360
        self.page.window.height = 820
        self.page.theme = ft.Theme(font_family="Inter")

    def _build(self) -> None:
        self.page.add(
            ft.Row(
                [
                    Sidebar(active="Fleet management", on_navigate=self.navigate),
                    FleetManagementPage(self.repo),
                ],
                spacing=0,
                expand=True,
            )
        )

    def navigate(self, destination: str) -> None:
        # Hook up other screens (Overview, Reservations, Settings...) here.
        print(f"Navigate -> {destination}")


def main(page: ft.Page) -> None:
    DriveEaseApp(page)


if __name__ == "__main__":
    ft.run(main)

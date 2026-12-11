from dataclasses import dataclass
from typing import Callable, Optional

import flet as ft


# ======================================================================
# Theme
# ======================================================================
class Theme:
    SIDEBAR_BG = "#123228"
    SIDEBAR_ACTIVE = "#1F4A3B"
    SIDEBAR_TEXT = "#9FB5AC"
    PAGE_BG = "#F4F5F1"
    CARD_BG = "#FFFFFF"
    TABLE_HEAD_BG = "#FAFAF8"
    BORDER = "#E6E8E3"
    TEXT = "#14201B"
    MUTED = "#7B857F"
    LIME = "#C8F135"
    GREEN_DARK = "#1B5E3F"


# ======================================================================
# Models / data layer
# ======================================================================
@dataclass(frozen=True)
class Rental:
    reservation_id: str
    customer: str
    vehicle: str
    period: str
    total: float
    status: str  # "Completed" | "Late return" | "Cancelled"

    @property
    def total_label(self) -> str:
        return f"${self.total:,.2f}"


class RentalRepository:
    """Swap this out later for a real API / database call."""

    def __init__(self):
        self._rentals = [
            Rental("#RE-2032", "Olivia Bennett", "Toyota Corolla", "Jun 12 – Jun 15", 195, "Completed"),
            Rental("#RE-2031", "James Wilson", "Honda CR-V", "Jun 10 – Jun 14", 340, "Completed"),
            Rental("#RE-2030", "Sophie Chen", "Hyundai Tucson", "Jun 09 – Jun 13", 275, "Completed"),
            Rental("#RE-2029", "Daniel Kim", "Kia Sportage", "Jun 07 – Jun 10", 240, "Late return"),
            Rental("#RE-2028", "Lucas Martin", "Nissan Almera", "Jun 06 – Jun 09", 165, "Completed"),
            Rental("#RE-2027", "Emma Davis", "Toyota Fortuner", "Jun 04 – Jun 08", 525, "Completed"),
            Rental("#RE-2026", "Noah Williams", "Suzuki Swift", "Jun 03 – Jun 05", 110, "Completed"),
            Rental("#RE-2025", "Isabella Moore", "Honda Civic", "Jun 01 – Jun 04", 210, "Completed"),
        ]

    def get_all(self, status: Optional[str] = None) -> list[Rental]:
        if status is None:
            return list(self._rentals)
        return [r for r in self._rentals if r.status == status]


# ======================================================================
# Layout helpers (Flet 0.80+ style: ft.Padding / ft.Border classes)
# ======================================================================
def pad_xy(horizontal: float = 0, vertical: float = 0) -> ft.Padding:
    return ft.Padding.symmetric(horizontal=horizontal, vertical=vertical)


def border_all(color: str = Theme.BORDER, width: float = 1) -> ft.Border:
    return ft.Border.all(width, color)


def border_bottom(color: str = Theme.BORDER) -> ft.Border:
    return ft.Border.only(bottom=ft.BorderSide(1, color))


def border_top_bottom(color: str = Theme.BORDER) -> ft.Border:
    return ft.Border.only(top=ft.BorderSide(1, color), bottom=ft.BorderSide(1, color))


# ======================================================================
# Small reusable widgets
# ======================================================================
class IconCircle(ft.Container):
    def __init__(self, icon):
        super().__init__(
            content=ft.Icon(icon, size=16, color=Theme.TEXT),
            width=32,
            height=32,
            border_radius=16,
            border=border_all(),
            bgcolor=Theme.CARD_BG,
            alignment=ft.Alignment(0, 0),
        )


class StatusPill(ft.Container):
    STYLES = {
        "Completed": ("#E3F3E3", "#2E7D32"),
        "Late return": ("#FCE4E0", "#D9534F"),
        "Cancelled": ("#ECECEC", "#666666"),
    }

    def __init__(self, status: str):
        bg, fg = self.STYLES.get(status, ("#ECECEC", "#666666"))
        super().__init__(
            content=ft.Text(status, size=10, color=fg, weight=ft.FontWeight.W_500),
            bgcolor=bg,
            padding=pad_xy(10, 3),
            border_radius=4,
        )


class FilterButton(ft.Container):
    def __init__(self, label: str, icon=ft.Icons.KEYBOARD_ARROW_DOWN):
        super().__init__(
            padding=pad_xy(12, 8),
            border=border_all(),
            border_radius=6,
            ink=True,
            content=ft.Row(
                controls=[
                    ft.Text(label, size=11, color=Theme.TEXT),
                    ft.Icon(icon, size=14, color=Theme.TEXT),
                ],
                spacing=4,
            ),
        )


class PageNumber(ft.Container):
    def __init__(self, label: str, active: bool = False):
        super().__init__(
            content=ft.Text(label, size=11, color=Theme.TEXT if active else Theme.MUTED),
            padding=pad_xy(8, 4),
            bgcolor=Theme.LIME if active else None,
            border_radius=4,
        )


class PrimaryButton(ft.Container):
    """Lime call-to-action button (built from a Container so it works on any Flet version)."""

    def __init__(self, label: str, icon=None, on_click: Optional[Callable] = None):
        row = []
        if icon is not None:
            row.append(ft.Icon(icon, size=14, color=Theme.TEXT))
        row.append(ft.Text(label, size=12, weight=ft.FontWeight.W_600, color=Theme.TEXT))
        super().__init__(
            content=ft.Row(controls=row, spacing=6, tight=True),
            bgcolor=Theme.LIME,
            padding=pad_xy(16, 10),
            border_radius=6,
            ink=True,
            on_click=on_click,
        )


# ======================================================================
# Sidebar
# ======================================================================
class SidebarItem(ft.Container):
    def __init__(self, icon, label: str, active: bool = False):
        super().__init__(
            content=ft.Row(
                controls=[
                    ft.Icon(icon, size=16, color=Theme.LIME if active else Theme.SIDEBAR_TEXT),
                    ft.Text(
                        label,
                        size=13,
                        color="white" if active else Theme.SIDEBAR_TEXT,
                        weight=ft.FontWeight.W_500 if active else ft.FontWeight.W_400,
                    ),
                ],
                spacing=12,
            ),
            padding=pad_xy(12, 10),
            bgcolor=Theme.SIDEBAR_ACTIVE if active else None,
            border_radius=8,
            ink=True,
        )


class SidebarPromo(ft.Container):
    def __init__(self):
        super().__init__(
            padding=14,
            border_radius=10,
            bgcolor=Theme.SIDEBAR_ACTIVE,
            content=ft.Column(
                controls=[
                    ft.Text("A little less admin.", size=12, weight=ft.FontWeight.BOLD, color="white"),
                    ft.Text("A lot more open road.", size=11, color=Theme.SIDEBAR_TEXT),
                    ft.Row(
                        controls=[
                            ft.Text("Explore your plan", size=11, color=Theme.LIME),
                            ft.Icon(ft.Icons.NORTH_EAST, size=12, color=Theme.LIME),
                        ],
                        spacing=4,
                    ),
                ],
                spacing=4,
            ),
        )


class SidebarProfile(ft.Row):
    def __init__(self, name: str, role: str):
        super().__init__(
            controls=[
                ft.Column(
                    controls=[
                        ft.Text(name, size=12, weight=ft.FontWeight.W_600, color="white"),
                        ft.Text(role, size=10, color=Theme.SIDEBAR_TEXT),
                    ],
                    spacing=0,
                    expand=True,
                ),
                ft.Icon(ft.Icons.NORTH_EAST, size=14, color=Theme.SIDEBAR_TEXT),
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        )


class Sidebar(ft.Container):
    NAV = [
        (ft.Icons.GRID_VIEW, "Overview"),
        (ft.Icons.CALENDAR_MONTH_OUTLINED, "Reservations"),
        (ft.Icons.DIRECTIONS_CAR_OUTLINED, "Fleet management"),
        (ft.Icons.CREDIT_CARD, "Transactions"),
        (ft.Icons.HISTORY, "Rental history"),
        (ft.Icons.PEOPLE_OUTLINE, "Team & access"),
        (ft.Icons.SETTINGS_OUTLINED, "Settings"),
    ]

    def __init__(self, active: str = "Rental history"):
        logo = ft.Column(
            controls=[
                ft.Row(
                    controls=[
                        ft.Text("drive", size=22, weight=ft.FontWeight.BOLD, color="white"),
                        ft.Text("ease", size=22, weight=ft.FontWeight.BOLD, color=Theme.LIME),
                    ],
                    spacing=6,
                ),
                ft.Text("CAR RENTAL MANAGER", size=9, color=Theme.SIDEBAR_TEXT),
            ],
            spacing=0,
        )

        super().__init__(
            width=240,
            bgcolor=Theme.SIDEBAR_BG,
            padding=20,
            content=ft.Column(
                controls=[
                    logo,
                    ft.Container(height=24),
                    ft.Text("WORKSPACE", size=10, color=Theme.SIDEBAR_TEXT, weight=ft.FontWeight.W_600),
                    *[SidebarItem(icon, label, label == active) for icon, label in Sidebar.NAV],
                    ft.Container(expand=True),
                    SidebarPromo(),
                    ft.Container(height=8),
                    SidebarProfile("Alex Morgan", "Workspace manager"),
                ],
                spacing=4,
            ),
        )


# ======================================================================
# Top bar + page header
# ======================================================================
class SearchBox(ft.Container):
    def __init__(self, placeholder: str, width: int = 260):
        super().__init__(
            width=width,
            height=34,
            border_radius=8,
            bgcolor=Theme.PAGE_BG,
            padding=pad_xy(12, 0),
            content=ft.Row(
                controls=[
                    ft.Icon(ft.Icons.SEARCH, size=14, color=Theme.MUTED),
                    ft.Text(placeholder, size=12, color=Theme.MUTED, expand=True),
                    ft.Text("⌘ K", size=10, color=Theme.MUTED),
                ],
                spacing=8,
            ),
        )


class TopBar(ft.Container):
    def __init__(self, section: str, page_name: str):
        breadcrumb = ft.Row(
            controls=[
                ft.Text(section, size=12, color=Theme.MUTED),
                ft.Text("/", size=12, color=Theme.MUTED),
                ft.Text(page_name, size=12, color=Theme.TEXT, weight=ft.FontWeight.W_500),
            ],
            spacing=10,
        )
        actions = ft.Row(
            controls=[
                SearchBox("Search anything..."),
                IconCircle(ft.Icons.HELP_OUTLINE),
                IconCircle(ft.Icons.NOTIFICATIONS_NONE),
                ft.Row(
                    controls=[
                        ft.Text("HQ", size=12, weight=ft.FontWeight.W_600, color=Theme.TEXT),
                        ft.Icon(ft.Icons.KEYBOARD_ARROW_DOWN, size=14, color=Theme.TEXT),
                    ],
                    spacing=2,
                ),
            ],
            spacing=14,
        )
        super().__init__(
            height=64,
            bgcolor=Theme.CARD_BG,
            border=border_bottom(),
            padding=pad_xy(32, 0),
            content=ft.Row(
                controls=[breadcrumb, actions],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
        )


class PageHeader(ft.Row):
    def __init__(self, title: str, subtitle: str, on_download: Optional[Callable] = None):
        super().__init__(
            controls=[
                ft.Column(
                    controls=[
                        ft.Text(title, size=26, weight=ft.FontWeight.BOLD, color=Theme.TEXT),
                        ft.Text(subtitle, size=12, color=Theme.MUTED),
                    ],
                    spacing=4,
                ),
                PrimaryButton("Download report", ft.Icons.DOWNLOAD, on_download),
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            vertical_alignment=ft.CrossAxisAlignment.START,
        )


# ======================================================================
# Stats
# ======================================================================
class StatCard(ft.Container):
    def __init__(self, label: str, value: str, caption: str):
        super().__init__(
            expand=True,
            bgcolor=Theme.CARD_BG,
            border=border_all(),
            border_radius=10,
            padding=18,
            content=ft.Column(
                controls=[
                    ft.Text(label, size=11, color=Theme.MUTED),
                    ft.Text(value, size=26, weight=ft.FontWeight.BOLD, color=Theme.TEXT),
                    ft.Text(caption, size=10, color=Theme.MUTED),
                ],
                spacing=4,
            ),
        )


class StatsRow(ft.Row):
    def __init__(self):
        super().__init__(
            controls=[
                StatCard("Completed rentals", "286", "This quarter"),
                StatCard("Rental revenue", "$62,480", "From completed rentals"),
                StatCard("Average duration", "4.2 days", "Per reservation"),
                StatCard("Repeat customers", "42%", "A reason to come back"),
            ],
            spacing=16,
        )


# ======================================================================
# Rental table
# ======================================================================
class TabBar(ft.Row):
    def __init__(self, tabs: list[str], on_change: Callable[[str], None]):
        super().__init__(spacing=28)
        self._tabs = tabs
        self._on_change = on_change
        self.active = tabs[0]
        self._render()

    def _render(self):
        self.controls = [self._build_tab(name) for name in self._tabs]

    def _build_tab(self, name: str) -> ft.Container:
        active = name == self.active
        return ft.Container(
            on_click=lambda e, n=name: self._select(n),
            content=ft.Column(
                controls=[
                    ft.Text(
                        name,
                        size=12,
                        color=Theme.TEXT if active else Theme.MUTED,
                        weight=ft.FontWeight.W_600 if active else ft.FontWeight.W_400,
                    ),
                    ft.Container(
                        height=2,
                        width=60,
                        bgcolor=Theme.GREEN_DARK if active else "transparent",
                    ),
                ],
                spacing=10,
            ),
        )

    def _select(self, name: str):
        self.active = name
        self._render()
        self._on_change(name)


class TableToolbar(ft.Row):
    def __init__(self):
        super().__init__(
            controls=[
                ft.Container(
                    expand=True,
                    height=38,
                    border=border_all(),
                    border_radius=6,
                    padding=pad_xy(12, 0),
                    content=ft.Row(
                        controls=[
                            ft.Icon(ft.Icons.SEARCH, size=14, color=Theme.MUTED),
                            ft.Text("Search by name, ID, or vehicle", size=11, color=Theme.MUTED),
                        ],
                        spacing=8,
                    ),
                ),
                FilterButton("Status"),
                FilterButton("Jun 01 – Jun 30"),
                FilterButton("Export", ft.Icons.DOWNLOAD),
            ],
            spacing=10,
        )


class TableLayout:
    """Shared column flex ratios so header and rows always line up."""

    COLUMNS = [
        ("RESERVATION", 12),
        ("CUSTOMER", 16),
        ("VEHICLE", 16),
        ("RENTAL PERIOD", 16),
        ("TOTAL", 10),
        ("STATUS", 12),
        ("", 4),
    ]


def table_padding() -> ft.Padding:
    return pad_xy(20, 14)


class TableHeader(ft.Container):
    def __init__(self):
        super().__init__(
            bgcolor=Theme.TABLE_HEAD_BG,
            padding=pad_xy(20, 10),
            border=border_top_bottom(),
            content=ft.Row(
                controls=[
                    ft.Text(label, size=10, color=Theme.MUTED, weight=ft.FontWeight.W_600, expand=flex)
                    for label, flex in TableLayout.COLUMNS
                ],
                spacing=0,
            ),
        )


class RentalRow(ft.Container):
    def __init__(self, rental: Rental):
        cells = [
            ft.Text(rental.reservation_id, size=11, color=Theme.GREEN_DARK, weight=ft.FontWeight.W_500),
            ft.Text(rental.customer, size=11, color=Theme.TEXT),
            ft.Text(rental.vehicle, size=11, color=Theme.TEXT),
            ft.Text(rental.period, size=11, color=Theme.TEXT),
            ft.Text(rental.total_label, size=11, color=Theme.TEXT, weight=ft.FontWeight.W_500),
            ft.Row(controls=[StatusPill(rental.status)]),
            ft.Icon(ft.Icons.MORE_HORIZ, size=16, color=Theme.MUTED),
        ]
        super().__init__(
            padding=table_padding(),
            border=border_bottom(),
            ink=True,
            content=ft.Row(
                controls=[
                    ft.Container(content=cell, expand=flex)
                    for cell, (_, flex) in zip(cells, TableLayout.COLUMNS)
                ],
                spacing=0,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
        )
        self.rental = rental


class TableFooter(ft.Container):
    def __init__(self):
        summary = ft.Text("", size=11, color=Theme.MUTED)
        super().__init__(
            padding=table_padding(),
            content=ft.Row(
                controls=[
                    summary,
                    ft.Row(
                        controls=[
                            ft.Text("‹ Previous", size=11, color=Theme.MUTED),
                            PageNumber("1", active=True),
                            PageNumber("2"),
                            PageNumber("3"),
                            ft.Text("…", size=11, color=Theme.MUTED),
                            ft.Text("Next ›", size=11, color=Theme.TEXT),
                        ],
                        spacing=8,
                    ),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            ),
        )
        self.summary = summary

    def set_summary(self, shown: int, total: int):
        self.summary.value = f"Showing 1-{shown} of {total} results"


class RentalTable(ft.Container):
    TABS = {
        "All rentals": None,
        "Completed": "Completed",
        "Late returns": "Late return",
        "Cancelled": "Cancelled",
    }
    TOTAL_ALL = 128  # total records in the backend (for the footer text)

    def __init__(self, repository: RentalRepository):
        tab_bar = TabBar(list(RentalTable.TABS), lambda name: self._on_tab_change(name))
        rows = ft.Column(spacing=0)
        footer = TableFooter()

        super().__init__(
            bgcolor=Theme.CARD_BG,
            border=border_all(),
            border_radius=10,
            content=ft.Column(
                controls=[
                    ft.Container(
                        padding=ft.Padding.only(left=20, right=20, top=16),
                        content=tab_bar,
                    ),
                    ft.Divider(height=1, color=Theme.BORDER),
                    ft.Container(padding=pad_xy(20, 14), content=TableToolbar()),
                    TableHeader(),
                    rows,
                    footer,
                ],
                spacing=0,
            ),
        )
        self.repository = repository
        self.tab_bar = tab_bar
        self.rows = rows
        self.footer = footer
        self._load_rows()

    def _load_rows(self):
        status = RentalTable.TABS[self.tab_bar.active]
        data = self.repository.get_all(status)
        self.rows.controls = [RentalRow(r) for r in data]
        total = RentalTable.TOTAL_ALL if status is None else len(data)
        self.footer.set_summary(len(data), total)

    def _on_tab_change(self, _name: str):
        self._load_rows()
        self.update()


# ======================================================================
# Page + App
# ======================================================================
class RentalHistoryPage(ft.Container):
    def __init__(self, repository: RentalRepository):
        super().__init__(
            expand=True,
            content=ft.Column(
                controls=[
                    TopBar("Operations", "Rental history"),
                    ft.Container(
                        expand=True,
                        padding=pad_xy(32, 28),
                        content=ft.Column(
                            controls=[
                                PageHeader(
                                    "Rental history",
                                    "A complete record of every journey with Drive Ease.",
                                ),
                                ft.Container(height=8),
                                StatsRow(),
                                ft.Container(height=8),
                                RentalTable(repository),
                            ],
                            spacing=16,
                            scroll=ft.ScrollMode.AUTO,
                        ),
                    ),
                ],
                spacing=0,
            ),
        )


class DriveEaseApp:
    def __init__(self):
        self.repository = RentalRepository()

    def configure(self, page: ft.Page):
        page.title = "Drive Ease"
        page.padding = 0
        page.spacing = 0
        page.bgcolor = Theme.PAGE_BG
        page.window.width = 1440
        page.window.height = 900

    def build(self, page: ft.Page):
        self.configure(page)
        page.add(
            ft.Row(
                controls=[Sidebar(active="Rental history"), RentalHistoryPage(self.repository)],
                expand=True,
                spacing=0,
            )
        )


if __name__ == "__main__":
    ft.run(DriveEaseApp().build)

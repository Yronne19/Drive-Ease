import flet as ft

from driveease.core.theme import Theme
from driveease.ui.components.status_badge import StatusBadge
from driveease.ui.dialogs.dialog import Dialog


class CompareDialog(Dialog):
    LABEL_W = 130
    COL_W = 190

    def __init__(self, page, cars, status_of):
        super().__init__(page)
        self.cars = cars
        self.status_of = status_of
        self.width = self.LABEL_W + self.COL_W * len(cars) + 20

    def title(self):
        return "Compare vehicles"

    def _cell(self, content, width, bg=None):
        if isinstance(content, str):
            content = Theme.text(content, 13, weight=ft.FontWeight.NORMAL)
        return ft.Container(content=content, width=width, padding=Theme.pad(10, 10), bgcolor=bg)

    def _best_text(self, text, is_best):
        return Theme.text(text + ("  ✓ best" if is_best else ""), 13,
                          Theme.PRIMARY if is_best else Theme.TEXT,
                          ft.FontWeight.BOLD if is_best else ft.FontWeight.NORMAL)

    def body(self):
        cars = self.cars

        # Only mark a "best" value when the cars actually differ
        def best(values, pick):
            return pick(values) if len(set(values)) > 1 else None

        cheapest = best([c.price for c in cars], min)
        top_rating = best([c.rating for c in cars], max)
        most_seats = best([c.seats for c in cars], max)

        rows = [
            ("", [Theme.text(c.name, 14) for c in cars]),
            ("Status", [StatusBadge(self.status_of(c)).build() for c in cars]),
            ("Price / day", [self._best_text(c.price_text, c.price == cheapest) for c in cars]),
            ("Rating", [self._best_text(f"{c.rating:.1f}", c.rating == top_rating) for c in cars]),
            ("Seats", [self._best_text(str(c.seats), c.seats == most_seats) for c in cars]),
            ("Category", [c.category for c in cars]),
            ("Transmission", [c.transmission for c in cars]),
            ("Fuel", [c.fuel for c in cars]),
            ("Year", [str(c.year) for c in cars]),
            ("Features", [ft.Text(", ".join(c.features), size=12, color=Theme.TEXT) for c in cars]),
        ]
        table = []
        for i, (label, cells) in enumerate(rows):
            bg = Theme.BG if i % 2 else None
            table.append(ft.Row(
                [self._cell(Theme.muted(label), self.LABEL_W, bg)]
                + [self._cell(cell, self.COL_W, bg) for cell in cells],
                spacing=0, vertical_alignment=ft.CrossAxisAlignment.START))
        return ft.Column(table, spacing=0, scroll=ft.ScrollMode.AUTO, height=460)

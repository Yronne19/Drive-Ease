import flet as ft

from driveease.core.compat import Icons
from driveease.core.constants import AVAILABLE
from driveease.core.theme import Theme
from driveease.services.car_repository import CarRepository
from driveease.ui.component import Component
from driveease.ui.components.category_tag import CategoryTag
from driveease.ui.components.primary_button import PrimaryButton
from driveease.ui.components.status_badge import StatusBadge


class CarCard(Component):
    HEIGHT = 450

    def __init__(self, car, status, is_favorite, in_compare,
                 on_open, on_favorite, on_compare):
        self.car = car
        self.status = status
        self.is_favorite = is_favorite
        self.in_compare = in_compare
        self.on_open = on_open            # callback(car)
        self.on_favorite = on_favorite    # callback(car)
        self.on_compare = on_compare      # callback(car)

    def _top_row(self):
        heart = ft.IconButton(
            icon=Icons.FAVORITE if self.is_favorite else Icons.FAVORITE_BORDER,
            icon_color=Theme.HEART if self.is_favorite else Theme.MUTED,
            icon_size=22,
            tooltip="Remove from favorites" if self.is_favorite else "Add to favorites",
            on_click=lambda e: self.on_favorite(self.car),
        )
        return ft.Row(
            [ft.Row([CategoryTag(self.car.category).build(),
                     StatusBadge(self.status).build()], spacing=6, tight=True),
             heart],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        )

    def _image(self):
        content = (ft.Image(src=self.car.image_urls[0]) if self.car.image_urls
                   else ft.Icon(CarRepository.icon_for(self.car.category),
                                color=Theme.PRIMARY, size=72))
        return ft.Container(
            content=content, bgcolor=Theme.MINT, border_radius=14, height=130,
            alignment=Theme.CENTER, ink=True, tooltip="View details",
            on_click=lambda e: self.on_open(self.car),
        )

    def _title(self):
        popular = ([ft.Icon(Icons.LOCAL_FIRE_DEPARTMENT, color=Theme.HEART,
                            size=16, tooltip="Popular")]
                   if self.car.popular else [])
        return ft.Row([
            Theme.text(self.car.name, 16, expand=True, max_lines=1,
                       overflow=ft.TextOverflow.ELLIPSIS),
            ft.Row(popular + [ft.Icon(Icons.STAR, color=Theme.STAR, size=16),
                              ft.Text(f"{self.car.rating:.1f}", size=13, color=Theme.TEXT)],
                   spacing=3, tight=True),
        ])

    def _compare_box(self):
        return ft.Checkbox(
            label="Compare", value=self.in_compare, active_color=Theme.PRIMARY,
            on_change=lambda e: self.on_compare(self.car),
        )

    def _price_row(self):
        available = self.status == AVAILABLE
        button = PrimaryButton("View & book" if available else "View details",
                               on_click=lambda e: self.on_open(self.car))
        return ft.Row(
            [ft.Column([Theme.text(self.car.price_text, 22, weight=ft.FontWeight.BOLD),
                        Theme.muted("/ day", 12)], spacing=0),
             button.build()],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )

    def build(self):
        return ft.Container(
            col={"xs": 12, "md": 6, "lg": 4, "xxl": 3},
            height=self.HEIGHT,
            bgcolor=Theme.SURFACE,
            border_radius=18,
            border=Theme.outline(Theme.PRIMARY, 2) if self.in_compare else Theme.outline(),
            padding=20,
            content=ft.Column(
                [self._top_row(), self._image(), self._title(),
                 Theme.muted(f"{self.car.year} · {self.car.specs}", 12),
                 self._compare_box(), ft.Container(expand=True), self._price_row()],
                spacing=10,
            ),
        )

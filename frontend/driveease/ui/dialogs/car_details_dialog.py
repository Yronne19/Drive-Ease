import flet as ft

from driveease.core.compat import Icons
from driveease.core.constants import AVAILABLE
from driveease.core.formatting import fmt_money
from driveease.core.theme import Theme
from driveease.services.car_repository import CarRepository
from driveease.ui.components.category_tag import CategoryTag
from driveease.ui.components.outline_button import OutlineButton
from driveease.ui.components.primary_button import PrimaryButton
from driveease.ui.components.status_badge import StatusBadge
from driveease.ui.dialogs.dialog import Dialog


class CarDetailsDialog(Dialog):
    width = 820

    def __init__(self, page, car, status, period, reviews, prices, on_book):
        super().__init__(page)
        self.car = car
        self.status = status
        self.period = period
        self.reviews = reviews
        self.prices = prices
        self.on_book = on_book            # callback(car, dialog)
        self.photo_index = 0
        self.main_photo = ft.Container(height=220, border_radius=14, bgcolor=Theme.MINT,
                                       alignment=Theme.CENTER)
        self.thumbs = ft.Row(spacing=8)

    def title(self):
        return self.car.name

    # --- gallery ---
    def _photos(self):
        """(label, image url or None, icon). Uses real photos if the car has any."""
        if self.car.image_urls:
            return [(f"Photo {i + 1}", url, None) for i, url in enumerate(self.car.image_urls)]
        icon = CarRepository.icon_for(self.car.category)
        return [("Front", None, icon), ("Side", None, Icons.DIRECTIONS_CAR),
                ("Interior", None, Icons.EVENT_SEAT), ("Trunk", None, Icons.LUGGAGE)]

    def _photo_content(self, photo, size):
        label, url, icon = photo
        if url:
            return ft.Image(src=url)
        return ft.Column([ft.Icon(icon, color=Theme.PRIMARY, size=size), Theme.muted(label, 12)],
                         horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                         alignment=ft.MainAxisAlignment.CENTER, spacing=4)

    def _show_photo(self, index, update=True):
        photos = self._photos()
        self.photo_index = index
        self.main_photo.content = self._photo_content(photos[index], 96)
        self.thumbs.controls = [
            ft.Container(
                width=76, height=56, border_radius=10, bgcolor=Theme.MINT,
                alignment=Theme.CENTER,
                border=Theme.outline(Theme.PRIMARY if i == index else Theme.BORDER, 2),
                ink=True, on_click=lambda e, i=i: self._show_photo(i),
                content=ft.Icon(p[2] or Icons.IMAGE, color=Theme.PRIMARY, size=24),
                tooltip=p[0],
            )
            for i, p in enumerate(photos)
        ]
        if update:
            self.page.update()

    # --- sections ---
    def _specs(self):
        c = self.car
        rows = [("Brand", c.brand), ("Model", c.model), ("Year", str(c.year)),
                ("Category", c.category), ("Transmission", c.transmission),
                ("Fuel type", c.fuel), ("Seats", str(c.seats)),
                ("Rental price", f"{c.price_text} / day")]
        return ft.Column(
            [ft.Row([StatusBadge(self.status).build(),
                     ft.Row([ft.Icon(Icons.STAR, color=Theme.STAR, size=18),
                             Theme.text(f"{c.rating:.1f}", 14)], spacing=3, tight=True)],
                    spacing=10)]
            + [ft.Row([ft.Container(content=Theme.muted(k), width=110), Theme.text(v, 13)])
               for k, v in rows]
            + [Theme.muted("Features"),
               ft.Row([CategoryTag(f).build() for f in c.features],
                      wrap=True, spacing=6, run_spacing=6)],
            spacing=8,
        )

    def _price_breakdown(self):
        if not self.period.is_set:
            body = [Theme.muted("Pick pickup and return dates to see the total price.")]
        else:
            lines, total = self.prices.breakdown(self.car, self.period.days)
            body = [ft.Row([Theme.muted(label), Theme.text(fmt_money(amount), 13)],
                           alignment=ft.MainAxisAlignment.SPACE_BETWEEN)
                    for label, amount in lines]
            body += [ft.Divider(height=1, color=Theme.BORDER),
                     ft.Row([Theme.text("Total", 15),
                             Theme.text(fmt_money(total), 17, Theme.PRIMARY, ft.FontWeight.BOLD)],
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN)]
        return Theme.card(
            ft.Column([Theme.text("Price breakdown", 15), Theme.muted(self.period.label, 12)] + body,
                      spacing=8),
            padding=16)

    def _reviews(self):
        items = []
        for r in self.reviews:
            items.append(ft.Column([
                ft.Row([Theme.text(r.author, 13),
                        ft.Row([ft.Icon(Icons.STAR,
                                        color=Theme.STAR if i < r.stars else Theme.BORDER, size=14)
                                for i in range(5)], spacing=0, tight=True)],
                       alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                Theme.muted(r.comment, 12),
            ], spacing=2))
        return Theme.card(ft.Column([Theme.text("Customer reviews", 15)] + items, spacing=10),
                          padding=16)

    def body(self):
        self._show_photo(0, update=False)
        gallery = ft.Column([self.main_photo, self.thumbs], spacing=10)
        return ft.Column([
            ft.ResponsiveRow([
                ft.Container(content=gallery, col={"xs": 12, "md": 6}),
                ft.Container(content=self._specs(), col={"xs": 12, "md": 6}),
            ], spacing=20),
            ft.ResponsiveRow([
                ft.Container(content=self._price_breakdown(), col={"xs": 12, "md": 6}),
                ft.Container(content=self._reviews(), col={"xs": 12, "md": 6}),
            ], spacing=20),
        ], spacing=18, scroll=ft.ScrollMode.AUTO, height=540)

    def actions(self):
        if self.status != AVAILABLE:
            hint, can_book = f"{self.car.name} is {self.status.lower()} for these dates.", False
        elif not self.period.is_set:
            hint, can_book = "Select pickup and return dates to book.", False
        else:
            hint, can_book = "", True
        book = PrimaryButton("Book now", icon=Icons.CHECK, disabled=not can_book,
                             on_click=lambda e: self.on_book(self.car, self))
        return [Theme.muted(hint, 12),
                OutlineButton("Close", on_click=lambda e: self.close()).build(),
                book.build()]

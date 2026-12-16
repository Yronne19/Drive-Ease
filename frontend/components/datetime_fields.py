"""Themed date and time fields for reservation forms.

DateField opens a custom calendar dialog styled with the app palette.
TimeField is a dropdown of half-hour slots, so the user never types a time.
"""

from __future__ import annotations

import calendar
import datetime
from typing import Any, Callable

import flet as ft

from utils.notify import close_dialog


DATE_FORMATS = ("%b %d, %Y", "%Y-%m-%d", "%B %d, %Y", "%m/%d/%Y", "%Y/%m/%d")
TIME_FORMATS = ("%I:%M %p", "%I:%M:%S %p", "%H:%M", "%H:%M:%S", "%I %p", "%I:%M%p")


def _colors(source: Any) -> dict[str, str]:
    """Return a colour dict from a Palette or a console colour dict."""
    if isinstance(source, dict):
        return {
            "card": source.get("card") or source.get("card_bg") or "#FFFFFF",
            "soft": source.get("soft") or "#EAF4EF",
            "border": source.get("border") or "#DDE6E0",
            "text": source.get("text") or "#17352D",
            "muted": source.get("muted") or "#718078",
            "primary": source.get("primary") or "#176B52",
            "on_primary": source.get("on_primary")
            or ("#FFFFFF" if source.get("primary") == "#176B52" else "#17352D"),
            "accent": source.get("accent") or "#C8F34A",
            "on_accent": source.get("on_accent") or "#17352D",
        }
    return {
        "card": source.card_bg,
        "soft": source.soft,
        "border": source.border,
        "text": source.text,
        "muted": source.muted,
        "primary": source.primary,
        "on_primary": source.on_primary,
        "accent": source.accent,
        "on_accent": source.on_accent,
    }


def parse_date(value: Any) -> datetime.date | None:
    if isinstance(value, datetime.datetime):
        return value.date()
    if isinstance(value, datetime.date):
        return value
    text = str(value or "").strip()
    if not text:
        return None
    for fmt in DATE_FORMATS:
        try:
            return datetime.datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    try:
        return datetime.date.fromisoformat(text[:10])
    except ValueError:
        return None


def normalize_time(value: Any) -> str:
    text = str(value or "").strip()
    if not text:
        return ""
    for fmt in TIME_FORMATS:
        try:
            return datetime.datetime.strptime(text, fmt).strftime("%I:%M %p")
        except ValueError:
            continue
    return text


def time_slots() -> list[str]:
    slots: list[str] = []
    for hour in range(24):
        for minute in (0, 30):
            slots.append(datetime.time(hour, minute).strftime("%I:%M %p"))
    return slots


class DateField(ft.TextField):
    """Read-only date input that opens a custom calendar dialog on click."""

    def __init__(
        self,
        palette: Any,
        label: str,
        value: Any = "",
        on_change: Callable[[], None] | None = None,
        date_format: str = "%b %d, %Y",
        min_date: datetime.date | None = None,
        max_date: datetime.date | None = None,
        plain: bool = False,
        **kwargs: Any,
    ) -> None:
        colors = _colors(palette)
        self._colors_map = colors
        self._date_format = date_format
        self._min_date = min_date
        self._max_date = max_date
        self._on_change_cb = on_change
        parsed = parse_date(value)
        display = parsed.strftime(date_format) if parsed else ""
        if plain:
            style: dict[str, Any] = {
                "label": label,
                "value": display,
                "read_only": True,
                "prefix_icon": ft.Icons.CALENDAR_MONTH_OUTLINED,
                "height": 52,
                "text_size": 12,
                "content_padding": ft.Padding.symmetric(horizontal=12, vertical=10),
                "label_style": ft.TextStyle(size=10, color=colors["muted"]),
                "text_style": ft.TextStyle(size=12, color=colors["text"]),
                "border": ft.InputBorder.NONE,
                "border_radius": 8,
                "filled": True,
                "fill_color": colors["soft"],
            }
        else:
            style = {
                "label": label,
                "value": display,
                "read_only": True,
                "prefix_icon": ft.Icons.CALENDAR_MONTH_OUTLINED,
                "border": {
                    ft.ControlState.DEFAULT: ft.OutlineInputBorder(
                        border_radius=12,
                        side=ft.BorderSide(color=colors["border"]),
                    ),
                    ft.ControlState.FOCUSED: ft.OutlineInputBorder(
                        border_radius=12,
                        side=ft.BorderSide(color=colors["primary"]),
                    ),
                },
                "bgcolor": colors["card"],
                "color": colors["text"],
                "label_style": ft.TextStyle(color=colors["muted"], size=13),
                "text_style": ft.TextStyle(color=colors["text"], size=14),
            }
        style.update(kwargs)
        style["on_click"] = self._open
        super().__init__(**style)

    def _open(self, event: ft.ControlEvent) -> None:
        page = getattr(event, "page", None) or self.page
        if page is None:
            return
        current = parse_date(self.value)
        _open_calendar_dialog(
            page,
            self._colors_map,
            current=current,
            min_date=self._min_date,
            max_date=self._max_date,
            on_pick=self._set_date,
        )

    def _set_date(self, picked: datetime.date) -> None:
        self.value = picked.strftime(self._date_format)
        if self._on_change_cb is not None:
            self._on_change_cb()


class TimeField(ft.Dropdown):
    """Time input with half-hour choices and no free typing."""

    def __init__(
        self,
        palette: Any,
        label: str,
        value: Any = "",
        on_change: Callable[[], None] | None = None,
        plain: bool = False,
        **kwargs: Any,
    ) -> None:
        colors = _colors(palette)
        self._on_change_cb = on_change
        slots = time_slots()
        normalized = normalize_time(value)
        labels = list(slots)
        if normalized and normalized not in labels:
            labels.insert(0, normalized)
        base: dict[str, Any] = {
            "label": label,
            "value": normalized or None,
            "options": [ft.dropdown.Option(item, item) for item in labels],
            "leading_icon": ft.Icons.ACCESS_TIME,
            "menu_height": 280,
            "expand": "width" not in kwargs,
            "on_select": self._handle_select,
        }
        if plain:
            base.update({
                "height": 52,
                "text_size": 12,
                "content_padding": ft.Padding.symmetric(horizontal=12, vertical=10),
                "label_style": ft.TextStyle(size=10, color=colors["muted"]),
                "text_style": ft.TextStyle(size=12, color=colors["text"]),
                "border": ft.InputBorder.NONE,
                "border_radius": 8,
                "filled": True,
                "fill_color": colors["soft"],
            })
        else:
            base.update({
                "border": {
                    ft.ControlState.DEFAULT: ft.OutlineInputBorder(
                        border_radius=12,
                        side=ft.BorderSide(color=colors["border"]),
                    ),
                    ft.ControlState.FOCUSED: ft.OutlineInputBorder(
                        border_radius=12,
                        side=ft.BorderSide(color=colors["primary"]),
                    ),
                },
                "bgcolor": colors["card"],
                "color": colors["text"],
                "label_style": ft.TextStyle(color=colors["muted"], size=13),
                "text_style": ft.TextStyle(color=colors["text"], size=14),
            })
        base.update(kwargs)
        super().__init__(**base)

    def _handle_select(self, event: ft.ControlEvent | None = None) -> None:
        picked = getattr(event, "data", None)
        if isinstance(picked, str) and picked:
            self.value = picked
        if self._on_change_cb is not None:
            self._on_change_cb()


def _open_calendar_dialog(
    page: ft.Page,
    colors: dict[str, str],
    current: datetime.date | None,
    min_date: datetime.date | None,
    max_date: datetime.date | None,
    on_pick: Callable[[datetime.date], None],
) -> None:
    today = datetime.date.today()
    anchor = current or min_date or today
    state = {"year": anchor.year, "month": anchor.month}

    calendar_col = ft.Column(spacing=6, tight=True)
    month_title = ft.Text("", size=13, weight=ft.FontWeight.BOLD, color=colors["text"])

    def choose(picked: datetime.date) -> None:
        close_dialog(page)
        page.update()
        on_pick(picked)

    def allowed(day: datetime.date) -> bool:
        if min_date is not None and day < min_date:
            return False
        if max_date is not None and day > max_date:
            return False
        return True

    def shift_month(delta: int) -> None:
        month = state["month"] + delta
        year = state["year"]
        if month < 1:
            month = 12
            year -= 1
        elif month > 12:
            month = 1
            year += 1
        state["year"], state["month"] = year, month
        render()

    def render() -> None:
        year, month = state["year"], state["month"]
        first = datetime.date(year, month, 1)
        month_title.value = first.strftime("%B %Y")
        offset = (first.weekday() + 1) % 7  # Sunday is the first column.
        total = calendar.monthrange(year, month)[1]
        cells: list[int | None] = [None] * offset + list(range(1, total + 1))
        while len(cells) % 7:
            cells.append(None)

        rows: list[ft.Control] = []
        for start in range(0, len(cells), 7):
            row_controls: list[ft.Control] = []
            for day_number in cells[start:start + 7]:
                if day_number is None:
                    row_controls.append(ft.Container(width=36, height=34))
                    continue
                day = datetime.date(year, month, day_number)
                disabled = not allowed(day)
                selected = current == day
                is_today = today == day
                if selected:
                    text_color = colors["on_primary"]
                    weight = ft.FontWeight.BOLD
                elif disabled:
                    text_color = colors["border"]
                    weight = ft.FontWeight.NORMAL
                elif is_today:
                    text_color = colors["primary"]
                    weight = ft.FontWeight.BOLD
                else:
                    text_color = colors["text"]
                    weight = ft.FontWeight.NORMAL
                row_controls.append(
                    ft.Container(
                        width=36,
                        height=34,
                        border_radius=9,
                        alignment=ft.Alignment(0, 0),
                        bgcolor=colors["primary"] if selected else None,
                        border=ft.Border.all(1, colors["primary"])
                        if is_today and not selected
                        else None,
                        on_click=None if disabled
                        else (lambda _e, picked=day: choose(picked)),
                        content=ft.Text(
                            str(day_number),
                            size=11.5,
                            weight=weight,
                            color=text_color,
                        ),
                    )
                )
            rows.append(ft.Row(spacing=4, controls=row_controls))
        calendar_col.controls = rows
        page.update()

    header = ft.Row(
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
        controls=[
            ft.IconButton(
                icon=ft.Icons.CHEVRON_LEFT,
                icon_size=18,
                icon_color=colors["muted"],
                tooltip="Previous month",
                on_click=lambda _e: shift_month(-1),
            ),
            month_title,
            ft.IconButton(
                icon=ft.Icons.CHEVRON_RIGHT,
                icon_size=18,
                icon_color=colors["muted"],
                tooltip="Next month",
                on_click=lambda _e: shift_month(1),
            ),
        ],
    )
    weekdays = ft.Row(
        spacing=4,
        controls=[
            ft.Container(
                width=36,
                height=22,
                alignment=ft.Alignment(0, 0),
                content=ft.Text(
                    name, size=9.5, weight=ft.FontWeight.W_600, color=colors["muted"]
                ),
            )
            for name in ("Su", "Mo", "Tu", "We", "Th", "Fr", "Sa")
        ],
    )
    width = max(230, min(316, int(page.width or 360) - 140))
    dialog = ft.AlertDialog(
        modal=True,
        scrollable=True,
        bgcolor=colors["card"],
        title=ft.Row(
            spacing=8,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Icon(ft.Icons.CALENDAR_MONTH_OUTLINED, size=18, color=colors["primary"]),
                ft.Text("Select date", size=14, weight=ft.FontWeight.BOLD, color=colors["text"]),
            ],
        ),
        content=ft.Container(
            width=width,
            padding=ft.Padding.symmetric(vertical=4),
            content=ft.Column(
                spacing=8,
                tight=True,
                controls=[header, weekdays, calendar_col],
            ),
        ),
        actions=[
            ft.TextButton(
                "Today",
                on_click=lambda _e: choose(today) if allowed(today) else None,
                style=ft.ButtonStyle(color=colors["primary"]),
            ),
            ft.TextButton(
                "Cancel",
                on_click=lambda _e: close_dialog(page),
                style=ft.ButtonStyle(color=colors["muted"]),
            ),
        ],
    )
    page.show_dialog(dialog)
    render()

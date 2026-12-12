"""Settings screen shared by the customer, staff and admin workspaces.

The panel uses the helpers of its host (``c``, ``compact``, ``_surface`` …), so
the same layout appears in every workspace.
"""

from __future__ import annotations

from typing import Any, Callable

import flet as ft

from services.api_client import ApiError
from utils.models import LOCATIONS


class SettingsPanel:
    """Five-tab settings screen that reads and saves the signed-in account."""

    SETTINGS_TABS = (
        ("profile", "My profile"),
        ("workspace", "Workspace"),
        ("notifications", "Notifications"),
        ("security", "Security"),
        ("billing", "Billing & plan"),
    )

    def _init_settings(self) -> None:
        self.settings_tab = "profile"
        self.settings_values: dict[str, str] | None = None
        self.profile_fields: dict[str, ft.TextField] = {}
        self.notification_prefs = {
            "Reservation updates": True,
            "Payment alerts": True,
            "Daily activity digest": False,
            "Product news": False,
        }
        self.home_branch = LOCATIONS[0]

    # ---------- shared pieces ----------

    @staticmethod
    def _money(value: Any) -> str:
        try:
            return f"${float(value):,.2f}"
        except (TypeError, ValueError):
            return "$0.00"

    def _settings_surface(self, content: ft.Control, padding: int = 16) -> ft.Container:
        return ft.Container(
            padding=padding,
            bgcolor=self.c["card"],
            border=ft.Border.all(1, self.c["border"]),
            border_radius=10,
            content=content,
        )

    def _columns(
        self,
        left: ft.Control,
        right: ft.Control,
        left_flex: int = 7,
        right_flex: int = 5,
    ) -> ft.Control:
        """Two side-by-side cards that stack on a narrow window."""
        if self.compact:
            return ft.Column(spacing=12, controls=[left, right])
        return ft.Row(
            spacing=12,
            vertical_alignment=ft.CrossAxisAlignment.START,
            controls=[
                ft.Container(expand=left_flex, content=left),
                ft.Container(expand=right_flex, content=right),
            ],
        )

    def _card_title(self, title: str, action: ft.Control | None = None, subtitle: str = "") -> ft.Row:
        c = self.c
        controls: list[ft.Control] = [
            ft.Column(
                spacing=2,
                expand=True,
                controls=[
                    ft.Text(title, size=13, weight=ft.FontWeight.BOLD, color=c["text"]),
                    *([ft.Text(subtitle, size=9, color=c["muted"])] if subtitle else []),
                ],
            )
        ]
        if action is not None:
            controls.append(action)
        return ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=controls,
        )

    def _tabs(
        self,
        options: tuple[tuple[str, str], ...],
        selected: str,
        on_select: Callable[[str], None],
    ) -> ft.Container:
        c = self.c
        items = []
        for key, label in options:
            active = key == selected
            items.append(ft.Container(
                padding=ft.Padding.only(top=4, bottom=6),
                border=ft.Border.only(bottom=ft.BorderSide(2, c["primary"] if active else ft.Colors.TRANSPARENT)),
                on_click=lambda _e, item=key: on_select(item),
                content=ft.Text(
                    label,
                    size=10,
                    weight=ft.FontWeight.W_600 if active else ft.FontWeight.NORMAL,
                    color=c["text"] if active else c["muted"],
                ),
            ))
        return ft.Container(
            border=ft.Border.only(bottom=ft.BorderSide(1, c["border"])),
            content=ft.Row(spacing=20, controls=items),
        )

    def _field(self, label: str, value: str, read_only: bool = False, **kwargs) -> ft.TextField:
        c = self.c
        return ft.TextField(
            label=label,
            value=value,
            read_only=read_only,
            height=52,
            text_size=12,
            content_padding=ft.Padding.symmetric(horizontal=12, vertical=10),
            label_style=ft.TextStyle(size=10, color=c["muted"]),
            text_style=ft.TextStyle(size=12, color=c["text"]),
            border=ft.InputBorder.NONE,
            border_radius=8,
            filled=True,
            fill_color=c["soft"],
            **kwargs,
        )

    # ---------- redraw hooks ----------

    def _show_settings_screen(self, controls: list[ft.Control]) -> None:
        content = self._screen("Settings", controls)
        mount = getattr(self, "_mount", None)
        if mount is not None:
            mount(content)
            return
        self._mount_content(content)
        if getattr(self, "page", None) is not None:
            self.page.update()

    def _redraw_settings(self) -> None:
        refresh = getattr(self, "refresh", None)
        if refresh is not None:
            refresh()
        else:
            self.settings()

    def _end_session(self) -> None:
        logout = getattr(self, "_logout", None)
        if logout is not None:
            logout()
            return
        if getattr(self, "on_logout", None) is not None:
            self.on_logout()
        else:
            self.api.logout()

    def _settings_role_label(self) -> str:
        role = str(self.current_user.get("role", "")).strip()
        return {
            "admin": "Administrator",
            "staff": "Operations staff",
        }.get(role, "Customer")

    # ---------- settings screen ----------

    def _settings_field(self, key: str, label: str, value: str, read_only: bool = False) -> ft.TextField:
        field = self._field(label, value, read_only=read_only)
        self.profile_fields[key] = field
        return field

    def _read_profile_fields(self) -> dict[str, str]:
        return {
            key: (field.value or "").strip()
            for key, field in self.profile_fields.items()
        }

    def _settings_tab_click(self, key: str) -> None:
        if self.profile_fields:
            self.settings_values = self._read_profile_fields()
        self.settings_tab = key
        self._redraw_settings()

    def _settings_header(self) -> ft.Row:
        c = self.c
        return ft.Row(
            spacing=12,
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Column(spacing=3, expand=True, controls=[
                    ft.Text("Settings", size=24, weight=ft.FontWeight.BOLD, color=c["text"]),
                    ft.Text("Make DriveEase work the way you do.", size=10, color=c["muted"]),
                ]),
                ft.FilledButton(
                    "Save changes",
                    on_click=self._save_settings,
                    height=33,
                    style=ft.ButtonStyle(
                        bgcolor=c["accent"],
                        color=c["on_accent"],
                        shape=ft.RoundedRectangleBorder(radius=7),
                        padding=ft.Padding.symmetric(horizontal=14),
                    ),
                ),
            ],
        )

    def settings(self, _event: ft.ControlEvent | None = None) -> None:
        user = self.current_user
        values = self.settings_values or {
            "first": (user.get("full_name", "").split(" ") or [""])[0],
            "last": " ".join(user.get("full_name", "").split(" ")[1:]),
            "email": user.get("email", ""),
            "phone": user.get("phone") or "",
        }
        self.profile_fields = {}
        role = self._settings_role_label()

        first_last = ft.ResponsiveRow(spacing=12, controls=[
            ft.Container(col={"xs": 12, "sm": 6}, content=self._settings_field("first", "First name", values["first"])),
            ft.Container(col={"xs": 12, "sm": 6}, content=self._settings_field("last", "Last name", values["last"])),
        ])
        contact = ft.ResponsiveRow(spacing=12, controls=[
            ft.Container(col={"xs": 12, "sm": 6}, content=self._settings_field("email", "Email address", values["email"])),
            ft.Container(col={"xs": 12, "sm": 6}, content=self._settings_field("phone", "Phone number", values["phone"])),
        ])
        role_branch = ft.ResponsiveRow(spacing=12, controls=[
            ft.Container(col={"xs": 12, "sm": 6}, content=self._field("Role", role, read_only=True)),
            ft.Container(col={"xs": 12, "sm": 6}, content=ft.Dropdown(
                label="Home branch",
                value=self.home_branch,
                options=[ft.dropdown.Option(item) for item in LOCATIONS],
                text_size=12,
                height=52,
                border=ft.InputBorder.NONE,
                border_radius=8,
                filled=True,
                fill_color=self.c["soft"],
                on_select=lambda e: setattr(self, "home_branch", e.data or LOCATIONS[0]),
            )),
        ])

        personal = self._settings_surface(ft.Column(spacing=12, controls=[
            self._card_title("Personal information", subtitle="Your details are visible to your team."),
            first_last,
            contact,
            role_branch,
        ]))

        security = self._settings_surface(ft.Column(spacing=12, controls=[
            self._card_title("Security", subtitle="Keep your workspace protected."),
            ft.Column(spacing=3, controls=[
                ft.Text("Password", size=10, weight=ft.FontWeight.W_600, color=self.c["text"]),
                ft.Text("Managed by the account service.", size=9, color=self.c["muted"]),
            ]),
            ft.OutlinedButton(
                "Change password",
                on_click=lambda _e: self.show_message("Password changes are handled by the account service."),
                style=ft.ButtonStyle(color=self.c["text"]),
            ),
            ft.Divider(height=1, color=self.c["border"]),
            ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Column(spacing=2, expand=True, controls=[
                        ft.Text("Two-factor authentication", size=10, weight=ft.FontWeight.W_600, color=self.c["text"]),
                        ft.Text("An extra layer of security for your account.", size=9, color=self.c["muted"]),
                    ]),
                    ft.Switch(value=True, active_color=self.c["primary"], disabled=True),
                ],
            ),
            ft.Text("Enabled with an authenticator app.", size=9, color=self.c["positive_text"]),
        ]))

        preferences = self._settings_surface(ft.Column(spacing=12, controls=[
            self._card_title("Preferences", subtitle="Saved for this workspace session."),
            ft.ResponsiveRow(spacing=12, controls=[
                ft.Container(col={"xs": 12, "sm": 6}, content=ft.Dropdown(
                    label="Language", value="English (US)", options=[ft.dropdown.Option("English (US)")],
                    text_size=12, height=52, border=ft.InputBorder.NONE, border_radius=8,
                    filled=True, fill_color=self.c["soft"],
                )),
                ft.Container(col={"xs": 12, "sm": 6}, content=ft.Dropdown(
                    label="Time zone", value="Asia/Manila (UTC+08:00)", options=[ft.dropdown.Option("Asia/Manila (UTC+08:00)")],
                    text_size=12, height=52, border=ft.InputBorder.NONE, border_radius=8,
                    filled=True, fill_color=self.c["soft"],
                )),
                ft.Container(col={"xs": 12, "sm": 6}, content=ft.Dropdown(
                    label="Date format", value="MM / DD / YYYY", options=[ft.dropdown.Option("MM / DD / YYYY")],
                    text_size=12, height=52, border=ft.InputBorder.NONE, border_radius=8,
                    filled=True, fill_color=self.c["soft"],
                )),
                ft.Container(col={"xs": 12, "sm": 6}, content=ft.Dropdown(
                    label="Currency", value="PHP — Philippine peso", options=[ft.dropdown.Option("PHP — Philippine peso")],
                    text_size=12, height=52, border=ft.InputBorder.NONE, border_radius=8,
                    filled=True, fill_color=self.c["soft"],
                )),
            ]),
        ]))

        notifications = self._settings_surface(ft.Column(spacing=12, controls=[
            self._card_title("Notifications", subtitle="Choose what reaches your desk."),
            *[
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Text(label, size=10, color=self.c["text"], expand=True),
                        ft.Switch(
                            value=value,
                            active_color=self.c["primary"],
                            on_change=lambda e, name=label: self._toggle_notification(name, e),
                        ),
                    ],
                )
                for label, value in self.notification_prefs.items()
            ],
        ]))

        tabs = self._tabs(self.SETTINGS_TABS, self.settings_tab, self._settings_tab_click)
        self._show_settings_screen([
            self._settings_header(),
            tabs,
            self._settings_body(personal, security, preferences, notifications),
        ])

    def _settings_body(
        self,
        personal: ft.Control,
        security: ft.Control,
        preferences: ft.Control,
        notifications: ft.Control,
    ) -> ft.Control:
        if self.settings_tab == "profile":
            return ft.Column(spacing=12, controls=[
                self._columns(personal, security),
                self._columns(preferences, notifications),
            ])
        if self.settings_tab == "workspace":
            return self._workspace_settings()
        if self.settings_tab == "notifications":
            return notifications
        if self.settings_tab == "security":
            return self._columns(security, self._session_card())
        return self._billing_settings()

    def _workspace_settings(self) -> ft.Control:
        try:
            fleet = len(self.api.list_cars())
        except ApiError:
            fleet = len(getattr(self, "cars", []) or [])
        try:
            team = str(len(self.api.list_users()))
        except ApiError:
            team = "—"
        return self._settings_surface(ft.Column(spacing=12, controls=[
            self._card_title("Workspace", subtitle="The fleet and team behind this workspace."),
            ft.ResponsiveRow(spacing=12, controls=[
                ft.Container(col={"xs": 12, "sm": 6}, content=self._field("Workspace name", "DriveEase Rentals", read_only=True)),
                ft.Container(col={"xs": 12, "sm": 6}, content=self._field("Home branch", self.home_branch, read_only=True)),
                ft.Container(col={"xs": 12, "sm": 6}, content=self._field("Vehicles in fleet", str(fleet), read_only=True)),
                ft.Container(col={"xs": 12, "sm": 6}, content=self._field("Team members", team, read_only=True)),
            ]),
            ft.Text(
                "Company profile editing is not part of the current API. Fleet and team counts come from the backend.",
                size=9,
                color=self.c["muted"],
            ),
        ]))

    def _session_card(self) -> ft.Control:
        return self._settings_surface(ft.Column(spacing=12, controls=[
            self._card_title("Session", subtitle="This device is signed in to your account."),
            ft.Row(spacing=10, controls=[
                ft.Icon(ft.Icons.VERIFIED_USER_OUTLINED, size=18, color=self.c["positive_text"]),
                ft.Text(self.current_user.get("email", "—"), size=10, color=self.c["text"], no_wrap=True),
            ]),
            ft.OutlinedButton(
                "Log out",
                icon=ft.Icons.LOGOUT,
                on_click=lambda _e: self._end_session(),
                style=ft.ButtonStyle(color=self.c["danger_text"]),
            ),
        ]))

    def _billing_settings(self) -> ft.Control:
        records = getattr(self, "reservations", None)
        if records is None:
            records = getattr(self, "reservations_data", [])
        completed = [item for item in records if item.get("status") == "completed"]
        collected = sum(float(item.get("total_price") or 0) for item in completed)
        return self._settings_surface(ft.Column(spacing=12, controls=[
            self._card_title("Billing & plan", subtitle="Payments are recorded offline until the gateway is connected."),
            ft.Text("Operations plan", size=16, weight=ft.FontWeight.BOLD, color=self.c["text"]),
            ft.Text("One workspace for the fleet, reservations and people.", size=10, color=self.c["muted"]),
            ft.Divider(height=1, color=self.c["border"]),
            ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[
                ft.Text("Collected from completed rentals", size=10, color=self.c["muted"]),
                ft.Text(self._money(collected), size=12, weight=ft.FontWeight.BOLD, color=self.c["text"]),
            ]),
            ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[
                ft.Text("Payment gateway", size=10, color=self.c["muted"]),
                ft.Text("Not connected", size=10, color=self.c["warning_text"]),
            ]),
            ft.Text(
                "The payments API will be added later. Until then, record payments outside the app.",
                size=9,
                color=self.c["muted"],
            ),
        ]))

    def _toggle_notification(self, label: str, event: ft.ControlEvent) -> None:
        self.notification_prefs[label] = bool(getattr(event, "data", False) in (True, "true", "True"))
        self.show_message(f"{label} preference saved for this session.")

    def _save_settings(self, _event: ft.ControlEvent | None = None) -> None:
        values = self._read_profile_fields()
        full_name = f"{values.get('first', '')} {values.get('last', '')}".strip()
        email = values.get("email", "")
        if len(full_name) < 2:
            self.show_message("Enter your first and last name.")
            return
        if "@" not in email:
            self.show_message("Enter a valid email address.")
            return
        user_id = self.current_user.get("id")
        if user_id is None:
            self.show_message("This session has no account id. Sign in again.")
            return
        try:
            updated = self.api.update_user(
                int(user_id),
                {"full_name": full_name, "email": email, "phone": values.get("phone") or None},
            )
        except ApiError as exc:
            self.show_message(str(exc))
            return
        if isinstance(updated, dict):
            self.current_user.update(updated)
        else:
            self.current_user.update({"full_name": full_name, "email": email, "phone": values.get("phone")})
        self.settings_values = None
        self.show_message("Settings saved.")
        self._redraw_settings()

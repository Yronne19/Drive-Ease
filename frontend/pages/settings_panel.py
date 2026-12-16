"""Settings screen shared by the customer, staff and admin workspaces.

The panel uses the helpers of its host (``c``, ``compact``, ``_surface`` …), so
the same layout appears in every workspace.
"""

from __future__ import annotations

from typing import Any, Callable

import flet as ft

from services.api_client import ApiError
from utils.models import PICKUP_CITY
from utils.formatters import money
from utils.validation import (
    contact_phone_error,
    email_error,
    normalize_contact_phone,
    username_error,
)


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
        saved = self.current_user.get("preferences") or {}
        saved_notifications = saved.get("notifications") or {}
        self.notification_prefs = {
            "Reservation updates": bool(saved_notifications.get("Reservation updates", True)),
            "Payment alerts": bool(saved_notifications.get("Payment alerts", True)),
            "Daily activity digest": bool(saved_notifications.get("Daily activity digest", False)),
            "Product news": bool(saved_notifications.get("Product news", False)),
        }
        defaults = {
            "language": "English (PH)",
            "timezone": "Asia/Manila (UTC+08:00)",
            "date_format": "MM / DD / YYYY",
            "currency": "PHP — Philippine peso (₱)",
        }
        self.preferences = {key: saved.get(key, value) for key, value in defaults.items()}
        self._settings_error: ft.Text | None = None
        self.profile_picture_picker = ft.FilePicker()
        self.page.services.append(self.profile_picture_picker)
        self._dialog_widths: dict[int, int] = {}
        self._settings_baseline = self._current_settings()

    # ---------- shared pieces ----------

    @staticmethod
    def _money(value: Any) -> str:
        return money(value)

    def _profile_avatar(self, radius: int = 18) -> ft.CircleAvatar:
        name = str(self.current_user.get("full_name", "DriveEase member"))
        initials = "".join(part[0] for part in name.split()[:2]).upper() or "DE"
        image_url = self.api.resolve_image_url(self.current_user.get("profile_picture_url"))
        return ft.CircleAvatar(
            radius=radius,
            bgcolor=self.c["primary"],
            color="#FFFFFF",
            foreground_image_src=image_url,
            content=ft.Text(initials, size=max(9, radius * 0.55), weight=ft.FontWeight.BOLD),
        )

    async def _pick_profile_picture(self) -> None:
        files = await self.profile_picture_picker.pick_files(
            dialog_title="Choose a profile picture",
            file_type=ft.FilePickerFileType.CUSTOM,
            allowed_extensions=["png", "jpg", "jpeg", "webp"],
            allow_multiple=False,
            with_data=True,
            compression_quality=85,
        )
        if not files:
            return
        image = files[0]
        if image.size > 5 * 1024 * 1024:
            self.show_message("Choose an image that is 5 MB or smaller.")
            return
        if not image.bytes:
            self.show_message("The selected image could not be read.")
            return
        try:
            updated = self.api.upload_profile_picture(image.name, image.bytes)
        except ApiError as exc:
            self.show_message(str(exc))
            return
        self.current_user.update(updated)
        self.show_message("Profile picture updated.")
        self._redraw_settings()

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

    # ---------- dialog sizing and unsaved-changes tracking ----------

    def _dialog_width(self, width: int) -> int:
        """Shrink a dialog so it fits the current window width at any size."""
        page_width = int(self.page.width or 1280)
        return max(196, min(width, page_width - 144))

    def _dialog_max_height(self) -> int:
        """Cap dialog body height so title and actions stay visible."""
        page_height = int(self.page.height or 800)
        return max(220, min(560, page_height - 220))

    def _sync_dialog_size(self) -> None:
        """Re-fit every open dialog after the window is resized."""
        dialogs = getattr(self.page, "_dialogs", None)
        if dialogs is None:
            return
        widths = self._dialog_widths
        changed = False
        max_height = self._dialog_max_height()
        for dialog in list(getattr(dialogs, "controls", []) or []):
            if not getattr(dialog, "open", False):
                widths.pop(id(dialog), None)
                continue
            content = getattr(dialog, "content", None)
            if isinstance(content, ft.Container) and isinstance(content.width, (int, float)):
                base = widths.setdefault(id(dialog), int(content.width))
                new_width = self._dialog_width(base)
                if content.width != new_width:
                    content.width = new_width
                    changed = True
                if content.max_height is not None and content.max_height != max_height:
                    content.max_height = max_height
                    changed = True
        if changed:
            self.page.update()

    def _profile_defaults(self) -> dict[str, str]:
        user = self.current_user
        name_parts = str(user.get("full_name", "")).split()
        return {
            "first": name_parts[0] if name_parts else "",
            "last": " ".join(name_parts[1:]),
            "username": str(user.get("username") or ""),
            "email": str(user.get("email", "")),
            "phone": str(user.get("phone") or ""),
            "address": str(user.get("address") or ""),
        }

    def _current_settings(self) -> dict[str, Any]:
        profile = (
            self._read_profile_fields()
            if self.profile_fields
            else self._profile_defaults()
        )
        return {
            "profile": profile,
            "preferences": dict(self.preferences),
            "notifications": dict(self.notification_prefs),
        }

    def _is_settings_dirty(self) -> bool:
        return self._current_settings() != self._settings_baseline

    def _check_settings_dirty(self) -> None:
        """Show the save bar only while there are unsaved changes."""
        footer = getattr(self, "_settings_footer", None)
        if footer is None:
            return
        dirty = self._is_settings_dirty()
        if footer.visible == dirty:
            return
        footer.visible = dirty
        try:
            if footer.page is not None:
                footer.update()
        except RuntimeError:
            pass

    def _discard_settings(self, _event: ft.ControlEvent | None = None) -> None:
        base = self._settings_baseline
        self.preferences = dict(base["preferences"])
        self.notification_prefs = dict(base["notifications"])
        self.settings_values = dict(base["profile"])
        self._redraw_settings()

    def _build_settings_bar(self) -> ft.Container:
        c = self.c
        page_width = int(self.page.width or 1280)
        status = ft.Text(
            "Unsaved changes",
            size=10.5,
            weight=ft.FontWeight.W_600,
            color=c["warning_text"],
            expand=True,
        )
        return ft.Container(
            width=max(240, min(460, page_width - 36)),
            padding=ft.Padding.symmetric(horizontal=14, vertical=10),
            bgcolor=c["card"],
            border=ft.Border.all(1, c["border"]),
            border_radius=12,
            shadow=ft.BoxShadow(
                blur_radius=18, spread_radius=0, color="#33000000", offset=ft.Offset(0, 4)
            ),
            content=ft.Row(
                spacing=8,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Icon(ft.Icons.EDIT_NOTIFICATIONS_OUTLINED, size=16, color=c["primary"]),
                    status,
                    ft.TextButton(
                        "Discard",
                        on_click=self._discard_settings,
                        style=ft.ButtonStyle(color=c["muted"]),
                    ),
                    ft.FilledButton(
                        "Save changes",
                        on_click=self._save_settings,
                        height=32,
                        style=ft.ButtonStyle(
                            bgcolor=c["accent"],
                            color=c["on_accent"],
                            shape=ft.RoundedRectangleBorder(radius=8),
                            padding=ft.Padding.symmetric(horizontal=12),
                        ),
                    ),
                ],
            ),
        )

    # ---------- redraw hooks ----------

    def _show_settings_screen(self, controls: list[ft.Control]) -> None:
        """Mount the settings screen with a floating save bar over the content."""
        screen = self._screen("Settings", [*controls, ft.Container(height=84)])
        self._settings_footer = ft.Container(
            left=0,
            right=0,
            bottom=0,
            padding=ft.Padding.only(left=12, right=12, bottom=18),
            visible=self._is_settings_dirty(),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.CENTER,
                controls=[self._build_settings_bar()],
            ),
        )
        content = ft.Stack(expand=True, controls=[screen, self._settings_footer])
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
        if not read_only:
            field.on_change = lambda _e: self._check_settings_dirty()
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

    def _settings_header(self) -> ft.Column:
        c = self.c
        return ft.Column(spacing=3, controls=[
            ft.Text("Settings", size=24, weight=ft.FontWeight.BOLD, color=c["text"]),
            ft.Text("Make DriveEase work the way you do.", size=10, color=c["muted"]),
        ])

    def settings(self, _event: ft.ControlEvent | None = None) -> None:
        values = self.settings_values or self._profile_defaults()
        self.profile_fields = {}
        role = self._settings_role_label()

        first_last = ft.ResponsiveRow(spacing=12, controls=[
            ft.Container(col={"xs": 12, "sm": 6}, content=self._settings_field("first", "First name", values["first"])),
            ft.Container(col={"xs": 12, "sm": 6}, content=self._settings_field("last", "Last name", values["last"])),
        ])
        contact = ft.ResponsiveRow(spacing=12, controls=[
            ft.Container(col={"xs": 12, "sm": 6}, content=self._settings_field("email", "Email address", values["email"])),
            ft.Container(col={"xs": 12, "sm": 6}, content=self._settings_field("phone", "Contact number (09XXXXXXXXX)", values["phone"])),
        ])
        account = ft.ResponsiveRow(spacing=12, controls=[
            ft.Container(col={"xs": 12, "sm": 6}, content=self._settings_field("username", "Username", values["username"])),
            ft.Container(col={"xs": 12, "sm": 6}, content=self._settings_field("address", "Address (optional)", values["address"])),
        ])
        self._settings_error = ft.Text("", size=10, color=self.c["danger_text"], no_wrap=False)
        role_service_area = ft.ResponsiveRow(spacing=12, controls=[
            ft.Container(col={"xs": 12, "sm": 6}, content=self._field("Role", role, read_only=True)),
            ft.Container(col={"xs": 12, "sm": 6}, content=self._field("Service area", PICKUP_CITY, read_only=True)),
        ])

        personal = self._settings_surface(ft.Column(spacing=12, controls=[
            self._card_title("Personal information", subtitle="Your details are visible to your team."),
            ft.Row(spacing=12, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                self._profile_avatar(34),
                ft.Column(expand=True, spacing=3, controls=[
                    ft.Text("Profile picture", size=10, weight=ft.FontWeight.W_600, color=self.c["text"]),
                    ft.Text("PNG, JPG, or WEBP · up to 5 MB", size=9, color=self.c["muted"]),
                ]),
                ft.OutlinedButton(
                    "Change photo" if self.current_user.get("profile_picture_url") else "Add photo",
                    icon=ft.Icons.PERSON_OUTLINE,
                    on_click=lambda _e: self.page.run_task(self._pick_profile_picture),
                    style=ft.ButtonStyle(color=self.c["primary"]),
                ),
            ]),
            first_last,
            contact,
            account,
            self._settings_error,
            role_service_area,
        ]))

        security = self._settings_surface(ft.Column(spacing=12, controls=[
            self._card_title("Security", subtitle="Keep your account protected."),
            ft.Column(spacing=3, controls=[
                ft.Text("Password", size=10, weight=ft.FontWeight.W_600, color=self.c["text"]),
                ft.Text("Update your account password anytime.", size=9, color=self.c["muted"]),
            ]),
            ft.OutlinedButton(
                "Change password",
                on_click=self._open_password_dialog,
                style=ft.ButtonStyle(color=self.c["text"]),
            ),
            ft.Divider(height=1, color=self.c["border"]),
            ft.Row(
                spacing=8,
                controls=[
                    ft.Icon(ft.Icons.VERIFIED_USER_OUTLINED, size=16, color=self.c["positive_text"]),
                    ft.Text("Your password is secured!", size=9, color=self.c["muted"], expand=True),
                ],
            ),
        ]))

        preferences = self._settings_surface(ft.Column(spacing=12, controls=[
            self._card_title("Preferences", subtitle="Save changes to keep these settings on your account."),
            ft.ResponsiveRow(spacing=12, controls=[
                ft.Container(col={"xs": 12, "sm": 6}, content=ft.Dropdown(
                    label="Language",
                    value=self.preferences["language"],
                    options=[ft.dropdown.Option("English (PH)"), ft.dropdown.Option("Filipino / Tagalog")],
                    text_size=12, height=52, border=ft.InputBorder.NONE, border_radius=8,
                    filled=True, fill_color=self.c["soft"],
                    on_select=lambda e: self._set_preference("language", e.data),
                )),
                ft.Container(col={"xs": 12, "sm": 6}, content=ft.Dropdown(
                    label="Time zone",
                    value=self.preferences["timezone"],
                    options=[ft.dropdown.Option("Asia/Manila (UTC+08:00)")],
                    text_size=12, height=52, border=ft.InputBorder.NONE, border_radius=8,
                    filled=True, fill_color=self.c["soft"],
                    on_select=lambda e: self._set_preference("timezone", e.data),
                )),
                ft.Container(col={"xs": 12, "sm": 6}, content=ft.Dropdown(
                    label="Date format",
                    value=self.preferences["date_format"],
                    options=[ft.dropdown.Option("MM / DD / YYYY"), ft.dropdown.Option("YYYY-MM-DD")],
                    text_size=12, height=52, border=ft.InputBorder.NONE, border_radius=8,
                    filled=True, fill_color=self.c["soft"],
                    on_select=lambda e: self._set_preference("date_format", e.data),
                )),
                ft.Container(col={"xs": 12, "sm": 6}, content=ft.Dropdown(
                    label="Currency",
                    value=self.preferences["currency"],
                    options=[ft.dropdown.Option("PHP — Philippine peso (₱)")],
                    text_size=12, height=52, border=ft.InputBorder.NONE, border_radius=8,
                    filled=True, fill_color=self.c["soft"],
                    on_select=lambda e: self._set_preference("currency", e.data),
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

        tab_options = tuple(
            tab for tab in self.SETTINGS_TABS
            if not (self._is_staff_role() and tab[0] == "billing")
        )
        tabs = self._tabs(tab_options, self.settings_tab, self._settings_tab_click)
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
            sections = [personal.content, security.content, preferences.content, notifications.content]
            return self._settings_surface(
                ft.Column(
                    spacing=18,
                    controls=[
                        sections[0],
                        ft.Divider(height=1, color=self.c["border"]),
                        sections[1],
                        ft.Divider(height=1, color=self.c["border"]),
                        sections[2],
                        ft.Divider(height=1, color=self.c["border"]),
                        sections[3],
                    ],
                ),
                padding=20,
            )
        if self.settings_tab == "workspace":
            return self._workspace_settings()
        if self.settings_tab == "notifications":
            return notifications
        if self.settings_tab == "security":
            return security #self._columns(security, self._session_card())
        return self._billing_settings()

    def _is_staff_role(self) -> bool:
        return str(self.current_user.get("role", "customer")).lower() == "staff"

    def _workspace_settings(self) -> ft.Control:
        is_staff = str(self.current_user.get("role", "customer")).lower() in {"admin", "staff"}
        fields = [
            ft.Container(col={"xs": 12, "sm": 6}, content=self._field("Workspace name", "DriveEase Philippines", read_only=True)),
            ft.Container(col={"xs": 12, "sm": 6}, content=self._field("Service area", PICKUP_CITY, read_only=True)),
        ]
        if not self._is_staff_role():
            try:
                fleet = len(self.api.list_cars())
            except ApiError:
                fleet = len(getattr(self, "cars", []) or [])
            fields.append(ft.Container(col={"xs": 12, "sm": 6}, content=self._field("Vehicles in fleet", str(fleet), read_only=True)))
        if is_staff:
            try:
                team = str(len(self.api.list_users()))
            except ApiError:
                team = "—"
            fields.append(ft.Container(col={"xs": 12, "sm": 6}, content=self._field("Registered accounts", team, read_only=True)))
        return self._settings_surface(ft.Column(spacing=12, controls=[
            self._card_title("Workspace", subtitle="DriveEase service area details."),
            ft.ResponsiveRow(spacing=12, controls=fields),
            ft.Text(
                "Workspace details are fetched live from the backend.",
                size=9,
                color=self.c["muted"],
            ),
        ]))

    # Session card dialog on settings page
    # def _session_card(self) -> ft.Control:
    #     return self._settings_surface(ft.Column(spacing=12, controls=[
    #         self._card_title("Session", subtitle="This device is signed in to your account."),
    #         ft.Row(spacing=10, controls=[
    #             ft.Icon(ft.Icons.VERIFIED_USER_OUTLINED, size=18, color=self.c["positive_text"]),
    #             ft.Text(self.current_user.get("email", "—"), size=10, color=self.c["text"], no_wrap=True),
    #         ]),
    #         ft.OutlinedButton(
    #             "Log out",
    #             icon=ft.Icons.LOGOUT,
    #             on_click=lambda _e: self._end_session(),
    #             style=ft.ButtonStyle(color=self.c["danger_text"]),
    #         ),
    #     ]))

    def _billing_settings(self) -> ft.Control:
        is_staff = str(self.current_user.get("role", "customer")).lower() in {"admin", "staff"}
        try:
            summary = self.api.get_payment_summary()
        except ApiError:
            summary = {}
        collected = summary.get("total_collected", 0)
        pending = summary.get("pending_balance", 0)
        deposits = summary.get("deposits_held", 0)
        return self._settings_surface(ft.Column(spacing=12, controls=[
            self._card_title(
                "Billing & payments",
                subtitle="Live payment ledger summary (PHP).",
            ),
            ft.Text(
                "DriveEase PH Operations" if is_staff else "Personal Billing Summary",
                size=16,
                weight=ft.FontWeight.BOLD,
                color=self.c["text"],
            ),
            ft.Text(
                "Supports Cash, GCash, and Credit Card.",
                size=10,
                color=self.c["muted"],
            ),
            ft.Divider(height=1, color=self.c["border"]),
            ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[
                ft.Text("Total paid", size=10, color=self.c["muted"]),
                ft.Text(self._money(collected), size=12, weight=ft.FontWeight.BOLD, color=self.c["positive_text"]),
            ]),
            ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[
                ft.Text("Outstanding balance", size=10, color=self.c["muted"]),
                ft.Text(self._money(pending), size=12, weight=ft.FontWeight.BOLD, color=self.c["warning_text"]),
            ]),
            ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[
                ft.Text("Security deposits held", size=10, color=self.c["muted"]),
                ft.Text(self._money(deposits), size=12, weight=ft.FontWeight.BOLD, color=self.c["text"]),
            ]),
        ]))

    def _open_password_dialog(self, _event: ft.ControlEvent | None = None) -> None:
        c = self.c
        current_pw = self._field("Current password", "", password=True, can_reveal_password=True)
        new_pw = self._field("New password (min 8 chars)", "", password=True, can_reveal_password=True)
        confirm_pw = self._field("Confirm new password", "", password=True, can_reveal_password=True)

        def submit(_e: ft.ControlEvent) -> None:
            cur = current_pw.value or ""
            nxt = new_pw.value or ""
            conf = confirm_pw.value or ""
            if not cur or len(nxt) < 8:
                self.show_message("Enter your current password and a new password (min 8 characters).")
                return
            if nxt != conf:
                self.show_message("New passwords do not match.")
                return
            try:
                self.api.change_password(cur, nxt)
            except ApiError as exc:
                self.show_message(str(exc))
                return
            self.page.pop_dialog()
            self.show_message("Password updated successfully.")

        self.page.show_dialog(ft.AlertDialog(
            modal=True,
            scrollable=True,
            bgcolor=c["card"],
            title=ft.Text("Change password", color=c["text"]),
            content=ft.Container(
                width=self._dialog_width(400),
                content=ft.Column(tight=True, spacing=10, controls=[current_pw, new_pw, confirm_pw]),
            ),
            actions=[
                ft.TextButton("Cancel", on_click=lambda _e: self.page.pop_dialog()),
                ft.FilledButton(
                    "Update password",
                    on_click=submit,
                    style=ft.ButtonStyle(bgcolor=c["accent"], color=c["on_accent"]),
                ),
            ],
        ))

    def _set_preference(self, key: str, value: str | None) -> None:
        if value:
            self.preferences[key] = value
            self._check_settings_dirty()

    def _toggle_notification(self, label: str, event: ft.ControlEvent) -> None:
        self.notification_prefs[label] = bool(getattr(event, "data", False) in (True, "true", "True"))
        self._check_settings_dirty()

    def _settings_error_message(self, message: str) -> None:
        error = self._settings_error
        if error is not None:
            error.value = message
            try:
                if error.page is not None:
                    error.update()
            except RuntimeError:
                pass
        self.show_message(message)

    def _save_settings(self, _event: ft.ControlEvent | None = None) -> None:
        values = self._read_profile_fields()
        full_name = f"{values.get('first', '')} {values.get('last', '')}".strip()
        username = (values.get("username") or "").strip().lower()
        email = (values.get("email") or "").strip().lower()
        phone_raw = values.get("phone") or ""
        address = (values.get("address") or "").strip() or None
        if len(full_name) < 2:
            self._settings_error_message("Enter your first and last name.")
            return
        username_message = username_error(username, required=True)
        if username_message:
            self._settings_error_message(f"Username: {username_message.lower()}.")
            return
        email_message = email_error(email)
        if email_message:
            self._settings_error_message(f"Email: {email_message.lower()}.")
            return
        phone_message = contact_phone_error(phone_raw)
        if phone_message:
            self._settings_error_message(f"Contact number: {phone_message.lower()}.")
            return
        user_id = self.current_user.get("id")
        if user_id is None:
            self._settings_error_message("This session has no account id. Sign in again.")
            return
        phone = normalize_contact_phone(phone_raw) or None
        try:
            updated = self.api.update_user(
                int(user_id),
                {
                    "full_name": full_name,
                    "username": username,
                    "email": email,
                    "phone": phone,
                    "address": address,
                    "preferences": {
                        **self.preferences,
                        "service_area": PICKUP_CITY,
                        "notifications": dict(self.notification_prefs),
                    },
                },
            )
        except ApiError as exc:
            self._settings_error_message(str(exc))
            return
        if isinstance(updated, dict):
            self.current_user.update(updated)
        else:
            self.current_user.update({
                "full_name": full_name,
                "username": username,
                "email": email,
                "phone": phone,
                "address": address,
            })
        self.settings_values = None
        self.profile_fields = {}
        self._settings_baseline = {
            "profile": self._profile_defaults(),
            "preferences": dict(self.preferences),
            "notifications": dict(self.notification_prefs),
        }
        self.show_message("Settings saved.")
        self._redraw_settings()

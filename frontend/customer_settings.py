import flet as ft


# =========================
# CUSTOMER SETTINGS
# =========================

class customer_settings:

    NAV_ITEMS = [
        (ft.Icons.DASHBOARD_OUTLINED, "Dashboard"),
        (ft.Icons.DIRECTIONS_CAR_OUTLINED, "Browse cars"),
        (ft.Icons.BOOK_ONLINE_OUTLINED, "My bookings"),
        (ft.Icons.SETTINGS_OUTLINED, "Settings"),
    ]

    TABS = [
        "Preferences",
        "Notifications",
        "Security",
        "Billing & Plan",
    ]

    # =========================
    # INITIALIZATION
    # =========================

    def __init__(self, page: ft.Page, show_page, colors: dict):

        self.page = page
        self.show_page = show_page
        self.c = colors

        self.active_tab = "Preferences"

        self.fields = {}
        self.switches = {}

        self.page.title = "Drive Ease | Customer Settings"

    # =========================
    # GENERAL COMPONENTS
    # =========================

    def show_message(self, message):

        c = self.c

        snack = ft.SnackBar(
            content=ft.Text(message, color=c["WHITE"]),
            bgcolor=c["GREEN"]
        )

        if hasattr(self.page, "show_dialog"):
            self.page.show_dialog(snack)
        else:
            self.page.open(snack)

    def create_card(self, title, description, controls):

        c = self.c

        return ft.Container(
            content=ft.Column(
                [
                    ft.Text(
                        title,
                        size=18,
                        weight=ft.FontWeight.BOLD,
                        color=c["DARK"]
                    ),

                    ft.Text(
                        description,
                        size=12,
                        color=c["MUTED"]
                    ),

                    ft.Divider(color=c["BORDER"]),

                    *controls
                ],
                spacing=15
            ),

            bgcolor=c["CARD_BG"],
            padding=22,
            border=ft.Border.all(1, c["BORDER"]),
            border_radius=14,
            width=700
        )

    def create_textfield(
        self,
        label,
        value="",
        password=False,
        hint=None
    ):

        c = self.c

        field = ft.TextField(
            label=label,
            value=value,
            hint_text=hint,
            password=password,
            can_reveal_password=password,

            border_color=c["BORDER"],
            focused_border_color=c["GREEN"],

            bgcolor=c["WHITE"],
            text_size=13,
            border_radius=9,

            expand=True
        )

        self.fields[label] = field

        return field

    def create_dropdown(self, label, value, options):

        c = self.c

        dropdown = ft.Dropdown(
            label=label,
            value=value,
            options=[ft.dropdown.Option(o) for o in options],

            border_color=c["BORDER"],
            focused_border_color=c["GREEN"],
            bgcolor=c["WHITE"],
            expand=True
        )

        self.fields[label] = dropdown

        return dropdown

    def create_switch(self, label, value=True):

        c = self.c

        control = ft.Switch(
            label=label,
            value=value,

            active_track_color=c["GREEN"],
            inactive_track_color=c["BORDER"],

            label_style=ft.TextStyle(
                size=13,
                color=c["DARK"]
            )
        )

        self.switches[label] = control

        return control

    def create_button(self, label, function):

        c = self.c

        return ft.ElevatedButton(
            label,
            on_click=function,

            bgcolor=c["GREEN"],
            color=c["WHITE"],
            height=42,

            style=ft.ButtonStyle(
                shape=ft.RoundedRectangleBorder(radius=9)
            )
        )

    # =========================
    # SIDEBAR
    # =========================

    def build_sidebar(self):

        c = self.c

        nav_controls = []

        for icon, label in self.NAV_ITEMS:

            selected = label == "Settings"

            nav_controls.append(
                ft.Container(
                    content=ft.Row(
                        [
                            ft.Icon(
                                icon,
                                color=c["WHITE"] if selected else c["LIGHT_GREEN"],
                                size=19
                            ),

                            ft.Text(
                                label,
                                color=c["WHITE"] if selected else c["LIGHT_GREEN"],
                                size=13,

                                weight=(
                                    ft.FontWeight.BOLD
                                    if selected
                                    else ft.FontWeight.NORMAL
                                )
                            )
                        ],

                        spacing=13
                    ),

                    padding=13,
                    border_radius=9,

                    bgcolor=c["GREEN"] if selected else None,

                    on_click=lambda e, name=label: self.navigate(name),

                    ink=True
                )
            )

        return ft.Container(
            content=ft.Column(
                [
                    # LOGO

                    ft.Container(
                        content=ft.Column(
                            [
                                ft.Text(
                                    "drive ease",
                                    color=c["WHITE"],
                                    size=26,
                                    weight=ft.FontWeight.BOLD
                                ),

                                ft.Text(
                                    "CAR RENTAL SERVICE",
                                    color=c["LIGHT_GREEN"],
                                    size=9
                                )
                            ],

                            spacing=2
                        ),

                        padding=ft.padding.only(
                            left=8,
                            top=14,
                            bottom=26
                        )
                    ),

                    # MENU LABEL

                    ft.Text(
                        "CUSTOMER MENU",
                        color=c["LIGHT_GREEN"],
                        size=10,
                        weight=ft.FontWeight.BOLD
                    ),

                    *nav_controls,

                    ft.Container(expand=True),

                    ft.Divider(color=c["GREEN"]),

                    # ACCOUNT INFORMATION

                    ft.Row(
                        [
                            ft.CircleAvatar(
                                content=ft.Text("C", color=c["WHITE"]),
                                bgcolor=c["GREEN"]
                            ),

                            ft.Column(
                                [
                                    ft.Text(
                                        "Customer",
                                        color=c["WHITE"],
                                        size=12,
                                        weight=ft.FontWeight.BOLD
                                    ),

                                    ft.Text(
                                        "Customer Account",
                                        color=c["LIGHT_GREEN"],
                                        size=10
                                    )
                                ],

                                spacing=2
                            )
                        ],

                        spacing=10
                    ),

                    # LOG OUT

                    ft.Container(
                        content=ft.Row(
                            [
                                ft.Icon(
                                    ft.Icons.LOGOUT,
                                    color=c["LIGHT_GREEN"],
                                    size=19
                                ),

                                ft.Text(
                                    "Log out",
                                    color=c["LIGHT_GREEN"],
                                    size=13
                                )
                            ],

                            spacing=13
                        ),

                        padding=13,
                        border_radius=9,
                        on_click=lambda e: self.show_page("login"),
                        ink=True
                    )
                ],

                spacing=12,
                expand=True
            ),

            width=240,
            bgcolor=c["DARK"],
            padding=18
        )

    def navigate(self, page_name):

        if page_name == "Settings":

            self.refresh()

        else:

            self.show_message(
                f"{page_name} page is not connected yet."
            )

    # =========================
    # TOP BAR
    # =========================

    def build_topbar(self):

        c = self.c

        return ft.Container(
            content=ft.Row(
                [
                    ft.Column(
                        [
                            ft.Text(
                                "Settings",
                                size=23,
                                weight=ft.FontWeight.BOLD,
                                color=c["DARK"]
                            ),

                            ft.Text(
                                "Manage your account preferences and settings.",
                                size=12,
                                color=c["MUTED"]
                            )
                        ],

                        spacing=4
                    ),

                    ft.Container(expand=True),

                    ft.IconButton(
                        icon=ft.Icons.NOTIFICATIONS_NONE,
                        icon_color=c["DARK"],
                        tooltip="Notifications"
                    ),

                    ft.CircleAvatar(
                        content=ft.Text("C", color=c["WHITE"]),
                        bgcolor=c["GREEN"],
                        radius=18
                    )
                ],

                alignment=ft.MainAxisAlignment.SPACE_BETWEEN
            ),

            padding=ft.padding.symmetric(
                horizontal=30,
                vertical=18
            ),

            bgcolor=c["WHITE"],

            border=ft.Border.only(
                bottom=ft.BorderSide(1, c["BORDER"])
            )
        )

    # =========================
    # SETTINGS TABS
    # =========================

    def build_tabs(self):

        c = self.c

        tab_controls = []

        for tab in self.TABS:

            selected = tab == self.active_tab

            tab_controls.append(
                ft.Container(
                    content=ft.Text(
                        tab,
                        size=12,

                        color=c["WHITE"] if selected else c["MUTED"],

                        weight=(
                            ft.FontWeight.BOLD
                            if selected
                            else ft.FontWeight.NORMAL
                        )
                    ),

                    bgcolor=c["GREEN"] if selected else c["WHITE"],

                    padding=ft.padding.symmetric(
                        horizontal=17,
                        vertical=11
                    ),

                    border_radius=8,

                    on_click=lambda e, name=tab: self.change_tab(name),

                    ink=True
                )
            )

        return ft.Row(
            tab_controls,
            spacing=8,
            wrap=True
        )

    def change_tab(self, tab):

        self.active_tab = tab
        self.refresh()

    # =========================
    # PREFERENCES
    # =========================

    def build_preferences(self):

        language = self.create_dropdown(
            "Language",
            "English",
            ["English", "Filipino"]
        )

        currency = self.create_dropdown(
            "Preferred Currency",
            "PHP (₱)",
            ["PHP (₱)", "USD ($)"]
        )

        return ft.Column(
            [
                self.create_card(
                    "General Preferences",
                    "Customize how you use Drive Ease.",

                    [
                        language,
                        currency,

                        self.create_switch("Remember my booking details", True),
                        self.create_switch(
                            "Enable location-based car suggestions",
                            True
                        )
                    ]
                ),

                self.create_button(
                    "Save Preferences",
                    self.save_settings
                )
            ],

            spacing=18
        )

    # =========================
    # NOTIFICATIONS
    # =========================

    def build_notifications(self):

        return ft.Column(
            [
                self.create_card(
                    "Email Notifications",
                    "Choose which updates you want to receive through email.",

                    [
                        self.create_switch("Booking confirmations", True),
                        self.create_switch("Booking reminders", True),
                        self.create_switch("Payment updates", True),
                        self.create_switch("Promotions and special offers", False)
                    ]
                ),

                self.create_card(
                    "App Notifications",
                    "Manage notifications inside Drive Ease.",

                    [
                        self.create_switch("New messages and announcements", True),
                        self.create_switch("Rental status updates", True)
                    ]
                ),

                self.create_button(
                    "Save Notifications",
                    self.save_settings
                )
            ],

            spacing=18
        )

    # =========================
    # SECURITY
    # =========================

    def build_security(self):

        return ft.Column(
            [
                self.create_card(
                    "Change Password",
                    "Update your password to keep your account secure.",

                    [
                        self.create_textfield("Current Password", password=True),
                        self.create_textfield("New Password", password=True),
                        self.create_textfield("Confirm New Password", password=True)
                    ]
                ),

                self.create_card(
                    "Account Security",
                    "Manage additional account protection.",

                    [
                        self.create_switch("Enable login notifications", True),
                        self.create_switch("Remember this device", True)
                    ]
                ),

                self.create_button(
                    "Save Security Settings",
                    self.save_settings
                )
            ],

            spacing=18
        )

    # =========================
    # BILLING & PLAN
    # =========================

    def build_billing(self):

        payment_method = self.create_dropdown(
            "Preferred Payment Method",
            "Cash",
            ["Cash", "GCash", "Bank Transfer"]
        )

        return ft.Column(
            [
                self.create_card(
                    "Billing Information",
                    "Manage the information used for your rental payments.",

                    [
                        self.create_textfield("Billing Name", "Customer Name"),
                        self.create_textfield(
                            "Billing Email",
                            hint="Enter your billing email"
                        ),
                        self.create_textfield(
                            "Contact Number",
                            hint="Enter your contact number"
                        )
                    ]
                ),

                self.create_card(
                    "Payment Preferences",
                    "Choose your preferred payment method.",

                    [payment_method]
                ),

                self.create_button(
                    "Save Billing Settings",
                    self.save_settings
                )
            ],

            spacing=18
        )

    # =========================
    # SAVE SETTINGS
    # =========================

    def save_settings(self, e=None):

        print("\n===== CUSTOMER SETTINGS =====")

        for label, control in self.fields.items():
            print(f"{label}: {control.value}")

        for label, control in self.switches.items():
            print(f"{label}: {control.value}")

        self.show_message("Your settings have been saved.")

    # =========================
    # MAIN CONTENT
    # =========================

    def build_content(self):

        if self.active_tab == "Preferences":
            return self.build_preferences()

        elif self.active_tab == "Notifications":
            return self.build_notifications()

        elif self.active_tab == "Security":
            return self.build_security()

        elif self.active_tab == "Billing & Plan":
            return self.build_billing()

        return ft.Text("Settings page")

    # =========================
    # BUILD PAGE
    # =========================

    def refresh(self):
        """Redraw the page after a tab / menu change."""

        self.page.controls.clear()
        self.page.add(self.build())
        self.page.update()

    def build(self):
        """Return the full page (same as LoginPage.build())."""

        self.fields = {}
        self.switches = {}

        content = ft.Column(
            [
                self.build_topbar(),

                ft.Container(
                    content=ft.Column(
                        [
                            self.build_tabs(),
                            self.build_content()
                        ],

                        spacing=22,
                        scroll=ft.ScrollMode.AUTO
                    ),

                    padding=30,
                    expand=True
                )
            ],

            spacing=0,
            expand=True
        )

        return ft.Row(
            [
                self.build_sidebar(),
                content
            ],

            spacing=0,
            expand=True,
            vertical_alignment=ft.CrossAxisAlignment.STRETCH
        )
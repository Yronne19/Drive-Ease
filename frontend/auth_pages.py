
import flet as ft


# ==========================================
# REUSABLE DESIGN FUNCTIONS
# ==========================================

def branding_panel(colors):

    c = colors

    return ft.Container(
        expand=2,
        bgcolor=c["GREEN"],
        padding=40,

        content=ft.Column(
            spacing=0,
            controls=[

                # LOGO
                ft.Text(
                    "drive ease",
                    size=27,
                    weight=ft.FontWeight.BOLD,
                    color=c["WHITE"],
                ),

                ft.Text(
                    "CAR RENTAL SERVICE",
                    size=8,
                    color="#D4E5DC",
                ),

                ft.Container(height=55),

                # LABEL
                ft.Container(
                    bgcolor="#285F4D",
                    padding=10,
                    border_radius=20,
                    content=ft.Text(
                        "YOUR JOURNEY STARTS HERE",
                        size=9,
                        color="#D6F0A5",
                        weight=ft.FontWeight.BOLD,
                    ),
                ),

                ft.Container(height=20),

                # HEADLINE
                ft.Text(
                    "Find your ride.\nEnjoy the journey.",
                    size=34,
                    weight=ft.FontWeight.BOLD,
                    color=c["WHITE"],
                ),

                ft.Container(height=15),

                ft.Text(
                    "Discover convenient and affordable car "
                    "rentals. Book your next ride with just "
                    "a few simple steps.",
                    size=12,
                    color="#D4E5DC",
                    width=370,
                ),

                ft.Container(height=35),

                # CUSTOMER BENEFITS CARD
                ft.Container(
                    bgcolor="#285F4D",
                    padding=20,
                    border_radius=15,

                    content=ft.Column(
                        spacing=15,
                        controls=[

                            ft.Text(
                                "A BETTER WAY TO TRAVEL",
                                size=9,
                                color="#C8DED2",
                                weight=ft.FontWeight.BOLD,
                            ),

                            ft.Text(
                                "Your next adventure awaits.",
                                size=15,
                                color=c["WHITE"],
                                weight=ft.FontWeight.BOLD,
                            ),

                            benefit_item(
                                "01",
                                "Easy reservations",
                                "Book your preferred vehicle online."
                            ),

                            benefit_item(
                                "02",
                                "Quality vehicles",
                                "Choose from our available car selections."
                            ),

                            benefit_item(
                                "03",
                                "Convenient rentals",
                                "Enjoy a smoother rental experience."
                            ),
                        ],
                    ),
                ),

                ft.Container(height=25),

                ft.Text(
                    "Your destination. Your schedule. Your ride.",
                    size=10,
                    color="#D4E5DC",
                ),

                ft.Container(expand=True),

                ft.Text(
                    "© 2026 Drive Ease. Every journey, made easier.",
                    size=9,
                    color="#D4E5DC",
                ),
            ],
        ),
    )


def benefit_item(number, title, description):

    return ft.Row(
        spacing=12,
        controls=[

            ft.Text(
                number,
                size=10,
                color="#D6F0A5",
                weight=ft.FontWeight.BOLD,
                width=25,
            ),

            ft.Column(
                spacing=3,
                expand=True,
                controls=[

                    ft.Text(
                        title,
                        size=11,
                        color="#FFFFFF",
                        weight=ft.FontWeight.BOLD,
                    ),

                    ft.Text(
                        description,
                        size=9,
                        color="#C8DED2",
                    ),
                ],
            ),

            ft.Text(
                "✓",
                size=14,
                color="#D6F0A5",
            ),
        ],
    )


def create_field(colors, label, hint, password=False):

    c = colors

    return ft.Column(
        spacing=6,
        controls=[

            ft.Text(
                label,
                size=11,
                color=c["DARK"],
                weight=ft.FontWeight.BOLD,
            ),

            ft.TextField(
                hint_text=hint,
                password=password,
                can_reveal_password=password,
                height=47,
                text_size=12,
                color=c["DARK"],
                bgcolor="#F2F5F2",
                border_color="#F2F5F2",
                focused_border_color=c["GREEN"],
                border_radius=8,
                content_padding=12,
            ),
        ],
    )


def create_button(colors, text, action):

    c = colors

    return ft.ElevatedButton(
        text,
        on_click=action,
        width=400,
        height=47,

        style=ft.ButtonStyle(
            bgcolor=c["GREEN"],
            color=c["WHITE"],
            elevation=0,
            shape=ft.RoundedRectangleBorder(
                radius=8
            ),
            text_style=ft.TextStyle(
                size=12,
                weight=ft.FontWeight.BOLD,
            ),
        ),
    )


def show_message(page, colors, message):

    page.open(
        ft.SnackBar(
            content=ft.Text(message),
            bgcolor=colors["GREEN"],
        )
    )


# ==========================================
# CUSTOMER LOGIN PAGE
# ==========================================

class LoginPage:

    def __init__(self, page, switch_page, colors):

        self.page = page
        self.switch_page = switch_page
        self.colors = colors

    def build(self):

        c = self.colors

        email_field = create_field(
            c,
            "Email address",
            "Enter your email address"
        )

        password_field = create_field(
            c,
            "Password",
            "Enter your password",
            password=True
        )

        login_form = ft.Container(
            expand=3,
            bgcolor=c["CARD_BG"],
            padding=35,

            content=ft.Column(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                scroll=ft.ScrollMode.AUTO,

                controls=[

                    # TOP NAVIGATION
                    ft.Row(
                        alignment=ft.MainAxisAlignment.END,
                        controls=[

                            ft.Text(
                                "New to Drive Ease?",
                                size=10,
                                color=c["MUTED"],
                            ),

                            ft.TextButton(
                                "Create an account ↗",
                                on_click=lambda e:
                                    self.switch_page("signup"),

                                style=ft.ButtonStyle(
                                    color=c["GREEN"],
                                ),
                            ),
                        ],
                    ),

                    # LOGIN FORM
                    ft.Container(
                        width=400,

                        content=ft.Column(
                            spacing=13,
                            controls=[

                                ft.Text(
                                    "Welcome back.",
                                    size=29,
                                    weight=ft.FontWeight.BOLD,
                                    color=c["DARK"],
                                ),

                                ft.Text(
                                    "Sign in to find your next ride.",
                                    size=11,
                                    color=c["MUTED"],
                                ),

                                ft.Container(height=12),

                                email_field,

                                password_field,

                                # REMEMBER ME
                                ft.Row(
                                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                    controls=[

                                        ft.Checkbox(
                                            label="Remember me",
                                            value=True,
                                            active_color=c["GREEN"],
                                            label_style=ft.TextStyle(
                                                size=10,
                                                color=c["MUTED"],
                                            ),
                                        ),

                                        ft.TextButton(
                                            "Forgot password?",
                                            on_click=lambda e:
                                                show_message(
                                                    self.page,
                                                    c,
                                                    "Password recovery will be available soon."
                                                ),

                                            style=ft.ButtonStyle(
                                                color=c["GREEN"],
                                            ),
                                        ),
                                    ],
                                ),

                                ft.Container(height=5),

                                # LOGIN BUTTON
                                create_button(
                                    c,
                                    "Sign in  →",
                                    lambda e: show_message(
                                        self.page,
                                        c,
                                        "Customer login will be connected to the backend."
                                    ),
                                ),

                                ft.Container(height=8),

                                ft.Row(
                                    alignment=ft.MainAxisAlignment.CENTER,
                                    controls=[

                                        ft.Container(
                                            expand=True,
                                            height=1,
                                            bgcolor=c["BORDER"],
                                        ),

                                        ft.Text(
                                            "or",
                                            size=10,
                                            color=c["MUTED"],
                                        ),

                                        ft.Container(
                                            expand=True,
                                            height=1,
                                            bgcolor=c["BORDER"],
                                        ),
                                    ],
                                ),

                                ft.Text(
                                    "Create an account to start booking "
                                    "your preferred vehicle.",
                                    size=10,
                                    color=c["MUTED"],
                                    text_align=ft.TextAlign.CENTER,
                                ),
                            ],
                        ),
                    ),

                    ft.Text(
                        "Need assistance? Contact customer support.",
                        size=9,
                        color=c["MUTED"],
                    ),
                ],
            ),
        )

        return ft.Row(
            expand=True,
            spacing=0,
            controls=[
                branding_panel(c),
                login_form,
            ],
        )


# ==========================================
# CUSTOMER SIGN UP PAGE
# ==========================================

class SignupPage:

    def __init__(self, page, switch_page, colors):

        self.page = page
        self.switch_page = switch_page
        self.colors = colors

    def build(self):

        c = self.colors

        # CUSTOMER INFORMATION FIELDS
        first_name = create_field(
            c,
            "First name *",
            "Enter your first name"
        )

        last_name = create_field(
            c,
            "Last name *",
            "Enter your last name"
        )

        email = create_field(
            c,
            "Email address *",
            "Enter your email address"
        )

        phone = create_field(
            c,
            "Phone number *",
            "Enter your phone number"
        )

        password = create_field(
            c,
            "Password *",
            "Create a password",
            password=True
        )

        confirm_password = create_field(
            c,
            "Confirm password *",
            "Re-enter your password",
            password=True
        )

        signup_form = ft.Container(
            expand=3,
            bgcolor=c["CARD_BG"],
            padding=35,

            content=ft.Column(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                scroll=ft.ScrollMode.AUTO,

                controls=[

                    # TOP NAVIGATION
                    ft.Row(
                        alignment=ft.MainAxisAlignment.END,
                        controls=[

                            ft.Text(
                                "Already have an account?",
                                size=10,
                                color=c["MUTED"],
                            ),

                            ft.TextButton(
                                "Sign in ↗",
                                on_click=lambda e:
                                    self.switch_page("login"),

                                style=ft.ButtonStyle(
                                    color=c["GREEN"],
                                ),
                            ),
                        ],
                    ),

                    # SIGN UP FORM
                    ft.Container(
                        width=400,

                        content=ft.Column(
                            spacing=10,
                            controls=[

                                ft.Text(
                                    "Create your account.",
                                    size=26,
                                    weight=ft.FontWeight.BOLD,
                                    color=c["DARK"],
                                ),

                                ft.Text(
                                    "Join Drive Ease and book your next ride.",
                                    size=10,
                                    color=c["MUTED"],
                                ),

                                ft.Container(height=8),

                                # FIRST AND LAST NAME
                                ft.Row(
                                    spacing=10,
                                    controls=[
                                        ft.Container(
                                            expand=True,
                                            content=first_name,
                                        ),

                                        ft.Container(
                                            expand=True,
                                            content=last_name,
                                        ),
                                    ],
                                ),

                                email,

                                phone,

                                password,

                                confirm_password,

                                ft.Checkbox(
                                    label=(
                                        "I agree to the Terms of Service "
                                        "and Privacy Policy."
                                    ),
                                    value=False,
                                    active_color=c["GREEN"],
                                    label_style=ft.TextStyle(
                                        size=10,
                                        color=c["MUTED"],
                                    ),
                                ),

                                ft.Container(height=4),

                                # CREATE ACCOUNT BUTTON
                                create_button(
                                    c,
                                    "Create account  →",
                                    lambda e: show_message(
                                        self.page,
                                        c,
                                        "Customer registration will be connected to the backend."
                                    ),
                                ),

                                ft.Text(
                                    "Create your account and start "
                                    "exploring available vehicles.",
                                    size=9,
                                    color=c["MUTED"],
                                    text_align=ft.TextAlign.CENTER,
                                ),
                            ],
                        ),
                    ),

                    ft.Text(
                        "Need assistance? Contact customer support.",
                        size=9,
                        color=c["MUTED"],
                    ),
                ],
            ),
        )

        return ft.Row(
            expand=True,
            spacing=0,
            controls=[
                branding_panel(c),
                signup_form,
            ],
        )

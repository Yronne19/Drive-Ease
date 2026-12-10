import flet as ft


def main(page: ft.Page):
    page.title = "Drive Ease"
    page.padding = 24
    page.theme_mode = ft.ThemeMode.LIGHT
    page.window.width = 800
    page.window.height = 600
    page.window.resizable = False

    counter = 0
    name_field = ft.TextField(
        label="Name",
        hint_text="Enter your name",
        expand=True,
    )
    message = ft.Text(
        "Hello!",
        size=18,
        weight=ft.FontWeight.BOLD,
    )
    counter_text = ft.Text("Count: 0", size=16)

    def greet(_):
        name = name_field.value.strip()
        message.value = f"Hello, {name}!" if name else "Please enter your name."
        page.update()

    def increment(_):
        nonlocal counter
        counter += 1
        counter_text.value = f"Count: {counter}"
        page.update()

    def toggle_theme(_):
        page.theme_mode = (
            ft.ThemeMode.DARK
            if page.theme_mode == ft.ThemeMode.LIGHT
            else ft.ThemeMode.LIGHT
        )
        page.update()

    page.add(
        ft.Container(
            content=ft.Column(
                [
                    ft.Row(
                        [
                            ft.Text("Drive Ease Test UI", size=28, weight=ft.FontWeight.BOLD),
                            ft.IconButton(
                                icon=ft.Icons.BRIGHTNESS_6,
                                tooltip="Toggle theme",
                                on_click=toggle_theme,
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Divider(),
                    ft.Row(
                        [
                            name_field,
                            ft.ElevatedButton("Greet", icon=ft.Icons.WAVING_HAND, on_click=greet),
                        ],
                        vertical_alignment=ft.CrossAxisAlignment.END,
                    ),
                    message,
                    ft.Container(
                        content=ft.Row(
                            [
                                counter_text,
                                ft.ElevatedButton(
                                    "Increment",
                                    icon=ft.Icons.ADD,
                                    on_click=increment,
                                ),
                            ],
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        ),
                        padding=16,
                        border_radius=8,
                        bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                    ),
                ],
                spacing=20,
            ),
            expand=True,
        )
    )


if __name__ == "__main__":
    ft.app(target=main)

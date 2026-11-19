# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""A standalone application using the system-installed Aurora UI package."""
import argparse

import aurora_ui as ui


def create_app():
    app = ui.App(title="My application", width=1000, height=720)
    with app:
        with ui.Column(padding=32, gap=20, fill_width=True, fill_height=True):
            ui.Text("Your application", size=28, weight="bold")
            ui.Text("Built with Python and Aurora UI.", muted=True)
            with ui.Card(gap=14):
                name = ui.Input(placeholder="Your name", accessible_name="Your name")
                ui.Text().bind(
                    "text", name, "text",
                    transform=lambda value: f"Hello, {value.strip() or 'visitor'}!",
                )
                ui.Button("Show notification", fill_width=False,
                          on_click=lambda: app.notify("Ready to build your application.", kind="success"))
            ui.Spacer()
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--smoke-test", action="store_true", help="Build the interface and close automatically")
    args = parser.parse_args()
    app = create_app()
    if args.smoke_test:
        from PySide6.QtCore import QTimer
        app.build()
        QTimer.singleShot(200, app.close)
    return app.run()


if __name__ == "__main__":
    raise SystemExit(main())

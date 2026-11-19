# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Run: /usr/bin/python3 examples/commands.py. Open commands with Ctrl+K."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import aurora_ui as ui


def create_app():
    app = ui.App(title="Aurora • Commands", width=900, height=650)
    with app:
        palette = ui.CommandPalette(title="Choose an action")
        with ui.MenuBar():
            with ui.Menu("File"):
                ui.Action(
                    "Save note",
                    shortcut="Ctrl+S",
                    category="Notes",
                    keywords=["save", "write"],
                    description="Show the note in a notification",
                    on_trigger=lambda: app.notify(note.get("text") or "The note is empty."),
                )
            with ui.Menu("View"):
                ui.Action(
                    "Toggle theme",
                    shortcut="Ctrl+Shift+T",
                    category="Appearance",
                    on_trigger=lambda: app.set(theme="light" if app.get("theme") == "dark" else "dark"),
                )
        with ui.Column(padding=32, fill_height=True):
            ui.Text("Your commands, one search", size=26, weight="bold")
            ui.Text("Ctrl+K opens the palette. Search, choose with the arrows and run with Enter.", muted=True)
            note = ui.TextArea(placeholder="A note that stays when opening and closing search…", fill_height=True)
            ui.Button("Search commands · Ctrl+K", icon="search", on_click=palette.open)
        toggle = ui.Action(
            "Reduce motion",
            category="Accessibility",
            checkable=True,
            on_toggle=lambda value: app.set(reduced_motion=value),
        )
        toggle.bind("checked", app, "reduced_motion")
        ui.Action("Unavailable action", enabled=False, description="An example of a disabled action")
    return app


if __name__ == "__main__":
    raise SystemExit(create_app().run())

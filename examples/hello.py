# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import aurora_ui as ui

app = ui.App(title="Hello, Aurora", width=800, height=600)
with app:
    with ui.Column(padding=40, fill_height=True):
        ui.Text("An interface built in Python", size=28, weight="bold")
        name = ui.Input(placeholder="What is your name?")
        greeting = ui.Text("Welcome!", muted=True)
        ui.Button("Say hello", on_click=lambda: greeting.set(text=f"Hello, {name.get('text') or 'world'}!"))
        ui.Switch(text="Light theme", on_toggle=lambda checked: app.set(theme="light" if checked else "dark"))
        ui.Spacer()

if __name__ == "__main__":
    raise SystemExit(app.run())

# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Run: /usr/bin/python3 examples/columns.py. Table layout is saved on exit."""

from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
sys.path.insert(0, str(root / "src"))
import aurora_ui as ui
from examples.showcase import ColumnsDemo


def create_app(settings_path=None):
    app = ui.App(title="Aurora • Customizable columns", width=1000, height=720)
    with app:
        with ui.Column(padding=24, fill_width=True, fill_height=True):
            ColumnsDemo(name="columns_demo", fill_height=True)
    if settings_path is not None:
        app.use_settings(ui.Settings(settings_path))
    return app


if __name__ == "__main__":
    raise SystemExit(create_app(root / "artifacts/columns-settings.json").run())

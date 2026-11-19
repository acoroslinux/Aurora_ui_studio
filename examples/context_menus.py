# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Run: /usr/bin/python3 examples/context_menus.py. Right-click a card or use Shift+F10."""

from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
sys.path.insert(0, str(root / "src"))
import aurora_ui as ui
from examples.showcase import ContextMenusDemo


def create_app():
    app = ui.App(title="Aurora • Context menus", width=1000, height=740)
    with app:
        with ui.Column(padding=24, fill_width=True, fill_height=True):
            ContextMenusDemo(name="context_demo", fill_height=True)
    return app


if __name__ == "__main__":
    raise SystemExit(create_app().run())

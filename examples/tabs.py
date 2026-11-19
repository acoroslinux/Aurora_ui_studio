# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Run a workspace with dynamic document tabs: /usr/bin/python3 examples/tabs.py."""

from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
sys.path.insert(0, str(root / "src"))
import aurora_ui as ui
from examples.showcase import DocumentsDemo


def create_app():
    app = ui.App(title="Aurora • Dynamic tabs", width=1000, height=740)
    with app:
        with ui.Column(padding=28, fill_width=True, fill_height=True):
            DocumentsDemo(name="documents_demo", fill_height=True)
    return app


if __name__ == "__main__":
    raise SystemExit(create_app().run())

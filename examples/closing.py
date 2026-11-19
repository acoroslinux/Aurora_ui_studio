# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Edit a document, then use Ctrl+Q or close the native window."""

from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
sys.path.insert(0, str(root / "src"))
import aurora_ui as ui
from examples.showcase import DocumentsDemo


def create_app():
    app = ui.App(title="Aurora • Close confirmation", width=1000, height=760)
    with app:
        with ui.MenuBar():
            with ui.Menu("File"):
                ui.Action("Quit", shortcut="Ctrl+Q", on_trigger=app.close)
        with ui.Column(padding=24, fill_width=True, fill_height=True):
            DocumentsDemo(name="documents_demo", fill_height=True)
            ui.Button("Quit application · Ctrl+Q", variant="secondary", on_click=app.close)
    return app


if __name__ == "__main__":
    raise SystemExit(create_app().run())

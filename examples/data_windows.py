# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Small model/view app with a tree and a shared model in two windows."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import aurora_ui as ui


def create_app():
    app = ui.App(title="Aurora • Data and windows", width=1050, height=720)
    model = ui.TableModel(
        ["Name", "Quantity"],
        [["Keyboard", 12], ["Mouse", 28], ["Monitor", 6]],
        types=[str, int],
        validators={1: lambda value: "Negative quantity" if value < 0 else None},
        parent=app,
    )
    with app:
        with ui.Column(padding=24, fill_width=True, fill_height=True):
            ui.Text("One model, multiple views", size=26, weight="bold")
            ui.Button("Open another window", on_click=lambda: inspector.open())
            with ui.Split(fill_width=True, fill_height=True):
                with ui.Column(width=230):
                    ui.Tree(
                        nodes=[
                            {"id": "all", "text": "All", "data": ""},
                            {"id": "keyboard", "text": "Keyboards", "data": "Keyboard"},
                        ],
                        fill_height=True,
                        on_select=lambda node: table.filter(node["data"] if node else ""),
                    )
                with ui.Column(fill_width=True, fill_height=True):
                    table = ui.DataTable(
                        model=model, editable=True, multiple=True, fill_height=True, column_widths=[260, 140]
                    )
                    ui.Text("Double-click to edit. Use Ctrl/Shift for multiple selection.", muted=True)
        with ui.Window(title="Another view of the same model", width=620, height=460) as inspector:
            with ui.Column(padding=24, fill_width=True, fill_height=True):
                ui.Text("Data is shared", size=22, weight="bold")
                ui.DataTable(model=model, editable=True, fill_height=True, column_widths=[280, 180])
                ui.Button("Close", variant="secondary", on_click=inspector.close)
    return app


if __name__ == "__main__":
    raise SystemExit(create_app().run())

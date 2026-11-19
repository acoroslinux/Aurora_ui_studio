# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Consumer-side typing checks for the supported public surface."""

import aurora_ui as ui

app = ui.App(title="Typed application", text_scale=1.25)
with app:
    with ui.Column(fill_height=True):
        field = ui.Input(text="Hello", icon="search", clearable=True, on_input=lambda value: print(value.upper()))
        label = ui.Text("Ready", size=24)
        ui.Button("Save", on_click=lambda: label.set(text=field.get("text")))
        model = ui.TableModel(["Name", "Quantity"], [["Keyboard", 12]], types=[str, int], parent=app)
        table = ui.DataTable(model=model, editable=True, on_select=lambda row: print(row + 1))
        chart = ui.Chart(series=[{"name": "Stock", "values": [12, 20]}])
table.sort(1, descending=True)
chart.point(0, 0)

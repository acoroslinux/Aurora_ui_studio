# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""The type checker must reject these intentionally invalid API calls."""

import aurora_ui as ui

ui.Text("Wrong size", size="large")  # expected-type-error
ui.Button("Wrong handler", on_click=42)  # expected-type-error
ui.DataTable(model="not a Qt model")
ui.App(text_scale="large")  # expected-type-error

ui.Input(clearable="yes")  # expected-type-error

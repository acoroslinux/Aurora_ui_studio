# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Optimization must preserve source coordinates and custom Qt model semantics."""

from PySide6.QtCore import Qt
import aurora_ui as ui


def test_builtin_numeric_sort_filter_and_updates(qt):
    app = ui.App()
    model = ui.TableModel(
        ["Name", "Count", "Active"],
        [["ALPHA", 2, True], ["Beta", 10, False], ["Gamma", -1, True]],
        types=[str, int, bool],
        parent=app,
    )
    with app:
        with ui.Column():
            table = ui.DataTable(model=model, editable=True)
    try:
        table.sort(1)
        assert [table.qt_model.mapToSource(table.qt_model.index(i, 0)).row() for i in range(3)] == [2, 0, 1]
        table.filter("alpha")
        assert table.qt_model.rowCount() == 1
        assert table.qt_model.mapToSource(table.qt_model.index(0, 0)).row() == 0
        table.filter("false")
        assert table.qt_model.rowCount() == 1
        table.clear_filters()
        table.edit(1, 1, -5)
        assert table.qt_model.mapToSource(table.qt_model.index(0, 0)).row() == 1
        table.set_filters([{"column": 2, "operator": "equals", "value": True}])
        assert table.qt_model.rowCount() == 2
    finally:
        app.dispose()


def test_subclass_data_override_is_not_bypassed(qt):
    class DisplayModel(ui.TableModel):
        def data(self, index, role=Qt.ItemDataRole.DisplayRole):
            value = super().data(index, role)
            if index.isValid() and index.column() == 0 and role == Qt.ItemDataRole.DisplayRole:
                return "Display " + str(value)
            if index.isValid() and index.column() == 1 and role == Qt.ItemDataRole.DisplayRole:
                return -value
            return value

    app = ui.App()
    model = DisplayModel(["Name", "Count"], [["Alpha", 2], ["Beta", 10]], types=[str, int], parent=app)
    with app:
        with ui.Column():
            table = ui.DataTable(model=model)
    try:
        table.filter("Display Alpha")
        assert table.qt_model.rowCount() == 1
        table.filter("")
        table.sort(1)
        assert table.qt_model.mapToSource(table.qt_model.index(0, 0)).row() == 1
    finally:
        app.dispose()

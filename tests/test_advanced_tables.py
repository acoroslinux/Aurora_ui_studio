# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Typed cells and compound filters use source coordinates after sorting/moving."""

import pytest
from PySide6.QtCore import QObject, Qt
import aurora_ui as ui
from tests.test_data_windows import messages as messages
from tests.test_columns import pump


def live_item(root, name):
    import shiboken6

    if not shiboken6.isValid(root) or root.property("auroraPooled"):
        return None
    if root.objectName() == name:
        return root
    for child in root.childItems():
        match = live_item(child, name)
        if match is not None:
            return match
    return None


@pytest.fixture
def scene(qt, tmp_path, messages):
    icon = tmp_path / "product.svg"
    icon.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24"><rect width="24" height="24" fill="#8b7cf8"/></svg>'
    )
    app = ui.App()
    history = ui.UndoStack(parent=app)
    model = ui.TableModel(
        ["Name", "Active", "Status", "Progress", "Image", "Action", "Date"],
        [
            ["Zeta", True, "Ready", 75, str(icon), "z", "2026-11-18"],
            ["Alfa", False, "In progress", 25, str(icon), "a", "2026-10-01"],
            ["Beta", True, "Ready", 50, "", "b", "invalid"],
        ],
        types=[str, bool, str, int, str, str, str],
        validators={3: lambda v: "Range" if not 0 <= v <= 100 else None},
        undo_stack=history,
        parent=app,
    )
    with app:
        with ui.Column(fill_height=True):
            table = ui.DataTable(
                model=model,
                editable=True,
                fill_height=True,
                column_widths=[150, 90, 150, 130, 100, 100, 140],
                column_cells=[
                    ui.Cell.text(),
                    ui.Cell.checkbox(),
                    ui.Cell.select(["Ready", "In progress"]),
                    ui.Cell.progress(),
                    ui.Cell.image(),
                    ui.Cell.button("Details"),
                    ui.Cell.text(),
                ],
            )
    app.build()
    pump()
    yield app, model, table, history
    app.dispose()


def test_native_specialized_controls_edit_and_undo_on_sorted_source(scene):
    app, model, table, history = scene
    table.sort(0)
    table.move_column(1, 0)
    pump()
    checkbox = live_item(table.native, "data_checkbox_0_1")
    assert not checkbox.property("checked")
    checkbox.setProperty("checked", True)
    checkbox.toggled.emit()
    assert model.row(1)[1] is True and history.can_undo
    history.undo()
    pump()
    assert not checkbox.property("checked") and model.row(1)[1] is False
    selector = live_item(table.native, "data_select_0_2")
    selector.setProperty("currentIndex", 0)
    selector.activated.emit(0)
    assert model.row(1)[2] == "Ready"
    history.undo()
    assert model.row(1)[2] == "In progress"
    assert not table.editProxy(0, 2, "Unknown")
    assert not table.qt_model.flags(table.qt_model.index(0, 1)) & Qt.ItemFlag.ItemIsEditable
    table.set(editable=False)
    assert not table.editProxy(0, 1, True)


def test_button_context_and_readonly_cells_survive_column_changes(scene):
    app, model, table, history = scene
    actions = []
    table.on("cell_action", actions.append)
    table.sort(0)
    table.set(column_order=[5, 4, 3, 2, 1, 0, 6], hidden_columns=[4])
    pump()
    button = live_item(table.native, "data_button_0_5")
    button.clicked.emit()
    assert actions == [{"row": 1, "column": 5, "value": "a", "row_data": model.row(1)}]
    assert live_item(table.native, "data_progress_0_3").property("value") == 25
    view = table.native.findChild(QObject, "aurora_data_table")
    assert view.columnWidth(table._native_order.index(4)) <= 0
    assert not history.can_undo
    with pytest.raises(ValueError):
        table.activate_cell(0, 0)
    table.set_column_cell(3, ui.Cell.text())
    assert table.qt_model.flags(table.qt_model.index(0, 3)) & Qt.ItemFlag.ItemIsEditable
    assert not table.edit(0, 3, 150) and model.row(0)[3] == 75


def test_compound_filters_all_any_dates_and_search(scene):
    app, model, table, history = scene
    table.set_filters(
        [{"column": 1, "operator": "equals", "value": True}, {"column": 3, "operator": "between", "value": [60, 90]}]
    )
    assert table.qt_model.rowCount() == 1 and table.qt_model.index(0, 0).data() == "Zeta"
    table.set_filters(
        [{"column": 0, "operator": "starts_with", "value": "a"}, {"column": 3, "operator": "gte", "value": 70}],
        mode="any",
    )
    assert table.qt_model.rowCount() == 2
    table.filter("ready")
    assert table.qt_model.rowCount() == 1
    table.clear_filters()
    table.set_filters([{"column": 6, "operator": "date_between", "value": ["2026-11-01", "2026-11-30"]}])
    assert table.qt_model.rowCount() == 1
    table.set_filters([{"column": 4, "operator": "is_empty"}])
    assert table.qt_model.index(0, 0).data() == "Beta"
    table.set_filters([{"column": 2, "operator": "in", "value": ["IN PROGRESS"]}])
    assert table.qt_model.rowCount() == 1
    table.set_filters([{"column": 2, "operator": "equals", "value": "ready", "case_sensitive": True}])
    assert table.qt_model.rowCount() == 0
    table.clear_filters()
    assert table.qt_model.rowCount() == 3


def test_filters_follow_live_edits_and_visible_export(scene, tmp_path):
    app, model, table, history = scene
    table.set_filters([{"column": 3, "operator": "gt", "value": 50}])
    table.hide_column(3)
    assert table.qt_model.rowCount() == 1
    table.edit(1, 3, 90)
    assert table.qt_model.rowCount() == 2
    history.undo()
    assert table.qt_model.rowCount() == 1
    table.export_csv(tmp_path / "filter.csv", filtered=True, visible_only=True)
    text = (tmp_path / "filter.csv").read_text()
    assert "Zeta" in text and "Alfa" not in text and "Progress" not in text


@pytest.mark.parametrize(
    "props",
    [
        {"column_cells": [ui.Cell.text()]},
        {"column_cells": [{"type": "unknown"}] * 7},
        {"column_filters": [{"column": 99, "operator": "equals", "value": 1}]},
        {"column_filters": [{"column": 3, "operator": "between", "value": [10, 2]}]},
        {"column_filters": [{"column": 6, "operator": "date_between", "value": ["yesterday", "today"]}]},
        {"column_filters": [{"column": 0, "operator": "contains", "value": 3}]},
        {"filter_mode": "invalid"},
    ],
)
def test_invalid_filter_or_cell_configuration_is_atomic(scene, props):
    app, model, table, history = scene
    before = table.state
    with pytest.raises((TypeError, ValueError)):
        table.set(**props)
    assert table.state == before

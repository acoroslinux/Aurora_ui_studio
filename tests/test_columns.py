# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Column layout preserves source coordinates, selection and stored preferences."""

import csv
import pytest

pytest.importorskip("PySide6")
from PySide6.QtCore import QObject, QEventLoop, QTimer, Qt, qInstallMessageHandler
from tests.test_data_windows import visual, commit_text
import aurora_ui as ui


def pump(ms=40):
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


@pytest.fixture
def scene(qt):
    logs = []
    previous = qInstallMessageHandler(lambda kind, context, text: logs.append(text))
    app = ui.App(reduced_motion=True)
    model = ui.TableModel(
        ["Name", "Quantity", "Active"], [["Zeta", 2, True], ["Alfa", 10, False]], types=[str, int, bool], parent=app
    )
    with app:
        with ui.Column(fill_height=True):
            table = ui.DataTable(
                name="records",
                model=model,
                editable=True,
                multiple=True,
                column_widths=[220, 140, 110],
                fill_height=True,
            )
    app.build()
    pump()
    yield app, model, table, table.native.findChild(QObject, "aurora_data_table")
    app.dispose()
    qInstallMessageHandler(previous)
    assert not [
        m for m in logs if "qrc:/aurora/" in m or "ReferenceError" in m or "TypeError" in m or "Error incubating" in m
    ]


def test_reorder_keeps_source_columns_selection_and_native_delegates(scene):
    app, model, table, view = scene
    table.select_rows([1])
    original_view = view
    table.move_column(2, 0)
    pump()
    assert table.column_order == [2, 0, 1] and table._native_order == [2, 0, 1]
    assert [view.columnAtIndex(table.qt_model.index(0, c)) for c in range(3)] == [1, 2, 0]
    assert table.get("selected_rows") == [1] and table.get("index") == 1
    assert table.native.findChild(QObject, "aurora_data_table") is original_view
    assert visual(view, "data_cell_0_0").property("display") == "Zeta"
    assert [table.column_width(c) for c in range(3)] == [220, 140, 110]
    assert model.columns == ["Name", "Quantity", "Active"]


def test_hide_show_all_and_width_restore(scene):
    app, model, table, view = scene
    table.move_column(2, 0)
    table.hide_column(0)
    pump()
    assert table.visible_columns == [2, 1]
    assert view.columnWidth(1) <= 0
    assert table.column_width(0) == 220
    table.set(hidden_columns=[0, 1, 2])
    pump()
    assert table.visible_columns == []
    table.set(hidden_columns=[])
    pump()
    assert [view.columnWidth(c) for c in range(3)] == [110, 220, 140]
    view.setColumnWidth(0, 180)
    table.resize_column(0, 260)
    assert table.column_width(2) == 180 and table.column_width(0) == 260


def test_native_move_coalesces_signals_and_updates_effective_order_immediately(scene):
    app, model, table, view = scene
    moves = []
    table.on("column_move", moves.append)
    view.setColumnWidth(0, 275)
    view.moveColumn(0, 2)
    assert table.column_order == [1, 2, 0]
    pump()
    assert table.get("column_order") == [1, 2, 0]
    assert table.column_width(0) == 275
    assert moves == [{"order": [1, 2, 0], "visible_columns": [1, 2, 0]}]
    table.move_column(0, 0)
    pump()
    assert len(moves) == 1
    view.moveColumn(0, 2)
    # An explicit order wins over a native publication queued in this turn.
    table.set(column_order=[2, 0, 1])
    pump()
    assert table.column_order == [2, 0, 1] and table._native_order == [2, 0, 1]
    assert len(moves) == 1


def test_empty_model_and_filter_defer_moves_until_rows_arrive(scene):
    app, model, table, view = scene
    model.set_rows([])
    pump()
    assert not table.native.findChild(QObject, "aurora_data_header").property("movableColumns")
    table.set(column_order=[2, 1, 0], hidden_columns=[0])
    pump()
    assert table.column_order == [2, 1, 0]
    model.append_rows([["New", 3, True]])
    pump()
    assert table._native_order == [2, 1, 0]
    table.filter("No match")
    pump()
    table.move_column(2, 2)
    pump()
    table.filter("")
    pump()
    assert table._native_order == [1, 0, 2]


def test_native_editor_and_sort_stay_on_original_model_columns(scene):
    app, model, table, view = scene
    table.move_column(1, 0)
    table.hide_column(2)
    pump()
    table.sort(1)
    view.edit(table.qt_model.index(0, 1))
    pump()
    editor = visual(table.native, "data_editor")
    assert editor is not None
    commit_text(app.native, editor, "12")
    assert model.row(0) == ["Zeta", 12, True]
    assert model.row(1) == ["Alfa", 10, False]
    assert table.get("sort_column") == 1


def test_visible_csv_uses_layout_while_default_keeps_source_schema(scene, tmp_path):
    app, model, table, view = scene
    table.set(column_order=[2, 0, 1], hidden_columns=[0])
    table.sort(1, descending=True)
    path = tmp_path / "view.csv"
    table.export_csv(path, filtered=True, visible_only=True)
    with path.open(encoding="utf-8", newline="") as stream:
        assert list(csv.reader(stream)) == [["Active", "Quantity"], ["False", "10"], ["True", "2"]]
    table.export_csv(path)
    with path.open(encoding="utf-8", newline="") as stream:
        assert next(csv.reader(stream)) == model.columns
    original = path.read_bytes()
    table.set(hidden_columns=[0, 1, 2])
    with pytest.raises(ValueError):
        table.export_csv(path, visible_only=True)
    assert path.read_bytes() == original


def test_persistence_captures_logical_widths_order_and_hidden_and_reads_old_snapshots(scene, tmp_path):
    app, model, table, view = scene
    settings = ui.Settings(tmp_path / "layout.json")
    table.set(column_order=[2, 0, 1], hidden_columns=[1])
    table.resize_column(2, 170)
    pump()
    snapshot = app.save_state(settings)
    saved = snapshot["tables"]["main"]["records"]
    assert saved == {"columns": model.columns, "widths": [220, 140, 170], "order": [2, 0, 1], "hidden": [1]}
    table.set(column_order=[], hidden_columns=[], column_widths=[])
    app.restore_state(settings)
    pump()
    assert table.column_order == [2, 0, 1] and table.get("hidden_columns") == [1]
    assert table.column_width(2) == 170
    del saved["order"], saved["hidden"]
    settings.set("ui", snapshot)
    app.restore_state(settings)
    pump()
    assert table.column_order == [0, 1, 2] and not table.get("hidden_columns")


def test_invalid_layout_and_preferences_are_atomic(scene, tmp_path):
    from aurora_ui.settings import SettingsError

    app, model, table, view = scene
    for props in (
        {"column_order": [1, 1, 0]},
        {"column_order": [1, 0]},
        {"hidden_columns": [3]},
        {"hidden_columns": [True]},
        {"hidden_columns": [1, 1]},
        {"movable_columns": 1},
    ):
        with pytest.raises((TypeError, ValueError)):
            table.set(**props)
    assert table.column_order == [0, 1, 2] and table.visible_columns == [0, 1, 2]
    settings = ui.Settings(tmp_path / "bad.json")
    snapshot = app.save_state(settings)
    snapshot["appearance"]["theme"] = "light"
    snapshot["tables"]["main"]["records"]["order"] = [0, 0, 2]
    settings.set("ui", snapshot)
    with pytest.raises(SettingsError):
        app.restore_state(settings)
    assert app.get("theme") == "dark" and table.column_order == [0, 1, 2]


def test_native_header_reorder_and_click_sort_use_original_column_indices(scene):
    from PySide6.QtCore import QCoreApplication, QEvent, QPointF
    from PySide6.QtGui import QMouseEvent

    app, model, table, view = scene
    header = table.native.findChild(QObject, "aurora_data_header")
    assert header.property("movableColumns")
    # The header's native drag uses an OS QDrag loop, unavailable offscreen.
    # Exercise its section move operation and dispatch a real sorting click.
    header.moveColumn(0, 2)
    pump()

    def send(kind, point, button, buttons):
        QCoreApplication.sendEvent(
            app.native,
            QMouseEvent(
                kind,
                point,
                QPointF(app.native.mapToGlobal(point.toPoint())),
                button,
                buttons,
                Qt.KeyboardModifier.NoModifier,
            ),
        )

    assert table.column_order == [1, 2, 0]
    assert table.get("sort_column") == -1
    cell = visual(header, "data_header_2")
    point = cell.mapToScene(QPointF(cell.width() / 2, 22))
    send(QEvent.Type.MouseButtonPress, point, Qt.MouseButton.LeftButton, Qt.MouseButton.LeftButton)
    send(QEvent.Type.MouseButtonRelease, point, Qt.MouseButton.LeftButton, Qt.MouseButton.NoButton)
    pump()
    assert table.get("sort_column") == 2


def test_shared_model_views_have_independent_column_layout_and_paging_defers_initial_order(scene):
    app, model, table, view = scene
    with ui.Window(parent=app) as window:
        with ui.Column(fill_height=True):
            second = ui.DataTable(model=model, fill_height=True)
    window.open()
    table.move_column(2, 0)
    table.hide_column(1)
    pump()
    assert second.column_order == [0, 1, 2] and second.visible_columns == [0, 1, 2]
    paged = ui.PagedTableModel(
        ["A", "B", "C"], lambda request: ui.PageResult([[1, 2, 3]], total=1), app=app, auto_fetch=False
    )
    with ui.Column(parent=window.children[0], fill_height=True):
        third = ui.DataTable(model=paged, column_order=[2, 0, 1], hidden_columns=[1], fill_height=True)
    app.flush()
    paged.load_more()
    pump(100)
    assert third._native_order == [2, 0, 1] and third.visible_columns == [2, 0]
    window.remove()
    pump()


def test_column_count_change_resets_incompatible_layout_without_affecting_model_rows(scene):
    from PySide6.QtCore import QModelIndex

    app, model, table, view = scene
    table.set(column_order=[2, 0, 1], hidden_columns=[1])
    model.beginInsertColumns(QModelIndex(), 3, 3)
    model.columns.append("New")
    model.types.append(str)
    for row in model._rows:
        row.append("value")
    model.endInsertColumns()
    pump()
    assert table.column_order == [0, 1, 2, 3] and not table.get("hidden_columns")
    assert table._native_order == [0, 1, 2, 3]
    assert model.row(0) == ["Zeta", 2, True, "value"]


def test_columns_demo_menu_export_and_persistent_restart(qt, tmp_path):
    from examples.columns import create_app

    path = tmp_path / "preferences.json"
    app = create_app(path)
    try:
        app.build()
        pump()
        demo = next(node for node in app.walk() if node.get("name") == "columns_demo")
        demo.column_picker.set(index=5)
        demo.move_selected(-1)
        demo.actions[2].trigger()
        assert demo.table.visible_columns == [0, 1, 3, 5, 4]
        assert not demo.actions[2].get("checked")
        demo.search.set(text="Lamp")
        demo.table.filter("Lamp")
        csv_path = tmp_path / "view.csv"
        demo.export_visible([str(csv_path)])
        with csv_path.open(encoding="utf-8", newline="") as stream:
            rows = list(csv.reader(stream))
        assert rows[0] == ["Reference", "Product", "Stock", "Status", "Price"]
        assert all("Lamp" in row[1] for row in rows[1:]) and len(rows) == 11
        app.close()
        pump()
    finally:
        app.dispose()
    restored = create_app(path)
    try:
        restored.build()
        pump()
        demo = next(node for node in restored.walk() if node.get("name") == "columns_demo")
        assert demo.table.column_order == [0, 1, 2, 3, 5, 4]
        assert demo.table.visible_columns == [0, 1, 3, 5, 4]
        assert not demo.actions[2].get("checked")
        demo.reset_columns()
        assert demo.table.visible_columns == list(range(6))
        assert all(action.get("checked") for action in demo.actions)
    finally:
        restored.dispose()

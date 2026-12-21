# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Native item models, scalable views and secondary-window lifetime."""

import csv
import pytest

pytest.importorskip("PySide6")
from PySide6.QtCore import QObject, QEventLoop, QTimer, Qt, QPersistentModelIndex, qInstallMessageHandler
import shiboken6
import aurora_ui as ui


def pump(ms=50):
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


def visual(root, name):
    if root.objectName() == name:
        return root
    for child in root.childItems():
        found = visual(child, name)
        if found is not None:
            return found
    return None


@pytest.fixture
def messages():
    logs = []
    previous = qInstallMessageHandler(lambda kind, context, text: logs.append(text))
    yield logs
    qInstallMessageHandler(previous)
    assert not [
        m
        for m in logs
        if "qrc:/aurora/" in m or "Error incubating" in m or "failed loading" in m or "ReferenceError" in m
    ]


def test_table_model_typed_validation_and_atomic_updates(qt, tmp_path):
    model = ui.TableModel(
        ["Name", "Quantity", "Active"],
        [["A", 2, True]],
        types=[str, int, bool],
        validators={1: lambda value: "Negative" if value < 0 else None},
    )
    index = model.index(0, 1)
    assert model.setData(index, "15")
    assert model.row(0) == ["A", 15, True]
    assert not model.setData(index, "invalid")
    assert not model.setData(index, -1)
    assert model.last_error == "Negative"
    assert model.row(0)[1] == 15
    assert not model.setData(index, 1.5)
    with pytest.raises(ValueError):
        model.append_rows([["B", 3, False], ["C", -2, True]])
    assert model.rowCount() == 1
    model.append_rows([["B", "4", "false"]])
    assert model.row(1) == ["B", 4, False]
    persistent = QPersistentModelIndex(model.index(1, 0))
    model.remove_rows(0)
    assert persistent.row() == 0 and persistent.data() == "B"
    path = tmp_path / "dados.csv"
    model.export_csv(path)
    model.load_csv(path)
    assert model.rows == [["B", 4, False]]
    path.write_text("Name,Quantity,Active\nC,abc,true\n", encoding="utf-8")
    with pytest.raises(ValueError):
        model.load_csv(path)
    assert model.row(0) == ["B", 4, False]


def test_data_table_sort_filter_selection_resize_and_edit(qt, messages, tmp_path):
    edits = []
    model = ui.TableModel(["Name", "Quantity"], [["Zeta", 2], ["Alfa", 10], ["Beta", 1]], types=[str, int])
    app = ui.App()
    with app:
        with ui.Column(fill_height=True):
            table = ui.DataTable(model=model, editable=True, multiple=True, fill_height=True, on_edit=edits.append)
    try:
        app.build()
        pump()
        table.sort(1)
        assert [table.qt_model.data(table.qt_model.index(r, 1)) for r in range(3)] == [1, 2, 10]
        table.select_rows([0, 2])
        assert table.get("selected_rows") == [0, 2]
        assert table.get("index") == 2
        table.resize_column(0, 260)
        view = table.native.findChild(QObject, "aurora_data_table")
        assert view.columnWidth(0) == 260
        assert table.edit(0, 1, "8")
        assert edits[-1] == {"row": 0, "column": 1, "value": 8}
        assert not table.edit(0, 1, "erro")
        assert table.get("error")
        assert model.row(0)[1] == 8
        table.filter("Alfa")
        assert table.qt_model.rowCount() == 1
        table.select_rows([1])
        assert table.get("selected_rows") == [1]
        path = tmp_path / "vista.csv"
        table.export_csv(path, filtered=True)
        with path.open(newline="", encoding="utf-8") as stream:
            assert list(csv.reader(stream)) == [["Name", "Quantity"], ["Alfa", "10"]]
        table.filter("")
        table.select_rows([0, 1])
        table.set(multiple=False)
        assert len(table.get("selected_rows")) == 1
        model.append_rows([["New", 7]])
        assert table.qt_model.rowCount() == 4
        model.remove_rows(0)
        pump()
        assert table.qt_model.rowCount() == 3
    finally:
        app.close()
        app.dispose()


def test_data_table_virtualizes_rows_and_columns(qt, messages):
    model = ui.TableModel([f"Column {c}" for c in range(12)], [[r * 12 + c for c in range(12)] for r in range(10_000)])
    app = ui.App(width=900, height=650)
    with app:
        with ui.Column(fill_height=True):
            table = ui.DataTable(model=model, fill_height=True)
    try:
        app.build()
        pump()
        view = table.native.findChild(QObject, "aurora_data_table")
        assert view.property("rows") == 10_000

        def count_cells(item):
            return int(item.objectName().startswith("data_cell_")) + sum(
                count_cells(child) for child in item.childItems()
            )

        assert 0 < count_cells(view) < 300
        assert "rows" not in table.state
    finally:
        app.close()
        app.dispose()


def test_tree_model_ids_and_atomic_mutations(qt):
    model = ui.TreeModel([{"id": "root", "text": "Root", "children": [{"id": "a", "text": "Alfa"}]}])
    root = model.index_for_id("root")
    child = model.index_for_id("a")
    assert model.parent(child) == root
    assert not model.parent(root).isValid()
    assert model.rowCount(root) == 1
    with pytest.raises(ValueError):
        model.append({"id": "x", "text": "X", "children": [{"id": "a", "text": "Duplicate"}]})
    assert model.rowCount() == 1
    model.append({"id": "b", "text": "Beta", "data": {"status": "ativo"}}, parent_id="root")
    persistent = QPersistentModelIndex(model.index_for_id("b"))
    model.remove("a")
    assert persistent.row() == 0 and persistent.data() == "Beta"
    assert model.rename("b", "Renamed")
    assert not model.rename("b", "")
    model.remove("root")
    assert model.rowCount() == 0
    with pytest.raises(KeyError):
        model.index_for_id("b")


def test_tree_model_named_columns_and_per_cell_edits(qt):
    model = ui.TreeModel(
        [
            {
                "id": "root",
                "text": "Projects",
                "children": [{"id": "app", "values": ["Aurora", "Ready", "1.0"]}],
            }
        ],
        columns=["Name", "Status", "Version"],
    )
    assert model.columns == ("Name", "Status", "Version")
    assert model.columnCount() == 3
    assert [model.headerData(i, Qt.Orientation.Horizontal) for i in range(3)] == ["Name", "Status", "Version"]
    index = model.index_for_id("app")
    assert [model.data(model.index(index.row(), column, model.parent(index))) for column in range(3)] == [
        "Aurora",
        "Ready",
        "1.0",
    ]
    assert model.node("app") == {"id": "app", "text": "Aurora", "data": None, "values": ["Aurora", "Ready", "1.0"]}
    assert model.setData(model.index(index.row(), 1, model.parent(index)), "Released")
    assert model.node("app")["values"] == ["Aurora", "Released", "1.0"]
    assert model.rename("app", "Aurora UI")
    assert model.node("app")["text"] == "Aurora UI"
    assert not model.rename("app", "")
    with pytest.raises(ValueError, match="one value for each tree column"):
        model.append({"id": "invalid", "values": ["Too few"]})
    assert model.rowCount(model.index_for_id("root")) == 1
    with pytest.raises(ValueError, match="unique"):
        ui.TreeModel(columns=["Name", "Name"])


def test_tree_metadata_columns_convert_types_validate_and_fail_atomically(qt):
    model = ui.TreeModel(
        [{"id": "project", "values": ["Aurora", 4, 0.75, True]}],
        columns=["Name", "Issues", "Health", "Active"],
        types=[str, int, float, bool],
        validators={1: lambda count: "Use a nonnegative count" if count < 0 else None},
    )
    assert model.node("project")["values"] == ["Aurora", 4, 0.75, True]
    assert model.data(model.index(0, 1)) == 4
    assert model.setData(model.index(0, 1), "7")
    assert model.node("project")["values"][1] == 7
    failures = []
    model.validationFailed.connect(failures.append)
    assert not model.setData(model.index(0, 1), "-1")
    assert failures[-1] == "Use a nonnegative count"
    assert not model.setData(model.index(0, 2), "not-a-number")
    assert model.node("project")["values"] == ["Aurora", 7, 0.75, True]
    with pytest.raises(ValueError, match="Use a nonnegative count"):
        model.append({"id": "invalid", "values": ["Invalid", -2, 0.5, False]})
    with pytest.raises(ValueError):
        model.set_nodes([{"id": "replacement", "values": ["Invalid", -2, 0.5, False]}])
    assert model.node("project")["values"] == ["Aurora", 7, 0.75, True]
    model.append({"id": "new", "values": ["New", "2", "0.5", "false"]})
    assert model.node("new")["values"] == ["New", 2, 0.5, False]


def test_tree_renders_multiple_columns_and_header(qt, messages):
    app = ui.App()
    with app:
        with ui.Column(fill_width=True, fill_height=True):
            tree = ui.Tree(
                columns=["Name", "Status"],
                nodes=[
                    {
                        "id": "root",
                        "values": ["Projects", "Active"],
                        "children": [
                            {"id": "app", "values": ["Aurora UI", "Ready"]},
                        ],
                    }
                ],
                fill_width=True,
                fill_height=True,
            )
    try:
        app.build()
        pump()
        view = tree.native.findChild(QObject, "aurora_tree_view")
        header = tree.native.findChild(QObject, "aurora_tree_header")
        assert view.property("columns") == 2
        assert header is not None
        assert tree.column_count == 2
    finally:
        app.close()
        app.dispose()


def test_tree_expand_selection_and_edit(qt, messages):
    seen = []
    app = ui.App()
    with app:
        with ui.Column(fill_height=True):
            tree = ui.Tree(
                nodes=[
                    {
                        "id": "root",
                        "text": "Projects",
                        "children": [{"id": "child", "text": "Application", "data": {"id": 42}}],
                    }
                ],
                fill_height=True,
                editable=True,
                on_select=seen.append,
            )
    try:
        app.build()
        pump()
        view = tree.native.findChild(QObject, "aurora_tree_view")
        assert view.property("rows") == 1
        tree.expand("root")
        pump()
        assert view.property("rows") == 2
        tree.select("child")
        assert tree.get("selected_id") == "child"
        assert seen[-1] == {"id": "child", "text": "Application", "data": {"id": 42}}
        tree.model.append({"id": "new", "text": "Other"}, parent_id="root")
        pump()
        assert tree.get("selected_id") == "child"
        assert view.property("rows") == 3
        tree.collapse_all()
        pump()
        assert view.property("rows") == 1
        tree.expand_all()
        pump()
        assert view.property("rows") == 3
        assert tree.model.rename("child", "New name")
        tree.model.remove("child")
        pump()
        assert tree.get("selected_id") != "child"
    finally:
        app.close()
        app.dispose()


def test_secondary_windows_share_state_theme_and_keep_fields(qt, messages):
    closed = []
    app = ui.App()
    with app:
        with ui.Column(fill_height=True):
            field = ui.Input(text="Original")
        with ui.Window(title="Details", on_close=lambda: closed.append(True)) as window:
            with ui.Column(fill_height=True, padding=20) as layout:
                label = ui.Text().bind("text", field, "text")
                notes = ui.Input(text="Save")
    try:
        app.build()
        assert not window.native.isVisible()
        window.open()
        pump()
        assert window.native.isVisible()
        field.set(text="Shared")
        assert label.native.property("text") == "Shared"
        app.set(theme="light")
        assert window.native.property("color").name() == "#f2f4f9"
        native = notes.native
        window.close()
        assert closed == [True]
        assert not window.get("opened")
        window.open()
        assert notes.native is native and notes.get("text") == "Save"
        with layout:
            added = ui.Text("Dynamic content in the window")
        app.flush()
        assert added.native is not None
        app.close()
        assert not window.native.isVisible()
    finally:
        app.dispose()
    assert not shiboken6.isValid(native)


def test_runtime_windows_and_removal(qt, messages, monkeypatch):
    import sys

    failures = []
    monkeypatch.setattr(sys, "excepthook", lambda *error: failures.append(error))
    app = ui.App()
    model = ui.TableModel(["Value"], [[1]], parent=app)
    with app:
        ui.Column()
    try:
        app.build()
        with ui.Window(parent=app, title="Running") as window:
            with ui.Column():
                label = ui.Text("New window")
                ui.DataTable(model=model)
        window.open()
        assert window.native.isVisible()
        assert label.native.property("text") == "New window"
        window.remove()
        model.setData(model.index(0, 0), 2)
        pump()
        model.setData(model.index(0, 0), 3)
        assert not failures
        assert not app.windows
        with pytest.raises(RuntimeError):
            window.open()
    finally:
        app.close()
        app.dispose()


def commit_text(window, editor, text):
    from PySide6.QtCore import QCoreApplication, QEvent
    from PySide6.QtGui import QKeyEvent

    editor.forceActiveFocus()
    editor.setProperty("text", text)
    for kind in (QEvent.Type.KeyPress, QEvent.Type.KeyRelease):
        QCoreApplication.sendEvent(window, QKeyEvent(kind, Qt.Key.Key_Return, Qt.KeyboardModifier.NoModifier, "\r"))
    pump()


def test_qml_editors_commit_and_reject_values(qt, messages):
    model = ui.TableModel(
        ["Name", "Stock"], [["A", 3]], types=[str, int], validators={1: lambda v: "Negative" if v < 0 else None}
    )
    app = ui.App()
    with app:
        with ui.Row(fill_width=True, fill_height=True):
            table = ui.DataTable(model=model, editable=True, fill_height=True)
            tree = ui.Tree(nodes=[{"id": "a", "text": "Original"}], editable=True, fill_height=True)
    try:
        app.build()
        pump()
        view = table.native.findChild(QObject, "aurora_data_table")
        view.edit(table.qt_model.index(0, 1))
        pump()
        editor = visual(table.native, "data_editor")
        assert editor is not None
        commit_text(app.native, editor, "12")
        assert model.row(0)[1] == 12
        view.edit(table.qt_model.index(0, 1))
        pump()
        commit_text(app.native, visual(table.native, "data_editor"), "-1")
        assert model.row(0)[1] == 12
        assert table.get("error") == "Negative"
        tree_view = tree.native.findChild(QObject, "aurora_tree_view")
        tree_view.edit(tree.model.index_for_id("a"))
        pump()
        commit_text(app.native, visual(tree.native, "tree_editor"), "Renamed")
        assert tree.model.node("a")["text"] == "Renamed"
    finally:
        app.close()
        app.dispose()


def test_selection_after_removing_last_row_and_shared_window_model(qt, messages):
    model = ui.TableModel(["Name", "Value"], [["A", 1], ["B", 2]], types=[str, int])
    app = ui.App()
    with app:
        with ui.Column():
            table = ui.DataTable(model=model)
        with ui.Window():
            with ui.Column():
                second = ui.DataTable(model=model)
    try:
        app.build()
        table.select_rows([1])
        model.remove_rows(1)
        pump()
        assert table.get("index") < 1
        assert not table.get("selected_rows")
        model.setData(model.index(0, 1), 15)
        assert second.qt_model.data(second.qt_model.index(0, 1)) == 15
        model.set_rows([])
        pump()
        assert table.get("index") == -1
        assert table.qt_model.rowCount() == second.qt_model.rowCount() == 0
    finally:
        app.close()
        app.dispose()


def test_showcase_shared_note_and_tree_filter(qt, messages):
    from examples.showcase import create_app

    app = create_app()
    try:
        app.build()
        primary = next(node for node in app.walk() if node.get("name") == "workspace_note")
        secondary = next(node for node in app.walk() if node.get("name") == "inspector_note")
        secondary.native.setProperty("text", "Note shared between windows")
        assert primary.get("text") == "Note shared between windows"
        tree = next(node for node in app.walk() if node.get("name") == "workspace_tree")
        table = next(node for node in app.walk() if node.get("name") == "advanced_table")
        tree.select("restock")
        assert table.get("filter_text") == "Restock"
        assert table.qt_model.rowCount() < table.source_model.rowCount()
        app.windows[0].open()
        pump()
        app.windows[0].close()
    finally:
        app.close()
        app.dispose()

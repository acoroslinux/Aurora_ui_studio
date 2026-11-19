# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Integration and data-contract checks for the desktop features."""

import csv
import os
from threading import Event

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QUICK_BACKEND", "software")
import pytest

pytest.importorskip("PySide6")
from PySide6.QtCore import QCoreApplication, QEvent, QEventLoop, QObject, QTimer, Qt, QUrl, qInstallMessageHandler
from PySide6.QtGui import QKeyEvent
import aurora_ui as ui


def pump(milliseconds=35):
    loop = QEventLoop()
    QTimer.singleShot(milliseconds, loop.quit)
    loop.exec()


def visual_child(root, name):
    if root.objectName() == name:
        return root
    for child in root.childItems():
        found = visual_child(child, name)
        if found is not None:
            return found
    return None


@pytest.fixture
def messages():
    messages = []
    previous = qInstallMessageHandler(lambda kind, context, message: messages.append(message))
    yield messages
    qInstallMessageHandler(previous)
    assert not [m for m in messages if "qrc:/aurora/" in m or "ReferenceError" in m or "TypeError" in m]


def test_menu_shortcut_and_dialog_accept_reject(qt, messages):
    seen = []
    app = ui.App()
    with app:
        with ui.MenuBar():
            with ui.Menu("File"):
                ui.Action("Open", shortcut="Ctrl+K", on_trigger=lambda: dialog.open())
                ui.MenuSeparator()
                toggle = ui.Action("Option", checkable=True, on_toggle=seen.append)
        with ui.Column(fill_height=True):
            ui.Text("Content")
        dialog = ui.Dialog(
            title="Confirm",
            message="Continuar?",
            on_accept=lambda: seen.append("ok"),
            on_reject=lambda: seen.append("cancel"),
        )
        with dialog:
            ui.Input(placeholder="Dialog field")
    try:
        app.build()
        pump()
        # Exercise the real Action shortcut with key events.
        for kind in (QEvent.Type.KeyPress, QEvent.Type.KeyRelease):
            QCoreApplication.sendEvent(
                app.native, QKeyEvent(kind, Qt.Key.Key_K, Qt.KeyboardModifier.ControlModifier, "k")
            )
        pump(170)
        assert dialog.get("opened") is True
        dialog.native.accept()
        pump(120)
        assert dialog.get("opened") is False
        assert seen[-1] == "ok"
        dialog.open()
        pump(160)
        dialog.native.reject()
        pump(120)
        assert seen[-1] == "cancel"
        toggle.native.toggle(None)
        assert toggle.get("checked") is True
        assert seen[-1] is True
    finally:
        app.close()
        app.dispose()


def test_form_validation_values_and_corrections(qt, messages):
    app = ui.App()
    with app:
        with ui.Form(fill_height=True) as form:
            name = ui.Input(name="nome", required=True, validator=lambda s: None if len(s) >= 3 else "Too short")
            email = ui.Input(name="email", pattern=r"[^@]+@[^@]+\.[^@]+", required=True)
            ui.CheckBox(name="aceita", checked=True)
            plan = ui.RadioGroup(name="plano", items=["Personal", "Team"])
    try:
        app.build()
        assert form.validate() is False
        assert set(form.errors) == {"nome", "email"}
        name.set(text="Ana")
        email.set(text="invalid")
        assert not form.validate()
        assert form.errors == {"email": "Invalid format."}
        email.native.setProperty("text", "ana@example.com")
        plan.set(index=1)
        assert form.validate()
        assert form.values == {"nome": "Ana", "email": "ana@example.com", "aceita": True, "plano": 1}
        with pytest.raises(TypeError):
            name.set(required="yes")
        with pytest.raises(TypeError):
            ui.RadioGroup(items=[1, 2])
    finally:
        app.close()
        app.dispose()


def test_table_sort_filter_edit_and_csv(qt, messages, tmp_path):
    edits = []
    app = ui.App()
    with app:
        with ui.Column(fill_height=True):
            table = ui.Table(
                columns=["Name", "Quantity"],
                rows=[["Zeta", 2], ["Alfa", 10], ["Beta", 1]],
                editable=True,
                on_edit=edits.append,
                fill_height=True,
            )
    try:
        app.build()
        pump()
        header = visual_child(table.native, "column_header_0")
        header.clicked.emit()
        assert [r["source"] for r in table.view] == [1, 2, 0]
        table.sort(1)
        assert [r["cells"][1] for r in table.view] == [1, 2, 10]
        table.set(index=0)
        table.filter("ZETA")
        assert table.view == [{"source": 0, "cells": ["Zeta", 2]}]
        assert table.get("index") == 0
        pump()
        cell = visual_child(table.native, "cell_0_0")
        cell.forceActiveFocus()
        cell.setProperty("text", "Omega")
        cell.editingFinished.emit()
        pump()
        assert table.get("rows")[0][0] == "Omega"
        assert edits == [{"row": 0, "column": 0, "value": "Omega"}]
        assert table.view == []
        table.filter("")
        table.sort(0)
        path = tmp_path / "dados.csv"
        table.export_csv(path, filtered=True)
        with path.open(newline="", encoding="utf-8") as stream:
            data = list(csv.reader(stream))
        assert data == [["Name", "Quantity"], ["Alfa", "10"], ["Beta", "1"], ["Omega", "2"]]
        table.load_csv(path)
        assert table.get("rows") == data[1:]
        before = table.get("rows")
        path.write_text("One,Other\ncurta\n", encoding="utf-8")
        with pytest.raises(ValueError):
            table.load_csv(path)
        assert table.get("rows") == before
        with pytest.raises(ValueError):
            table.set(index=100)
        table.set(editable=False)
        with pytest.raises(ValueError):
            table.edit(0, 0, "no")
    finally:
        app.close()
        app.dispose()


def test_notifications_theme_and_worker_callbacks(qt, messages):
    app = ui.App()
    with app:
        with ui.Column():
            ui.Badge("Completed", tone="success")
            ui.Alert("Warning", tone="warning")
            ui.Busy(running=False)
    try:
        app.build()
        app.configure_theme(surface="#222233")
        assert app.get("colors")["surface"] == "#222233"
        with pytest.raises(ValueError):
            app.configure_theme(unknown="#000000")
        with pytest.raises(ValueError):
            app.set(accent="not a color")
        app.notify("First", kind="success", duration=30)
        notice = app.native.findChild(QObject, "aurora_notification")
        assert notice.property("visible") is True
        pump(70)
        assert app.get("notice") == ""
        app.notify("Persistent", duration=0)
        pump(50)
        assert app.get("notice") == "Persistent"
        close = app.native.findChild(QObject, "aurora_notification_close")
        close.clicked.emit()
        assert not app.get("notice")
        seen = []
        ready = Event()

        def work():
            ready.set()
            return 42

        future = app.run_task(work, on_success=seen.append)
        assert ready.wait(1)
        assert future.result(timeout=1) == 42
        pump()
        assert seen == [42]

        def fail():
            raise ValueError("failed")

        failed = app.run_task(fail, on_error=lambda error: seen.append(str(error)))
        with pytest.raises(ValueError):
            failed.result(timeout=1)
        pump()
        assert seen[-1] == "failed"
    finally:
        app.close()
        app.dispose()


def test_file_folder_color_pickers_and_local_paths(qt, messages, tmp_path):
    seen = []
    app = ui.App()
    with app:
        ui.Column()
        picker = ui.FileDialog(folder=str(tmp_path), native=False, on_accept=seen.append)
        folder = ui.FolderDialog(folder=str(tmp_path), native=False, on_accept=seen.append)
        color = ui.ColorDialog(native=False, on_accept=seen.append)
    try:
        app.build()
        assert all(node.native is not None for node in app.walk())
        path = tmp_path / "file with spaces.csv"
        path.write_text("content", encoding="utf-8")
        picker.open()
        pump(180)
        picker.native.setProperty("selectedFile", QUrl.fromLocalFile(str(path)))
        picker.native.accepted.emit()
        assert picker.get("selected_files") == [str(path)]
        assert seen[-1] == [str(path)]
        folder.open()
        pump(180)
        folder.native.setProperty("selectedFolder", QUrl.fromLocalFile(str(tmp_path)))
        folder.native.accepted.emit()
        assert seen[-1] == str(tmp_path)
        color.open()
        pump(180)
        from PySide6.QtGui import QColor

        color.native.setProperty("selectedColor", QColor("#123456"))
        color.native.accepted.emit()
        assert seen[-1] == "#123456"
        assert color.get("color") == "#123456"
        assert not color.get("opened")
    finally:
        app.close()
        app.dispose()


def test_resizable_panels_responsive_grid_and_live_bindings(qt, messages):
    app = ui.App(width=1100)
    with app:
        with ui.Split(fill_width=True, fill_height=True):
            with ui.Card(width=240, min_width=160):
                choices = ui.ListBox(items=["One", "Two"], fill_height=True)
            with ui.Column(fill_width=True):
                field = ui.Input(text="Ana")
                greeting = ui.Text().bind("text", field, "text", transform=lambda name: f"Hello, {name}")
                with ui.Grid(columns=2, min_cell_width=320) as grid:
                    ui.Text("First column")
                    ui.Text("Second column")
    try:
        app.build()
        pump()
        assert greeting.native.property("text") == "Hello, Ana"
        field.native.setProperty("text", "Rita")
        assert greeting.get("text") == "Hello, Rita"
        greeting.unbind("text")
        field.set(text="Maria")
        assert greeting.get("text") == "Hello, Rita"
        choices.on("select", lambda index: greeting.set(text=str(index)))
        choices.dispatch("select", 1)
        assert greeting.get("text") == "1"
        wide = grid.native.property("contentItem").property("columns")
        assert wide == 2
        app.native.resize(800, 620)
        pump()
        assert grid.native.property("contentItem").property("columns") == 1
    finally:
        app.close()
        app.dispose()


def test_disposal_drops_queued_task_results(qt):
    app = ui.App()
    seen = []
    task = app.run_task(lambda: "resultado", on_success=seen.append)
    assert task.result(timeout=1) == "resultado"
    app.dispose()
    pump()
    assert not seen

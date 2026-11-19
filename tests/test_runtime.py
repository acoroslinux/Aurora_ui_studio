# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Integration checks for the real engine; use QT_QPA_PLATFORM=offscreen."""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QUICK_BACKEND", "software")

import pytest

pytest.importorskip("PySide6")
from PySide6.QtCore import Qt, QCoreApplication, qInstallMessageHandler
from PySide6.QtGui import QKeyEvent
import aurora_ui as ui


def test_live_inputs_callbacks_and_theme(qt):
    seen = []
    app = ui.App()
    with app:
        with ui.Column(fill_height=True):
            field = ui.Input(on_input=seen.append)
            message = ui.Text("before")
            button = ui.Button("Change", on_click=lambda: message.set(text="after"))
            select = ui.Select(items=["A", "B"])
            switch = ui.Switch(text="Connected")
    app.build()
    field.native.forceActiveFocus()
    from PySide6.QtCore import QEvent

    QCoreApplication.sendEvent(
        app.native, QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_A, Qt.KeyboardModifier.NoModifier, "a")
    )
    QCoreApplication.sendEvent(
        app.native, QKeyEvent(QEvent.Type.KeyRelease, Qt.Key.Key_A, Qt.KeyboardModifier.NoModifier, "a")
    )
    assert field.get("text") == "a"
    assert seen[-1] == "a"
    button.native.clicked.emit()
    assert message.native.property("text") == "after"
    app.set(theme="light", accent="#123456")
    qt.processEvents()
    assert app.native.property("color").name() == "#f2f4f9"
    select.set(index=1)
    assert select.native.property("currentIndex") == 1
    switch.set(checked=True)
    assert switch.native.property("checked") is True
    app.close()
    app.dispose()


def test_full_showcase_loads_without_qml_warnings(qt):
    import importlib.util
    from pathlib import Path

    spec = importlib.util.spec_from_file_location("showcase", Path(__file__).parents[1] / "examples/showcase.py")
    showcase = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(showcase)
    errors = []
    previous = qInstallMessageHandler(lambda kind, context, message: errors.append(message))
    app = showcase.create_app()
    try:
        app.build()
        qt.processEvents()
        assert all(node.native is not None for node in app.walk())
        tabs = next(node for node in app.walk() if isinstance(node, ui.Tabs))
        for index in range(6):
            tabs.set(index=index)
            qt.processEvents()
        table = next(node for node in app.walk() if isinstance(node, ui.Table))
        search = next(
            node for node in app.walk() if isinstance(node, ui.Input) and node.get("placeholder") == "Search projects…"
        )
        search.native.setProperty("text", "Website")
        assert len(table.view) == 1
        search.native.setProperty("text", "")
        add = next(node for node in app.walk() if isinstance(node, ui.Button) and node.get("text") == "+ New project")
        add.native.clicked.emit()
        assert len(table.get("rows")) == 6
        assert tabs.get("index") == 0
        toggle_theme = next(
            node for node in app.walk() if isinstance(node, ui.Button) and node.get("text") == "Toggle theme"
        )
        toggle_theme.native.clicked.emit()
        theme_switch = next(
            node for node in app.walk() if isinstance(node, ui.Switch) and node.get("text") == "Dark theme"
        )
        assert app.get("theme") == "light"
        assert theme_switch.get("checked") is False
        qt.processEvents()
        assert not [e for e in errors if "qrc:/aurora/" in e or "ReferenceError" in e or "TypeError" in e]
    finally:
        app.close()
        app.dispose()
        qInstallMessageHandler(previous)


def test_validation_and_tree(qt):
    with pytest.raises(TypeError, match="unknown properties"):
        ui.Input(typo=True)
    with pytest.raises(TypeError, match="unknown event"):
        ui.Button(on_input=lambda: None)
    app = ui.App()
    with app:
        with ui.Column():
            text = ui.Text("child")
    assert list(app.walk())[-1] is text
    with pytest.raises(TypeError):
        text.set(typo=3)
    assert text.get("text") == "child"


def test_state_is_copied_and_worker_results_are_queued(qt):
    from threading import Thread

    rows = [["Original"]]
    table = ui.Table(columns=["Name"], rows=rows)
    rows[0][0] = "Changed"
    assert table.get("rows") == [["Original"]]
    copy = table.get("rows")
    copy.append(["Other"])
    assert table.get("rows") == [["Original"]]
    app = ui.App()
    label = ui.Text("before")
    worker = Thread(target=lambda: app.call_soon(lambda: label.set(text="after")))
    worker.start()
    worker.join()
    assert label.get("text") == "before"
    qt.processEvents()
    assert label.get("text") == "after"

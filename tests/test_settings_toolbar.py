# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Durable settings, opt-in layout restoration, and code-drawn toolbar icons."""

import pytest

pytest.importorskip("PySide6")
from PySide6.QtCore import QEventLoop, QTimer, QObject, qInstallMessageHandler
import aurora_ui as ui


def pump(ms=50):
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


@pytest.fixture
def messages():
    messages = []
    previous = qInstallMessageHandler(lambda kind, context, text: messages.append(text))
    yield messages
    qInstallMessageHandler(previous)
    assert not [m for m in messages if "qrc:/aurora/" in m or "ReferenceError" in m or "Error incubating" in m]


def test_settings_round_trip_copies_and_corrupt_reload(tmp_path):
    path = tmp_path / "config" / "prefs.json"
    source = {"nested": {"items": [1]}}
    settings = ui.Settings(path, defaults={"language": "pt"})
    assert not path.exists()
    settings.set("profile", source)
    source["nested"]["items"].append(2)
    assert settings.get("profile")["nested"]["items"] == [1]
    copied = settings.get("profile")
    copied["nested"]["items"].append(3)
    settings.save()
    loaded = ui.Settings(path)
    assert loaded.get("profile")["nested"]["items"] == [1]
    assert loaded.get("language") == "pt"
    path.write_text("{invalid", encoding="utf-8")
    with pytest.raises(ui.SettingsError):
        loaded.reload()
    assert loaded.get("language") == "pt"
    assert path.read_text(encoding="utf-8") == "{invalid"
    with pytest.raises(ui.SettingsError):
        settings.set("nan", float("nan"))
    assert settings.get("nan") is None


def test_failed_atomic_save_preserves_previous_file(tmp_path, monkeypatch):
    path = tmp_path / "prefs.json"
    settings = ui.Settings(path).set("value", 1).save()
    previous = path.read_bytes()

    def fail_replace(source, target):
        raise OSError("simulated failure")

    monkeypatch.setattr("aurora_ui.settings.os.replace", fail_replace)
    settings.set("value", 2)
    with pytest.raises(OSError):
        settings.save()
    assert path.read_bytes() == previous
    assert list(tmp_path.iterdir()) == [path]


def build_workspace(settings=None, *, columns=None):
    app = ui.App(settings=settings)
    model = ui.TableModel(columns or ["Name", "Quantity"], [["A", 1]], parent=app)
    with app:
        with ui.Split(name="workspace", fill_width=True, fill_height=True):
            left = ui.Column(name="explorer", width=180)
            with ui.Column(name="content", fill_width=True, fill_height=True):
                table = ui.DataTable(name="records", model=model, fill_height=True)
        with ui.Window(name="inspector", width=500, height=400) as window:
            with ui.Column():
                ui.Text("Inspector")
                ui.DataTable(name="secondary_records", model=model)
    return app, left, table, window


def test_layout_theme_and_columns_restore_across_instances(qt, messages, tmp_path):
    store = ui.Settings(tmp_path / "prefs.json")
    app, left, table, window = build_workspace()
    try:
        app.build()
        app.native.resize(780, 620)
        pump()
        assert app.get("width") == 780
        app.set(theme="light", accent="#2767cc")
        pump()
        assert app.native.width() == 780
        split = left.owner
        split.native.applyPanelSizes([240, 532])
        window.native.resize(490, 350)
        table.resize_column(0, 235)
        pump()
        snapshot = app.save_state(store)
        assert snapshot["tables"]["inspector"]["secondary_records"]["widths"] == [180, 180]
        assert snapshot["tables"]["main"]["records"]["columns"] == ["Name", "Quantity"]
        assert abs(snapshot["splits"]["main"]["workspace"]["sizes"][0] - 240) < 1
    finally:
        app.dispose()
    restored, new_left, new_table, new_window = build_workspace(ui.Settings(store.path))
    try:
        restored.build()
        pump()
        assert restored.get("theme") == "light"
        assert restored.get("accent") == "#2767cc"
        assert restored.native.width() == 780
        assert abs(new_left.native.width() - 240) < 1
        view = new_table.native.findChild(QObject, "aurora_data_table")
        assert view.columnWidth(0) == 235
        assert new_window.native.width() == 490
        assert not new_window.native.isVisible()  # restoring never opens other windows
        new_left.set(width=210)
        pump()
        assert abs(new_left.native.width() - 210) < 1
    finally:
        restored.dispose()


def test_invalid_snapshot_is_atomic_and_schema_changes_skip_widths(qt, messages, tmp_path):
    store = ui.Settings(tmp_path / "prefs.json")
    app, _, _, _ = build_workspace()
    try:
        app.build()
        pump()
        app.save_state(store)
        state = store.get("ui")
        state["appearance"]["theme"] = "light"
        state["splits"]["main"]["workspace"]["sizes"] = [-1, 500]
        store.set("ui", state)
        with pytest.raises(ui.SettingsError):
            app.restore_state(store)
        assert app.get("theme") == "dark"
        state["windows"]["main"]["width"] = 10**100
        store.set("ui", state)
        with pytest.raises(ui.SettingsError):
            app.restore_state(store)
        assert app.get("theme") == "dark"
        state["windows"]["main"]["width"] = 780
        state["splits"]["main"]["workspace"]["sizes"] = [180, 500]
        state["tables"]["main"]["records"]["columns"] = ["Other", "Quantity"]
        state["tables"]["main"]["records"]["widths"] = [333, 180]
        store.set("ui", state)
        app.restore_state(store)
        assert app.get("theme") == "light"
        assert next(n for n in app.walk() if isinstance(n, ui.DataTable)).get("column_widths") == []
    finally:
        app.dispose()


def test_autosave_and_failed_save_still_closes_windows(qt, messages, tmp_path, monkeypatch):
    store = ui.Settings(tmp_path / "prefs.json")
    app, _, _, window = build_workspace(store)
    try:
        app.build()
        window.open()
        app.close()
        assert store.path.exists()
        assert not window.native.isVisible()
    finally:
        app.dispose()
    errors = []
    broken, _, _, child = build_workspace(store)
    try:
        broken.build()
        child.open()

        def fail():
            raise OSError("read-only")

        monkeypatch.setattr(store, "save", fail)
        monkeypatch.setattr("sys.excepthook", lambda *args: errors.append(args))
        broken.close()
        assert errors
        assert not child.native.isVisible()
    finally:
        broken.dispose()


def test_toolbar_icons_callbacks_dynamic_changes_and_theme(qt, messages):
    calls = []
    app = ui.App()
    with app:
        with ui.Column(fill_height=True):
            with ui.ToolBar(name="actions") as toolbar:
                icon = ui.Icon("save")
                button = ui.Button("Save", icon="save", on_click=lambda: calls.append("saved"))
                only_icon = ui.IconButton("refresh", label="Reload", on_click=lambda: calls.append("reload"))
    try:
        app.build()
        pump()
        button.native.clicked.emit()
        only_icon.native.clicked.emit()
        assert calls == ["saved", "reload"]
        assert only_icon.get("accessible_name") == "Reload"
        app.set(theme="light")
        icon.set(icon="settings", size=28)
        with toolbar:
            extra = ui.IconButton("plus", label="Add")
        app.flush()
        assert extra.native is not None
        extra.remove()
        pump()
        assert "save" in ui.available_icons()
        with pytest.raises(ValueError):
            icon.set(icon="unknown")
        with pytest.raises(ValueError):
            ui.IconButton("save", label="")
    finally:
        app.dispose()

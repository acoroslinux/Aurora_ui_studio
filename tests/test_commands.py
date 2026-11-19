# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Command search, shared Action semantics and real Qt keyboard/focus behavior."""

import pytest

pytest.importorskip("PySide6")
from PySide6.QtCore import QCoreApplication, QEvent, QEventLoop, QTimer, Qt, qInstallMessageHandler
from PySide6.QtGui import QKeyEvent
import aurora_ui as ui


def pump(ms=35):
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


def key(window, code, modifiers=Qt.KeyboardModifier.NoModifier, text=""):
    for kind in (QEvent.Type.KeyPress, QEvent.Type.KeyRelease):
        QCoreApplication.sendEvent(window, QKeyEvent(kind, code, modifiers, text))


@pytest.fixture
def scene(qt):
    logs = []
    previous = qInstallMessageHandler(lambda kind, context, message: logs.append(message))
    app = ui.App(reduced_motion=True)
    seen = []
    with app:
        with ui.MenuBar():
            with ui.Menu("File") as menu:
                save = ui.Action(
                    "&Save project",
                    category="File",
                    description="Save changes to disk",
                    keywords=["save", "persistence", "café"],
                    shortcut="Ctrl+S",
                    on_trigger=lambda: seen.append("save"),
                )
                toggle = ui.Action(
                    "Notifications",
                    category="Appearance",
                    checkable=True,
                    on_toggle=lambda value: seen.append(value),
                    on_trigger=lambda: seen.append("toggle"),
                )
                disabled = ui.Action("Unavailable", enabled=False, on_trigger=lambda: seen.append("bad"))
                hidden = ui.Action("Hidden", visible=False)
        with ui.Column(fill_height=True):
            field = ui.Input(text="Preserved text")
            ui.Button("Commands", on_click=lambda: palette.open())
        palette = ui.CommandPalette()
        dialog = ui.Dialog(title="Next dialog", accept_text="", cancel_text="")
        with dialog:
            ui.Input()
    app.build()
    pump()
    yield app, palette, (save, toggle, disabled, hidden), field, menu, dialog, seen
    app.dispose()
    qInstallMessageHandler(previous)
    assert not [m for m in logs if "qrc:/aurora/" in m or "ReferenceError" in m or "TypeError" in m]


def test_search_normalizes_accents_tokens_and_metadata_and_updates_live(scene):
    app, palette, (save, toggle, disabled, hidden), *_ = scene
    assert [r["text"] for r in palette.results] == ["Save project", "Notifications", "Unavailable"]
    palette.search("  CAFE disk  ")
    assert len(palette.results) == 1
    assert palette.results[0]["shortcut"] == "Ctrl+S"
    palette.search("NOTIFICATIONS")
    assert palette.results[0]["text"] == "Notifications"
    toggle.set(checked=True, text="Sound & alerts", keywords=["audio"])
    assert palette.results == []
    palette.search("audio")
    assert palette.results[0]["checked"] is True
    snapshot = palette.results
    snapshot[0]["text"] = "Changed"
    assert palette.results[0]["text"] != "Changed"
    palette.search("SAVE")
    save.set(visible=False)
    assert palette.results == []


def test_navigation_skips_disabled_wraps_and_handles_empty_results(scene):
    app, palette, (save, toggle, disabled, hidden), *_ = scene
    palette.open()
    assert palette.get("index") == 0
    palette.move(-1)
    assert palette.get("index") == 1
    palette.move(1)
    assert palette.get("index") == 0
    save.set(enabled=False)
    assert palette.get("index") == 1
    toggle.set(enabled=False)
    assert palette.get("index") == -1
    palette.move(1)
    assert not palette.activate(0) and not palette.activate(-1)
    palette.search("No match")
    assert palette.results == []
    assert not palette.activate(10)
    with pytest.raises(ValueError):
        palette.move(2)


def test_action_trigger_is_shared_with_native_menu_and_toggles_once(scene):
    app, palette, (save, toggle, disabled, hidden), field, menu, dialog, seen = scene
    assert toggle.trigger()
    assert toggle.get("checked") is True
    assert toggle.native.property("checked") is True
    assert seen == [True, "toggle"]
    assert not disabled.trigger() and not hidden.trigger()
    palette.open()
    palette.search("notifi")
    assert palette.activate(0)
    assert not palette.get("opened")
    assert seen == [True, "toggle"]
    pump()
    assert seen == [True, "toggle", False, "toggle"]
    menu.set(enabled=False)
    assert not save.trigger()
    assert not save.native.property("enabled")
    assert not palette.results[0]["enabled"]


def test_shortcut_search_keyboard_execution_escape_and_focus(scene):
    app, palette, actions, field, menu, dialog, seen = scene
    app.native.requestActivate()
    field.native.forceActiveFocus()
    pump()
    key(app.native, Qt.Key.Key_K, Qt.KeyboardModifier.ControlModifier, "k")
    pump()
    assert palette.get("opened")
    assert app.native.activeFocusItem().objectName() == f"command_search_{palette._uid}"
    key(app.native, Qt.Key.Key_Down)
    assert palette.get("index") == 1
    key(app.native, Qt.Key.Key_Return)
    pump()
    assert seen == [True, "toggle"]
    assert app.native.activeFocusItem() is field.native
    palette.open()
    pump()
    search = app.native.activeFocusItem()
    search.setProperty("text", "save")
    assert palette.get("query") == "save" and len(palette.results) == 1
    key(app.native, Qt.Key.Key_Escape)
    pump()
    assert not palette.get("opened")
    assert field.get("text") == "Preserved text"
    assert app.native.activeFocusItem() is field.native


def test_execution_opens_dialog_without_stealing_focus_and_rechecks_availability(scene):
    app, palette, (save, toggle, disabled, hidden), field, menu, dialog, seen = scene
    save.on("trigger", dialog.open)
    field.native.forceActiveFocus()
    palette.open()
    pump()
    assert palette.activate(0)
    pump()
    assert dialog.get("opened")
    assert app.native.activeFocusItem() is not field.native
    dialog.close()
    save.on("trigger", lambda: seen.append("save"))
    palette.open()
    assert palette.activate(0)
    save.set(enabled=False)
    pump()
    assert not seen


def test_explicit_detached_actions_replace_atomically_and_disconnect(scene):
    app, palette, actions, field, menu, dialog, seen = scene
    detached = ui.Action("Extra", parent=None, checkable=True, on_toggle=seen.append)
    palette.set_actions([detached])
    assert len(palette.results) == 1
    with pytest.raises(ValueError):
        palette.set_actions([detached, detached])
    assert len(palette.results) == 1
    foreign = ui.App()
    foreign_action = ui.Action("Another application", parent=foreign)
    with pytest.raises(ValueError):
        palette.set_actions([foreign_action])
    foreign.dispose()
    palette.open()
    palette.activate(0)
    pump()
    assert seen == [True]
    palette.set_actions([])
    updates = []
    palette.resultsChanged.connect(lambda: updates.append(True))
    detached.set(text="Renamed")
    assert not updates and not palette.results
    # Detached Actions remain safe to use after the palette is destroyed.
    palette.set_actions([detached])
    app.dispose()
    detached.set(text="After dispose")
    assert detached.trigger()
    detached.deleteLater()


def test_secondary_window_scopes_and_pending_execution_removed_with_window(scene):
    app, main_palette, actions, field, menu, dialog, seen = scene
    with ui.Window(parent=app, title="Tools") as window:
        with ui.Column(fill_height=True):
            ui.Text("Tools")
        ui.Action("Local", on_trigger=lambda: seen.append("local"))
        palette = ui.CommandPalette()
    app.flush()
    window.open()
    pump()
    assert [r["text"] for r in palette.results] == ["Local"]
    main_palette.open()
    assert "Local" not in [r["text"] for r in main_palette.results]
    main_palette.close()
    palette.open()
    palette.activate(0)
    window.remove()
    pump()
    assert "local" not in seen


def test_invalid_actions_and_metadata_fail_before_native_build(qt):
    with pytest.raises(ValueError):
        ui.CommandPalette(parent=None)
    app = ui.App()
    with pytest.raises(TypeError):
        ui.Action("Invalid", parent=app, keywords="text")
    with pytest.raises(TypeError):
        ui.Action("Invalid", parent=app, description=12)
    with pytest.raises(TypeError):
        ui.CommandPalette(parent=app, actions=[object()])
    app.dispose()


def test_destroyed_source_and_removed_focus_target_are_safe(scene):
    import shiboken6

    app, palette, actions, field, menu, dialog, seen = scene
    detached = ui.Action("Temporary", parent=None)
    palette.set_actions([detached])
    field.native.forceActiveFocus()
    palette.open()
    pump()
    shiboken6.delete(detached)
    pump()
    assert palette.results == []
    assert not detached.trigger()
    field.remove()
    pump()
    palette.close()
    pump()
    assert not palette.get("opened")


def test_ranking_selection_identity_and_virtualized_results(scene):
    app, palette, *_ = scene
    actions = [ui.Action(title, parent=None) for title in ["Save all", "Save", "Auto save"]]
    palette.set_actions(actions)
    palette.search("save")
    assert [r["text"] for r in palette.results] == ["Save", "Save all", "Auto save"]
    palette.set(index=2)
    actions[0].set(text="Save changes")
    assert palette.results[palette.get("index")]["text"] == "Auto save"
    many = [ui.Action(f"Command {i:04}", parent=None) for i in range(500)]
    palette.set_actions(many)
    palette.open()
    pump()
    assert len(palette.results) == 500
    # The ListView materializes a bounded set of delegates, not 500 controls.
    content = palette.native.property("contentItem")

    def entries(node):
        return int(node.objectName().startswith("command_entry_")) + sum(entries(child) for child in node.childItems())

    assert 0 < entries(content) < 40
    palette.set_actions([])
    for action in [*actions, *many]:
        action.deleteLater()

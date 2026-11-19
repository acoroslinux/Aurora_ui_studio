# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Shared menu commands, native pointer/keyboard handling and source lifetime."""

import pytest

pytest.importorskip("PySide6")
from PySide6.QtCore import QCoreApplication, QEvent, QEventLoop, QPointF, QTimer, Qt, qInstallMessageHandler
from PySide6.QtGui import QKeyEvent, QMouseEvent
import aurora_ui as ui


def pump(ms=30):
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


def key(window, code, modifiers=Qt.KeyboardModifier.NoModifier):
    for kind in (QEvent.Type.KeyPress, QEvent.Type.KeyRelease):
        QCoreApplication.sendEvent(window, QKeyEvent(kind, code, modifiers))


def click(window, item, button=Qt.MouseButton.RightButton):
    point = item.mapToScene(QPointF(item.width() / 2, item.height() / 2))
    global_point = QPointF(window.mapToGlobal(point.toPoint()))
    for kind, buttons in (
        (QEvent.Type.MouseButtonPress, button),
        (QEvent.Type.MouseButtonRelease, Qt.MouseButton.NoButton),
    ):
        QCoreApplication.sendEvent(
            window, QMouseEvent(kind, point, global_point, button, buttons, Qt.KeyboardModifier.NoModifier)
        )
    pump()


@pytest.fixture
def scene(qt):
    logs = []
    previous = qInstallMessageHandler(lambda kind, context, text: logs.append(text))
    app = ui.App(reduced_motion=True)
    seen = []
    with app:
        with ui.MenuBar():
            with ui.Menu("File"):
                action = ui.Action("&Executar", shortcut="Ctrl+E", on_trigger=lambda: seen.append(menu.context.data))
                toggle = ui.Action("Option", checkable=True, on_toggle=lambda value: seen.append(value))
        disabled = ui.Action("Disabled", enabled=False)
        menu = ui.ContextMenu(actions=[None, action, None, None, toggle, disabled, None])
        with ui.Column(fill_height=True) as layout:
            with ui.ContextArea(menu=menu, context_data={"id": 42}, fill_height=True) as area:
                field = ui.Input(text="Preserve focus and text")
                normal = ui.Button("Regular button", on_click=lambda: seen.append("left"))
                ui.Spacer()
            button = ui.MenuButton("Actions ▾", menu=menu, context_data={"id": 7})
    app.build()
    pump()
    yield app, layout, menu, area, field, button, (action, toggle, disabled), seen, normal
    app.dispose()
    qInstallMessageHandler(previous)
    assert not [m for m in logs if "qrc:/aurora/" in m or "ReferenceError" in m or "TypeError" in m]


def test_pointer_context_data_and_native_keyboard_activation(scene):
    app, layout, menu, area, field, button, actions, seen, normal = scene
    click(app.native, area.native)
    assert menu.get("opened") and menu.context.source is area
    assert menu.context.data == {"id": 42} and not menu.context.keyboard
    key(app.native, Qt.Key.Key_Down)
    key(app.native, Qt.Key.Key_Return)
    pump()
    assert seen == [{"id": 42}] and not menu.get("opened")
    click(app.native, normal.native, Qt.MouseButton.LeftButton)
    assert seen[-1] == "left"


def test_shift_f10_and_menu_key_open_from_child_and_restore_focus(scene):
    app, layout, menu, area, field, button, actions, seen, normal = scene
    field.native.forceActiveFocus()
    key(app.native, Qt.Key.Key_F10, Qt.KeyboardModifier.ShiftModifier)
    pump()
    assert menu.get("opened") and menu.context.keyboard
    assert menu.native.property("currentIndex") == 0
    key(app.native, Qt.Key.Key_Escape)
    pump()
    assert not menu.get("opened") and field.native.hasActiveFocus()
    key(app.native, Qt.Key.Key_Menu)
    pump()
    assert menu.get("opened")
    menu.close()
    assert field.get("text") == "Preserve focus and text"


def test_menu_button_uses_same_actions_and_toggles_exactly_once(scene):
    app, layout, menu, area, field, button, (action, toggle, disabled), seen, normal = scene
    button.native.clicked.emit()
    assert menu.context.source is button and menu.context.data == {"id": 7}
    assert menu.activate(2)
    pump()
    assert toggle.get("checked") and toggle.native.property("checked")
    assert seen == [True]
    button.native.clicked.emit()
    assert menu.entries[2]["checked"]
    menu.activate(2)
    pump()
    assert seen == [True, False]


def test_entries_separators_hidden_disabled_and_live_collection_replacement(scene):
    app, layout, menu, area, field, button, (action, toggle, disabled), seen, normal = scene
    assert [row["separator"] for row in menu.entries] == [False, True, False, False]
    menu.open_for(area)
    assert not menu.activate(1) and not menu.activate(3)
    action.set(text="Updated name", visible=False)
    assert [r["text"] for r in menu.entries] == ["Option", "Disabled"]
    extra = ui.Action("Dynamic", parent=None, on_trigger=lambda: seen.append("extra"))
    menu.set_actions([extra])
    assert menu.entries[0]["text"] == "Dynamic"
    menu.activate(0)
    pump()
    assert seen == ["extra"]
    menu.set_actions([])
    assert not menu.popup() and not menu.get("opened")
    extra.deleteLater()


def test_open_callback_can_build_context_specific_collection_or_cancel(scene):
    app, layout, menu, area, field, button, actions, seen, normal = scene
    detached = ui.Action("Special", parent=None, on_trigger=lambda: seen.append("special"))
    menu.on("open", lambda context: menu.set_actions([detached] if context.data["id"] == 42 else []))
    assert menu.open_for(area)
    assert menu.entries[0]["text"] == "Special"
    menu.close()
    assert not menu.open_for(button, 0, button.native.height())
    menu.on("open", lambda context: menu.close())
    assert not menu.open_for(area)
    detached.deleteLater()


def test_source_removal_data_reuse_and_new_open_cancel_queued_selection(scene):
    app, layout, menu, area, field, button, actions, seen, normal = scene
    menu.open_for(area)
    menu.activate(0)
    area.set(context_data={"id": 99})
    pump()
    assert not seen
    menu.open_for(area)
    menu.activate(0)
    menu.open_for(button)
    pump()
    assert not seen
    menu.close()
    menu.open_for(area)
    menu.activate(0)
    area.remove()
    pump()
    assert not seen and not menu.get("opened")


def test_position_clamps_to_window_and_pending_commands_do_not_survive_close(scene):
    app, layout, menu, area, field, button, actions, seen, normal = scene
    assert menu.popup(1e6, 1e6, data={"id": 1})
    pump()
    parent = menu.native.property("parent")
    assert 0 <= menu.native.property("x") <= parent.width() - menu.native.property("width") + 1
    assert 0 <= menu.native.property("y") <= parent.height() - menu.native.property("height") + 1
    menu.activate(0)
    app.close()
    pump()
    assert not seen


def test_nested_areas_choose_innermost_and_fragment_sources_work(scene):
    app, layout, menu, area, field, button, actions, seen, normal = scene
    with ui.ContextArea(parent=area, menu=menu, context_data={"id": 11}, min_height=100) as inner:
        label = ui.Text("Inner area")
    app.flush()
    pump()
    click(app.native, label.native)
    assert menu.get("opened") and menu.context.source is inner and menu.context.data == {"id": 11}
    menu.close()
    label.native.forceActiveFocus()
    key(app.native, Qt.Key.Key_Menu)
    pump()
    assert menu.context.source is inner
    inner.remove()
    pump()
    assert not menu.get("opened")


def test_foreign_hosts_and_actions_are_rejected_without_changing_collection(scene):
    app, layout, menu, area, field, button, actions, seen, normal = scene
    with pytest.raises(ValueError):
        menu.set_actions([actions[0], actions[0]])
    assert len(menu.entries) == 4
    other_app = ui.App()
    foreign = ui.Action("Foreign", parent=other_app)
    with pytest.raises(ValueError):
        menu.set_actions([foreign])
    other_app.dispose()
    with ui.Window(parent=app) as window:
        with ui.Column():
            field = ui.Input()
    window.open()
    with pytest.raises(ValueError):
        menu.open_for(field)
    with pytest.raises(ValueError):
        menu.popup(float("nan"), 0)
    window.remove()


def test_other_menu_replaces_popup_and_callback_close_is_once(scene):
    app, layout, menu, area, field, button, actions, seen, normal = scene
    closed = []
    menu.on("close", lambda: closed.append(True))
    # Declare another host/menu before constructing its own scene.
    with ui.Window(parent=app) as window:
        second = ui.ContextMenu(actions=[actions[0]])
        third = ui.ContextMenu(actions=[actions[1]])
        ui.Column()
    window.open()
    second.popup()
    third.popup()
    assert not second.get("opened") and third.get("opened")
    menu.open_for(area)
    menu.activate(0)
    pump()
    assert closed == [True]
    window.remove()


def test_context_is_only_exposed_while_open_or_delivering_and_dialog_keeps_focus(scene):
    app, layout, menu, area, field, button, actions, seen, normal = scene
    menu.open_for(area)
    menu.close()
    assert menu.context is None
    menu.open_for(area)
    menu.activate(0)
    assert menu.context is not None
    pump()
    assert seen == [{"id": 42}] and menu.context is None
    with ui.Window(parent=app) as window:
        action = ui.Action("Open dialog", on_trigger=lambda: dialog.open())
        local = ui.ContextMenu(actions=[action])
        with ui.Column():
            source = ui.Input()
        dialog = ui.Dialog(title="Another dialog")
        with dialog:
            ui.Input()
    window.open()
    source.native.forceActiveFocus()
    local.open_for(source, keyboard=True)
    local.activate(0)
    pump()
    assert dialog.get("opened") and not source.native.hasActiveFocus()
    window.remove()


def test_selection_survives_metadata_update_and_replaced_collection_cancels_delivery(scene):
    app, layout, menu, area, field, button, (action, toggle, disabled), seen, normal = scene
    menu.open_for(area, keyboard=True)
    menu.native.setProperty("currentIndex", 2)
    action.set(text="Another name")
    assert menu.native.property("currentIndex") == 2
    menu.activate(0)
    menu.set_actions([toggle])
    pump()
    assert not seen
    assert menu.context is None


def test_preparation_failure_cancels_popup_and_unbuilt_button_is_clear(scene, monkeypatch):
    import sys

    app, layout, menu, area, field, button, actions, seen, normal = scene
    errors = []
    monkeypatch.setattr(sys, "excepthook", lambda *error: errors.append(error))

    def broken(context):
        raise ValueError("Failed to prepare options")

    menu.on("open", broken)
    assert not menu.open_for(area) and not menu.get("opened")
    assert menu.context is None and len(errors) == 1
    unattached = ui.MenuButton(menu=menu, parent=None)
    with pytest.raises(RuntimeError):
        unattached.emit_event("click")
    unattached.deleteLater()
    menu.on("open", lambda context: area.remove())
    assert not menu.open_for(area) and not menu.get("opened")


def test_demo_shares_actions_with_palette_and_preserves_correct_target_and_notes(scene):
    from examples.showcase import ContextMenusDemo

    app, *_ = scene
    with ui.Window(parent=app, width=900, height=700) as window:
        with ui.Column(padding=20, fill_height=True):
            demo = ContextMenusDemo(fill_height=True)
    window.open()
    pump()
    first, second = demo.records[1], demo.records[2]
    first["note"].native.setProperty("text", "Preserved note")
    native = first["note"].native
    demo.menu.open_for(first["area"])
    demo.menu.activate(2)
    pump()
    assert first["favorite"] and not second["favorite"]
    demo.menu.open_for(second["area"])
    assert not demo.rename_action.get("enabled") and not demo.remove_action.get("enabled")
    demo.palette.open()
    assert not demo.menu.get("opened") and demo.menu.context is None
    demo.palette.close()
    demo.favorite_action.trigger()
    assert second["favorite"]
    demo.menu.open_for(first["area"])
    demo.menu.activate(4)
    pump()
    app.flush()
    assert len(demo.records) == 3 and demo.records[3]["name"] == "Planning (copy)"
    assert first["note"].native is native and first["note"].get("text") == "Preserved note"
    demo.menu_button.native.clicked.emit()
    assert demo.menu.context.data == {"id": 3}
    demo.menu.activate(5)
    pump()
    assert len(demo.records) == 2 and 3 not in demo.records
    window.remove()

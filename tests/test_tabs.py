# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Live tab lifecycle, stable page identity and keyboard close requests."""

import pytest

pytest.importorskip("PySide6")
from PySide6.QtCore import QObject, QCoreApplication, QEvent, QEventLoop, QTimer, Qt, qInstallMessageHandler
from PySide6.QtGui import QKeyEvent
import aurora_ui as ui


def pump(ms=30):
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


def key(window, code, modifiers=Qt.KeyboardModifier.NoModifier, text=""):
    for kind in (QEvent.Type.KeyPress, QEvent.Type.KeyRelease):
        QCoreApplication.sendEvent(window, QKeyEvent(kind, code, modifiers, text))


def visual(root, name):
    if root.objectName() == name:
        return root
    for child in root.childItems():
        found = visual(child, name)
        if found is not None:
            return found


@pytest.fixture
def scene(qt):
    logs = []
    previous = qInstallMessageHandler(lambda kind, context, message: logs.append(message))
    app = ui.App(reduced_motion=True)
    with app:
        with ui.Column(fill_height=True) as layout:
            with ui.Tabs(fill_height=True) as tabs:
                with ui.Page(title="First") as first:
                    field = ui.Input(text="Preserved text")
                with ui.Page(title="Second", closable=True) as second:
                    other = ui.Input(text="Second field")
    app.build()
    pump()
    yield app, layout, tabs, first, second, field, other
    app.dispose()
    qInstallMessageHandler(previous)
    assert not [m for m in logs if "qrc:/aurora/" in m or "ReferenceError" in m or "TypeError" in m]


def test_live_add_insert_rename_and_close_preserve_unrelated_field_and_focus(scene):
    app, layout, tabs, first, second, field, other = scene
    native = field.native
    field.native.forceActiveFocus()
    with tabs.add_page("Inserted", index=0, select=False, closable=True) as added:
        added_field = ui.Input(text="New page")
    app.flush()
    pump()
    assert tabs.current is first and tabs.get("index") == 1
    assert field.native is native and field.native.hasActiveFocus()
    assert not added_field.native.isVisible()
    added.set(title='"New" title', tooltip="Description", closable=False)
    assert tabs.pages[0]["title"] == '"New" title'
    assert not tabs.request_close(0)
    added.set(closable=True)
    assert tabs.request_close(0)
    pump()
    assert tabs.current is first and tabs.get("index") == 0
    assert field.native is native and field.native.hasActiveFocus()
    assert added._removed and field.get("text") == "Preserved text"


def test_move_current_page_preserves_native_identity_focus_and_visual_order(scene):
    app, layout, tabs, first, second, field, other = scene
    field.native.forceActiveFocus()
    native = field.native
    tabs.move_page(first, 1)
    pump()
    assert tabs.current is first and tabs.get("index") == 1
    assert field.native is native and field.native.hasActiveFocus()
    body = tabs.native.findChild(QObject, f"body_{tabs._uid}")
    assert [child.objectName() for child in body.childItems()] == [f"node_{second._uid}", f"node_{first._uid}"]
    tabs.set(index=0)
    assert tabs.current is second and not field.native.isVisible() and other.native.isVisible()
    tabs.move_page(first, 0)
    assert tabs.current is second and tabs.get("index") == 1
    assert other.get("text") == "Second field"


def test_close_current_choose_neighbor_empty_and_add_again(scene):
    app, layout, tabs, first, second, field, other = scene
    tabs.set(index=1)
    second.remove()
    assert tabs.current is first and tabs.get("index") == 0
    first.remove()
    assert tabs.current is None and tabs.get("index") == -1
    with tabs.add_page("Reopened", closable=True) as new:
        ui.Text("After closing everything")
    app.flush()
    pump()
    assert tabs.current is new and new.native.isVisible()
    tabs.clear()
    assert tabs.pages == [] and tabs.get("index") == -1


def test_close_request_handler_can_defer_accept_or_cancel(scene):
    app, layout, tabs, first, second, field, other = scene
    seen = []
    tabs.on("close_request", seen.append)
    assert not tabs.request_close(0)
    assert tabs.request_close(1)
    assert seen == [second] and second in tabs.children
    # The application decides whether and when to remove after its confirmation.
    tabs.set(index=0)
    second.remove()
    assert tabs.children == [first]
    assert not tabs.request_close(99)


def test_keyboard_selection_and_ctrl_w_from_page_content(scene):
    app, layout, tabs, first, second, field, other = scene
    selected = []
    tabs.on("select", selected.append)
    header = visual(tabs.native, f"tab_{first._uid}")
    header.forceActiveFocus()
    key(app.native, Qt.Key.Key_Right)
    pump()
    assert tabs.current is second and selected == [1]
    assert app.native.activeFocusItem().objectName() == f"tab_{second._uid}"
    other.native.forceActiveFocus()
    key(app.native, Qt.Key.Key_W, Qt.KeyboardModifier.ControlModifier, "w")
    pump()
    assert second._removed and tabs.current is first
    assert field.get("text") == "Preserved text"
    key(app.native, Qt.Key.Key_W, Qt.KeyboardModifier.ControlModifier, "w")
    assert first in tabs.children


def test_disabled_pages_are_skipped_and_close_button_uses_same_request(scene):
    app, layout, tabs, first, second, field, other = scene
    second.set(enabled=False)
    tabs.step(1)
    assert tabs.current is first
    assert not tabs.request_close(1)
    second.set(enabled=True)
    pump()
    close = visual(tabs.native, f"close_tab_{second._uid}")
    close.clicked.emit()
    pump()
    assert second._removed


def test_nested_tabs_scope_ctrl_w_to_nearest_focused_group(scene):
    app, layout, outer, first, second, field, other = scene
    with outer.add_page("Outside", closable=True) as page:
        with ui.Tabs(fill_height=True) as inner:
            with ui.Page(title="Inside", closable=True) as child:
                text = ui.Input()
    app.flush()
    pump()
    text.native.forceActiveFocus()
    key(app.native, Qt.Key.Key_W, Qt.KeyboardModifier.ControlModifier, "w")
    pump()
    assert child._removed and not page._removed
    assert inner.current is None


def test_pending_pages_can_be_moved_removed_and_replaced(scene):
    app, layout, tabs, first, second, field, other = scene
    a = tabs.add_page("A", select=False)
    b = tabs.add_page("B", select=False)
    tabs.move_page(b, 0)
    a.remove()
    app.flush()
    assert b.native is not None and a.native is None
    replacement = first.replace(ui.Page(title="Replacement", parent=None))
    app.flush()
    pump()
    assert replacement.native is not None
    assert tabs.current is replacement
    assert len(tabs.children) == 3
    assert first._removed


def test_dynamic_tabs_in_window_and_scroll_to_selected_header(scene):
    app, layout, tabs, *_ = scene
    with ui.Window(parent=app, width=440, height=400) as window:
        with ui.Tabs(fill_height=True) as local:
            for i in range(12):
                with ui.Page(title=f"Long document {i}", closable=True):
                    ui.Input(text=str(i))
    window.open()
    local.set(index=11)
    pump()
    strip = local.native.findChild(QObject, f"tab_strip_{local._uid}")
    assert strip.property("contentX") > 0
    current = local.current
    local.move_page(current, 0)
    pump()
    assert local.current is current and local.get("index") == 0
    assert strip.property("contentX") == 0
    window.remove()
    pump()


def test_initial_selection_empty_selection_and_validation(qt):
    app = ui.App()
    with app:
        with ui.Tabs(index=1, fill_height=True) as tabs:
            ui.Page(title="A")
            second = ui.Page(title="B")
    app.build()
    assert tabs.current is second
    tabs.set(index=-1)
    assert tabs.current is None
    with pytest.raises(ValueError):
        tabs.set(index=99)
    with pytest.raises(TypeError):
        ui.Input(parent=tabs)
    with pytest.raises(ValueError):
        tabs.move_page(second, 99)
    with pytest.raises(TypeError):
        tabs.add_page(select="yes")
    app.dispose()


def test_tabs_mounted_as_fragment_can_receive_more_page_fragments(scene):
    app, layout, *_ = scene
    local = ui.Tabs(parent=layout, fill_height=True)
    app.flush()
    with local.add_page("After mounting", closable=True) as page:
        field = ui.Input(text="Page in the second fragment")
    app.flush()
    pump()
    assert local.current is page and field.native.isVisible()
    native = field.native
    with local.add_page("Other", select=False):
        ui.Text("Second page")
    app.flush()
    assert field.native is native and field.get("text") == "Page in the second fragment"
    local.remove()
    pump()


def test_close_shortcut_can_be_changed_or_disabled(scene):
    app, layout, tabs, first, second, field, other = scene
    tabs.set(index=1, close_shortcut="")
    other.native.forceActiveFocus()
    key(app.native, Qt.Key.Key_W, Qt.KeyboardModifier.ControlModifier, "w")
    pump()
    assert not second._removed
    tabs.set(close_shortcut="Ctrl+Shift+W")
    key(app.native, Qt.Key.Key_W, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier, "W")
    pump()
    assert second._removed


def test_document_workspace_confirms_dirty_close_and_preserves_other_documents(scene):
    from examples.showcase import DocumentsDemo

    app, *_ = scene
    with ui.Window(parent=app, width=900, height=700) as window:
        with ui.Column(padding=24, fill_height=True):
            demo = DocumentsDemo(fill_height=True)
    window.open()
    pump()
    page = demo.tabs.current
    editor = demo.documents[page]["editor"]
    native = editor.native
    native.setProperty("text", "Unsaved changes")
    assert demo.documents[page]["dirty"]
    assert demo.tabs.request_close(0)
    assert demo.confirmation.get("opened")
    demo.confirmation.native.reject()
    assert not page._removed and editor.native is native
    assert editor.get("text") == "Unsaved changes"
    demo.save_current()
    assert not demo.documents[page]["dirty"]
    demo.tabs.request_close(0)
    assert page._removed and not demo.confirmation.get("opened")
    page = demo.add_document()
    app.flush()
    pump()
    demo.documents[page]["editor"].native.setProperty("text", "Discard")
    demo.tabs.request_close(demo.tabs.get("index"))
    assert demo.confirmation.get("opened")
    demo.confirmation.native.accept()
    assert page._removed and len(demo.tabs.children) == 1
    window.remove()
    pump()

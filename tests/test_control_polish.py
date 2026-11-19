# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Real input/popup interaction and contrast on tinted status surfaces."""

import pytest
from PySide6.QtCore import QObject, Qt, QCoreApplication, QEvent
from PySide6.QtGui import QKeyEvent, QAccessible
import aurora_ui as ui
from aurora_ui.theme import palette, contrast_ratio, _tinted
from tests.test_columns import pump
from tests.test_menus import click
from tests.test_data_windows import messages as messages
from tests.test_data_windows import visual


@pytest.mark.parametrize("kind", [ui.Input, ui.TextArea])
def test_clear_field_preserves_binding_focus_and_single_event(qt, messages, kind):
    events = []
    app = ui.App(reduced_motion=True)
    with app:
        with ui.Column(fill_height=True):
            field = kind(
                text="Initial text", icon="search", clearable=True, accessible_name="Search", on_input=events.append
            )
    try:
        app.build()
        pump()
        button = field.native.findChild(QObject, f"input_clear_{field._uid}")
        assert button.isVisible()
        accessible = QAccessible.queryAccessibleInterface(button)
        assert accessible.text(QAccessible.Text.Name) == "Clear text"
        click(app.native, button, Qt.MouseButton.LeftButton)
        assert field.get("text") == ""
        assert events == [""]
        assert field.native.property("activeFocus")
        assert not button.isVisible()
        # Writing through Python must still update the original QML binding.
        field.set(text="Updated from Python")
        assert field.native.property("text") == "Updated from Python"
        assert button.isVisible()
        assert events == [""]
        field.set(read_only=True)
        assert not button.isVisible()
        field.set(read_only=False, clearable=False)
        assert not button.isVisible()
    finally:
        app.dispose()


def test_invalid_field_adornments_are_rejected_atomically(qt):
    field = ui.Input()
    before = field.state
    with pytest.raises(ValueError):
        field.set(text="Bad change", icon="not-a-real-icon")
    assert field.state == before
    with pytest.raises(TypeError):
        field.set(clearable=1)
    assert field.state == before
    field.deleteLater()


@pytest.mark.parametrize("theme", ["dark", "light"])
def test_select_popup_keeps_mouse_keyboard_and_plain_text(qt, messages, theme):
    selected = []
    app = ui.App(theme=theme, reduced_motion=True)
    with app:
        with ui.Column(padding=24, fill_height=True):
            choice = ui.Select(items=["First", "<b>Literal text</b>", "Third"], on_select=selected.append)
            ui.Spacer()
    try:
        app.build()
        pump()
        click(app.native, choice.native, Qt.MouseButton.LeftButton)
        popup = choice.native.findChild(QObject, f"select_popup_{choice._uid}")
        assert popup.property("visible")
        option = visual(popup.property("contentItem"), f"select_option_{choice._uid}_1")
        assert option is not None
        click(app.native, option, Qt.MouseButton.LeftButton)
        assert choice.get("index") == 1
        assert selected == [1]
        assert not popup.property("visible")
        assert choice.focus()
        for kind in (QEvent.Type.KeyPress, QEvent.Type.KeyRelease):
            QCoreApplication.sendEvent(app.native, QKeyEvent(kind, Qt.Key.Key_Down, Qt.KeyboardModifier.NoModifier))
        assert choice.get("index") == 2
        assert selected == [1, 2]
        app.set(text_scale=2, density="compact")
        pump()
        assert choice.native.height() >= 52
    finally:
        app.dispose()


@pytest.mark.parametrize("theme", ["dark", "light"])
@pytest.mark.parametrize("high_contrast", [False, True])
def test_status_text_contrasts_with_tinted_default_surfaces(theme, high_contrast):
    colors = palette(theme, high_contrast=high_contrast)
    for tone, color in [
        ("info", colors["accent"]),
        ("success", colors["success"]),
        ("warning", colors["warning"]),
        ("danger", colors["danger"]),
    ]:
        for background in ("bg", "surface", "field", "raised"):
            assert contrast_ratio(colors[tone + "_text"], _tinted(colors[background], color)) >= 4.5


def test_long_select_popup_stays_inside_small_window(qt, messages):
    app = ui.App(width=560, height=480, reduced_motion=True, text_scale=1.5)
    with app:
        with ui.Column(padding=16, fill_height=True):
            ui.Spacer()
            choice = ui.Select(items=[f"Choice {i}" for i in range(80)], accessible_name="Long selection")
    try:
        app.build()
        pump()
        click(app.native, choice.native, Qt.MouseButton.LeftButton)
        popup = choice.native.findChild(QObject, f"select_popup_{choice._uid}")
        content = popup.property("contentItem")
        from PySide6.QtCore import QPointF

        position = content.mapToScene(QPointF(0, 0))
        assert position.y() >= 0
        assert position.y() + content.height() <= app.native.height()
        assert popup.property("height") <= 320
        for code in (Qt.Key.Key_End, Qt.Key.Key_Return):
            for kind in (QEvent.Type.KeyPress, QEvent.Type.KeyRelease):
                QCoreApplication.sendEvent(app.native, QKeyEvent(kind, code, Qt.KeyboardModifier.NoModifier))
        assert choice.get("index") == 79
        assert not popup.property("visible")
    finally:
        app.dispose()


@pytest.mark.parametrize("theme", ["dark", "light"])
def test_rendered_badges_and_alerts_have_readable_text(qt, messages, theme):
    app = ui.App(theme=theme, reduced_motion=True)
    labels = []
    with app:
        with ui.Column(fill_height=True):
            with ui.Card():
                for tone in ("info", "success", "warning", "error"):
                    labels.append(ui.Badge(tone, tone=tone))
                    labels.append(ui.Alert(tone, tone=tone))
    try:
        app.build()
        pump()
        background = app.themeColors["surface"]
        for label in labels:
            ink = label.native.property("color").name()
            tint = label.native.property("toneColor").name()
            assert contrast_ratio(ink, _tinted(background, tint)) >= 4.5
    finally:
        app.dispose()


def test_clear_handler_can_remove_its_field_and_open_select_can_be_removed(qt, messages):
    app = ui.App(reduced_motion=True)
    with app:
        with ui.Column() as layout:
            field = ui.Input(text="Temporary", clearable=True, icon="search")
            choice = ui.Select(items=["First", "Second"])
    field.on("input", lambda value: field.remove())
    try:
        app.build()
        pump()
        button = field.native.findChild(QObject, f"input_clear_{field._uid}")
        click(app.native, button, Qt.MouseButton.LeftButton)
        pump()
        assert field.owner is None
        click(app.native, choice.native, Qt.MouseButton.LeftButton)
        choice.remove()
        pump()
        assert not layout.children
    finally:
        app.dispose()

# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Theme, focus, large-text layout and accessible chart behavior."""

import pytest
from PySide6.QtCore import QObject
from PySide6.QtGui import QColor, QImage
import aurora_ui as ui
from aurora_ui.theme import contrast_ratio, foreground, palette
from tests.test_columns import pump
from tests.test_data_windows import visual


@pytest.mark.parametrize("theme", ["dark", "light"])
@pytest.mark.parametrize("contrast", [False, True])
def test_builtin_semantic_text_contrast(theme, contrast):
    colors = palette(theme, high_contrast=contrast)
    for text in ("text", "muted", "link"):
        for background in ("bg", "surface", "field"):
            assert contrast_ratio(colors[text], colors[background]) >= 4.5
    for background in ("#8b7cf8", "#171333", "#f4df12", "#ed718b"):
        assert contrast_ratio(foreground(background), background) >= 4.5


def test_invalid_design_change_is_atomic():
    app = ui.App()
    before = app.state
    try:
        with pytest.raises(ValueError):
            app.set(theme="light", text_scale=0)
        assert app.state == before
        with pytest.raises(ValueError):
            app.configure_design(unknown_token=10)
        assert app.state == before
    finally:
        app.dispose()


def test_accessibility_audit_covers_tables_trees_dialogs_and_custom_qml():
    app = ui.App()
    app.register_qml_component("Meter", "implicitWidth: 80; implicitHeight: 24")
    model = ui.TableModel(["Name"], [["Alpha"]], types=[str], parent=app)
    with app:
        with ui.Column():
            ui.DataTable(model=model)
            ui.Tree(nodes=[{"id": "root", "text": "Root"}])
            ui.QMLComponent("Meter")
            ui.Dialog(title="Confirm")
    missing = [issue["component"] for issue in app.audit_accessibility() if issue["kind"] == "missing_name"]
    assert missing == ["data_table", "tree", "qml_component"]
    app.dispose()


def test_table_tree_and_dialog_accessible_names_and_keyboard_focus(qt):
    from PySide6.QtCore import QCoreApplication, QEvent, Qt
    from PySide6.QtGui import QAccessible, QKeyEvent

    def key_click(item, key):
        for event_type in (QEvent.Type.KeyPress, QEvent.Type.KeyRelease):
            QCoreApplication.sendEvent(item, QKeyEvent(event_type, key, Qt.KeyboardModifier.NoModifier))

    model = ui.TableModel(["Name"], [["Alpha"], ["Beta"]], types=[str])
    app = ui.App()
    with app:
        with ui.Column(fill_width=True, fill_height=True):
            ui.Input(accessible_name="Filter")
            table = ui.DataTable(model=model, accessible_name="Product table", fill_height=True)
            tree = ui.Tree(
                columns=["Name", "Status"],
                nodes=[
                    {
                        "id": "root",
                        "values": ["Projects", "Active"],
                        "children": [
                            {"id": "first", "values": ["Aurora", "Ready"]},
                            {"id": "second", "values": ["Manual", "Draft"]},
                        ],
                    }
                ],
                accessible_name="Project tree",
                fill_height=True,
            )
        dialog = ui.Dialog(title="Review changes")
        with dialog:
            ui.Input(placeholder="Comment")
    try:
        app.build()
        pump()
        table_view = table.native.findChild(QObject, "aurora_data_table")
        tree_view = tree.native.findChild(QObject, "aurora_tree_view")
        assert QAccessible.queryAccessibleInterface(table_view).text(QAccessible.Text.Name) == "Product table"
        assert QAccessible.queryAccessibleInterface(tree_view).text(QAccessible.Text.Name) == "Project tree"
        assert table_view.property("activeFocusOnTab") is True
        assert tree_view.property("activeFocusOnTab") is True
        table.select_rows([0])
        table_view.forceActiveFocus()
        pump()
        assert table_view.hasActiveFocus()
        key_click(app.native, Qt.Key.Key_Down)
        pump()
        assert table.get("index") == 1
        tree.select("root")
        tree_view.forceActiveFocus()
        key_click(app.native, Qt.Key.Key_Right)
        pump()
        key_click(app.native, Qt.Key.Key_Down)
        pump()
        assert tree.get("selected_id")
        dialog.open()
        pump(100)
        dialog_header = dialog.native.property("header")
        dialog_interface = QAccessible.queryAccessibleInterface(dialog_header)
        assert dialog_interface is not None
        assert dialog_interface.text(QAccessible.Text.Name) == "Review changes"
    finally:
        app.dispose()


def test_focus_scaling_chart_and_persisted_design(qt, tmp_path):
    app = ui.App()
    model = ui.TableModel(["Name"], [["Alpha"]], types=[str], parent=app)
    with app:
        with ui.Column(fill_height=True):
            field = ui.Input(accessible_name="Your name")
            table = ui.DataTable(model=model, fill_height=True)
            chart = ui.Chart(title="Large text", series=[{"values": [1, 2, 3]}], height=220)
    try:
        assert not field.focus()
        app.build()
        pump()
        assert field.focus()
        field.set(enabled=False)
        assert not field.focus()
        app.set(text_scale=2, high_contrast=True, density="compact")
        pump()
        surface = chart.native.findChild(QObject, "aurora_chart_surface")
        assert surface.property("textScale") == 2
        cell = visual(table.native, "data_cell_0_0")
        assert cell is not None
        assert cell.property("height") >= 52
        settings = ui.Settings(tmp_path / "preferences.json")
        app.save_state(settings)
        assert settings.get("ui")["appearance"]["text_scale"] == 2
        assert settings.get("ui")["appearance"]["high_contrast"] is True
        destination = chart.export_png(tmp_path / "chart.png")
        image = QImage(str(destination))
        assert not image.isNull()
        assert image.pixelColor(0, 0) == QColor(app.themeColors["surface"])
        with pytest.raises(ValueError):
            chart.set(point_index=True)
    finally:
        app.dispose()


@pytest.mark.parametrize("accent", ["#808080", "#8b7cf8", "#f0db20", "#161a38"])
def test_primary_button_ink_tracks_hover_and_pressed_background(qt, accent):
    app = ui.App(accent=accent, reduced_motion=True)
    with app:
        with ui.Column():
            button = ui.Button("Contrast test")
    try:
        app.build()
        pump()
        label = button.native.findChild(QObject, "aurora_button_label")
        assert label is not None
        for down in (False, True, False):
            button.native.setProperty("down", down)
            pump()
            background = button.native.property("background").property("color")
            ink = label.property("color")
            assert contrast_ratio(ink.name(), background.name()) >= 4.5
    finally:
        app.dispose()


def test_styled_spinbox_keeps_native_keyboard_behavior(qt):
    from PySide6.QtCore import QCoreApplication, QEvent, Qt
    from PySide6.QtGui import QKeyEvent

    values = []
    app = ui.App(reduced_motion=True)
    with app:
        with ui.Column():
            spin = ui.SpinBox(value=5, accessible_name="Quantity", on_change=values.append)
    try:
        app.build()
        pump()
        assert spin.focus()
        for kind in (QEvent.Type.KeyPress, QEvent.Type.KeyRelease):
            QCoreApplication.sendEvent(app.native, QKeyEvent(kind, Qt.Key.Key_Up, Qt.KeyboardModifier.NoModifier))
        assert spin.get("value") == 6
        assert values == [6]
        app.set(text_scale=2)
        pump()
        assert spin.native.height() >= 52
    finally:
        app.dispose()

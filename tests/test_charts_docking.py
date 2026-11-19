# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Charts share a renderer with export; dock panels keep live controls."""

import pytest
from PySide6.QtCore import QObject, QPointF, QCoreApplication, QEvent
from PySide6.QtGui import QImage, QMouseEvent
from PySide6.QtCore import Qt
import aurora_ui as ui
from tests.test_data_windows import messages as messages
from tests.test_columns import pump


@pytest.mark.parametrize("kind", ["line", "bar", "pie"])
def test_chart_render_export_update_and_point_context(qt, messages, tmp_path, kind):
    app = ui.App()
    events = []
    with app:
        with ui.Column(fill_height=True):
            chart = ui.Chart(
                chart_type=kind,
                title="Results",
                categories=["Jan", "Feb", "Mar"],
                series=[{"name": "Sales", "values": [12, 24, 18]}],
                fill_height=True,
                on_point=events.append,
            )
    try:
        app.build()
        pump(100)
        surface = chart.native.findChild(QObject, "aurora_chart_surface")
        assert len(surface._hits) == 3
        path, series, index = surface._hits[1]
        point = path.pointAtPercent(0.5) if kind == "pie" else path.boundingRect().center()
        if kind == "pie":
            point = (point + path.boundingRect().center()) / 2
        hit = surface._hit(point)
        assert hit is not None
        scene = surface.mapToScene(point)
        for event, button, buttons in (
            (QEvent.Type.MouseButtonPress, Qt.LeftButton, Qt.LeftButton),
            (QEvent.Type.MouseButtonRelease, Qt.LeftButton, Qt.NoButton),
        ):
            QCoreApplication.sendEvent(
                app.native,
                QMouseEvent(
                    event, scene, QPointF(app.native.mapToGlobal(scene.toPoint())), button, buttons, Qt.NoModifier
                ),
            )
        assert events and events[-1] == chart.point(*hit)
        exported = chart.export_png(tmp_path / (kind + ".png"), width=640, height=360)
        image = QImage(str(exported))
        assert image.width() == 640 and image.height() == 360
        assert len({image.pixelColor(x, y).name() for x in range(20, 620, 20) for y in range(20, 340, 20)}) > 3
        chart.set(series=[{"name": "Sales", "values": [8, 4, 9]}])
        app.set(theme="light")
        pump()
        assert surface._colors["surface"] == "#ffffff"
        assert chart.point(0, 0)["value"] == 8
        before = chart.state
        with pytest.raises(ValueError):
            chart.set(series=[{"values": [1, float("nan"), 2]}])
        assert chart.state == before
    finally:
        app.dispose()


def test_empty_charts_dynamic_mount_and_invalid_ranges(qt, messages, tmp_path):
    app = ui.App()
    with app:
        column = ui.Column(fill_height=True)
    try:
        app.build()
        chart = ui.Chart(parent=column, chart_type="pie", series=[{"values": [0, 0]}])
        app.flush()
        pump()
        surface = chart.native.findChild(QObject, "aurora_chart_surface")
        assert surface._hits == []
        with pytest.raises(ValueError):
            chart.set(series=[{"values": [-1, 2]}])
        with pytest.raises(ValueError):
            chart.export_png(tmp_path / "bad.png", width=1)
        chart.remove()
        pump()
    finally:
        app.dispose()


def test_dock_move_detach_close_restore_and_preferences_preserve_fields(qt, messages, tmp_path):
    app = ui.App()
    with app:
        with ui.DockArea(name="workspace") as area:
            with ui.DockPanel(name="editor", title="Editor", area="center") as editor:
                field = ui.Input(text="Keep this text")
            with ui.DockPanel(name="tools", title="Tools") as tools:
                ui.Text("Tools")
    try:
        app.build()
        pump()
        original = field.native
        editor.dock("right")
        pump()
        assert editor.native.parentItem().objectName() == f"dock_slot_right_{area._uid}"
        editor.detach()
        pump()
        floating = editor.native.findChild(QObject, "aurora_dock_window")
        assert floating.isVisible() and field.native.window() is floating
        floating.resize(640, 460)
        pump()
        floating.close()
        pump()
        assert not editor.get("floating") and field.native.window() is app.native
        assert field.native is original and field.get("text") == "Keep this text"
        assert editor.get("floating_width") == 640 and editor.get("floating_height") == 460
        tools.close()
        assert not tools.get("opened")
        snapshot = area.save_layout()
        editor.dock("bottom")
        tools.open()
        area.restore_layout(snapshot)
        pump()
        assert editor.get("area") == "right" and not tools.get("opened")
        settings = ui.Settings(tmp_path / "layout.json")
        app.save_state(settings)
        editor.dock("left")
        app.restore_state(settings)
        pump()
        assert editor.get("area") == "right"
        before = area.save_layout()
        with pytest.raises(ValueError):
            area.restore_layout({"editor": {"area": "top"}, "tools": {"area": "invalid"}})
        assert area.save_layout() == before
        editor.detach()
        pump()
        app.close()
        pump()
        assert not floating.isVisible() and not app.native.isVisible()
    finally:
        app.dispose()


def test_dynamic_dock_panel_and_scene_drop_coordinates(qt, messages):
    app = ui.App()
    with app:
        area = ui.DockArea()
    try:
        app.build()
        with ui.DockPanel(parent=area, name="dynamic", area="left") as panel:
            field = ui.Input(text="Dynamic")
        app.flush()
        pump()
        point = area.native.mapToGlobal(QPointF(area.native.width() * 0.9, area.native.height() * 0.5))
        panel.dropAt(point.x(), point.y())
        pump()
        assert panel.get("area") == "right"
        panel.detach()
        pump()
        floating = field.native.window()
        panel.remove()
        pump()
        import shiboken6

        assert not shiboken6.isValid(floating) and not area.children
    finally:
        app.dispose()


def test_workbench_filters_charts_history_and_restored_panels(qt, messages, tmp_path):
    from examples.workbench import create_app

    app = create_app(tmp_path / "settings.json")
    try:
        app.build()
        pump(100)
        demo = next(node for node in app.walk() if node.get("name") == "workbench_demo")
        demo.minimum.set(value=25)
        demo.maximum.set(value=50)
        demo.active_only.set(checked=True)
        demo.apply_filters()
        expected = [r for r in demo.model.rows if r[2] and 25 <= r[4] <= 50]
        assert demo.table.qt_model.rowCount() == len(expected)
        assert demo.summary.get("text").startswith(f"{len(expected)} products")
        demo.table.edit(0, 4, 44)
        assert demo.model.row(0)[4] == 44 and demo.history.can_undo
        demo.history.undo()
        assert demo.model.row(0)[4] == 3
        demo.chart_picker.set(index=2)
        demo.refresh_charts()
        assert demo.chart.get("chart_type") == "pie"
        assert sum(demo.chart.get("series")[0]["values"]) == len(expected)
        demo.chart_panel.dock("bottom")
        app.close()
        pump()
    finally:
        app.dispose()
    restored = create_app(tmp_path / "settings.json")
    try:
        restored.build()
        pump()
        demo = next(node for node in restored.walk() if node.get("name") == "workbench_demo")
        assert demo.chart_panel.get("area") == "bottom"
        assert demo.table.qt_model.rowCount() == 24 and not demo.history.can_undo
    finally:
        restored.dispose()

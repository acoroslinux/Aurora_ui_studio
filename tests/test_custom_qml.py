# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Application-local QML components keep Python state typed and live."""

import pytest
import aurora_ui as ui


METER_SOURCE = """property real value
property string label
implicitWidth: 180
implicitHeight: 40
Text { anchors.fill: parent; text: label + String(value) }
"""


def test_registered_qml_component_builds_and_tracks_python_state(qt):
    app = ui.App()
    app.register_qml_component(
        "TestMeter", METER_SOURCE, properties={"value": 0.0, "label": ""}
    )
    with app:
        with ui.Column(fill_width=True, fill_height=True):
            meter = ui.QMLComponent("TestMeter", value=22.5, label="Ready ")
    try:
        app.build()
        assert meter.native is not None
        assert meter.native.property("value") == 22.5
        assert meter.native.property("label") == "Ready "
        meter.set(value=37.5)
        app.flush()
        assert meter.native.property("value") == 37.5
        meter.set(opacity=0.5)
        assert meter.get("opacity") == 0.5
        assert meter._qml_root is not None
    finally:
        app.dispose()


def test_registered_qml_component_can_mount_after_build(qt):
    app = ui.App()
    app.register_qml_component("TestMeter", METER_SOURCE, properties={"value": 0.0, "label": ""})
    with app:
        column = ui.Column(fill_width=True, fill_height=True)
    try:
        app.build()
        meter = ui.QMLComponent("TestMeter", parent=column, value=48.0, label="Mounted ")
        app.flush()
        assert meter._built
        assert meter.native.property("value") == 48.0
        meter.set(value=50.0)
        app.flush()
        assert meter.native.property("value") == 50.0
    finally:
        app.dispose()


def test_qml_registration_and_property_validation(qt):
    app = ui.App()
    with pytest.raises(ValueError, match="uppercase"):
        app.register_qml_component("notAType", METER_SOURCE)
    with pytest.raises(ValueError, match="imports"):
        app.register_qml_component("TestMeter", METER_SOURCE, imports=("QtQuick.Controls; Qt.quit()",))
    with pytest.raises(ValueError, match="on_.*callback"):
        app.register_qml_component("TestMeter", METER_SOURCE, properties={"on_click": ""})
    app.register_qml_component("TestMeter", METER_SOURCE, properties={"value": 0.0, "label": ""})
    with pytest.raises(ValueError, match="already registered"):
        app.register_qml_component("TestMeter", METER_SOURCE)
    with app:
        with ui.Column():
            meter = ui.QMLComponent("TestMeter", value=1.0, label="")
    with pytest.raises(TypeError, match="same JSON type"):
        meter.set(value="wrong type")
    with pytest.raises(TypeError, match="unknown properties"):
        ui.QMLComponent("TestMeter", parent=app, unsupported=True)
    with pytest.raises(ValueError, match="not registered"):
        ui.QMLComponent("MissingType", parent=app)
    with pytest.raises(TypeError, match="parent must be"):
        ui.QMLComponent("TestMeter", parent=object())

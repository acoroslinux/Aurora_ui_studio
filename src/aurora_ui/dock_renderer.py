# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Dock region layouts; visual reparenting preserves the component tree and state."""


def render_dock(node, i, common, children, workspace):
    n = f"n{i}"
    if node.kind == "dock_area":

        def slot(area, horizontal=False):
            preferred = "Width" if horizontal else "Height"
            size = "dock_width" if horizontal else "dock_height"
            fill = "SplitView.fillWidth: true; SplitView.fillHeight: true" if area == "center" else ""
            return f"""Item {{ id: region_{area}{i}
visible: {"true" if area == "center" else f"slot_{area}{i}.children.some(function(item) {{ return item.visible; }})"}
SplitView.preferred{preferred}: slot_{area}{i}.children.length ? slot_{area}{i}.children[0].auroraModel.state.{size} : 180
SplitView.minimum{preferred}: 100
{fill}
ColumnLayout {{ id: slot_{area}{i}; objectName: "dock_slot_{area}_{i}"; anchors.fill: parent; spacing: {n}.state.gap }}
}}"""

        return f"""Item {{ {common}
function slot(area) {{
    if (area === "left") return slot_left{i}; if (area === "right") return slot_right{i};
    if (area === "top") return slot_top{i}; if (area === "bottom") return slot_bottom{i}; return slot_center{i};
}}
SplitView {{ anchors.fill: parent; orientation: Qt.Vertical
handle: Rectangle {{ implicitWidth: 7; implicitHeight: 7; color: SplitHandle.pressed ? t.accent : t.border; opacity: SplitHandle.hovered ? 1 : .45 }}
{slot("top")}
SplitView {{ SplitView.fillHeight: true; orientation: Qt.Horizontal
handle: Rectangle {{ implicitWidth: 7; implicitHeight: 7; color: SplitHandle.pressed ? t.accent : t.border; opacity: SplitHandle.hovered ? 1 : .45 }}
{slot("left", True)}
{slot("center", True)}
{slot("right", True)}
}}
{slot("bottom")}
}}
{children}
}}"""
    # Root keeps QObject ownership; only the content's visual parent changes.
    common = common.replace(
        f"visible: {n}.state.visible ?? true",
        f"visible: ({n}.state.visible ?? true) && {n}.state.opened && !{n}.state.floating",
    )
    return f"""Item {{ {common}
property var workspace: {workspace}
parent: workspace.slot({n}.state.area)
implicitWidth: {n}.state.dock_width; implicitHeight: {n}.state.dock_height
Rectangle {{ id: panel_content{i}; objectName: "aurora_dock_content"
parent: {n}.state.floating ? float_window{i}.contentItem : w{i}
anchors.fill: parent; enabled: w{i}.enabled; color: t.surface; border.color: t.border; radius: 10; clip: true
ColumnLayout {{ anchors.fill: parent; spacing: 0
Rectangle {{ Layout.fillWidth: true; implicitHeight: 42; color: dock_drag{i}.active ? t.raised : "transparent"
DragHandler {{ id: dock_drag{i}; target: null
onActiveChanged: if (!active) {{ var point = parent.mapToGlobal(centroid.position); n{i}.dropAt(point.x, point.y); }}
}}
RowLayout {{ anchors.fill: parent; anchors.margins: 6; spacing: 4
Text {{ Layout.fillWidth: true; text: {n}.state.title; color: t.text; font.bold: true; font.pixelSize: t.fontSize - 1; elide: Text.ElideRight; textFormat: Text.PlainText }}
ComboBox {{ objectName: "dock_area_picker"; implicitWidth: 92; implicitHeight: 30
property var areaCodes: ["left", "center", "right", "top", "bottom"]
model: ["Left", "Center", "Right", "Top", "Bottom"]
currentIndex: areaCodes.indexOf({n}.state.area)
onActivated: {n}.dock(areaCodes[currentIndex])
contentItem: Text {{ text: parent.currentText; color: t.muted; verticalAlignment: Text.AlignVCenter; leftPadding: 4 }}
background: Rectangle {{ color: t.field; radius: 5 }}
}}
ToolButton {{ objectName: "dock_detach_button"; text: {n}.state.floating ? "↙" : "↗"; implicitWidth: 28; implicitHeight: 30
Accessible.name: {n}.state.floating ? "Dock panel" : "Detach panel"
onClicked: {{ if ({n}.state.floating) {n}.dock({n}.state.area); else {n}.detach(); }}
contentItem: Text {{ text: parent.text; color: t.link; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }}
}}
ToolButton {{ objectName: "dock_close_button"; text: "×"; implicitWidth: 26; implicitHeight: 30; Accessible.name: "Hide panel"
onClicked: {n}.close()
contentItem: Text {{ text: parent.text; color: t.muted; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }}
}}
}}
}}
ColumnLayout {{ objectName: "body_{i}"; Layout.fillWidth: true; Layout.fillHeight: true
Layout.margins: {n}.state.padding; spacing: {n}.state.gap
{children}
}}
}}
}}
Window {{ id: float_window{i}; objectName: "aurora_dock_window"
title: {n}.state.title; transientParent: window; color: t.bg
flags: Qt.Window | Qt.WindowTitleHint | Qt.WindowSystemMenuHint | Qt.WindowCloseButtonHint | Qt.WindowMinMaxButtonsHint
width: {n}.state.floating_width; height: {n}.state.floating_height
x: {n}.state.float_x; y: {n}.state.float_y
minimumWidth: 240; minimumHeight: 180
visible: {n}.state.floating && {n}.state.opened && ({n}.state.visible ?? true) && window.visible && w{i}.workspace.visible
onClosing: function(event) {{
    if (window.visible && {n}.state.floating && {n}.state.opened) {{ event.accepted = false; {n}.dock({n}.state.area); }}
    else event.accepted = true;
}}
}}
}}"""

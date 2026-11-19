# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Qt Quick palette view; user strings arrive exclusively through model properties."""


def render_palette(i, basic):
    return f"""Popup {{ {basic}
parent: Overlay.overlay
property var previousFocus: null
function focusSearch() {{ search{i}.forceActiveFocus(); search{i}.selectAll(); }}
x: (parent.width - width) / 2
y: Math.max(16, Math.min(80, (parent.height - height) / 2))
width: Math.min(n{i}.state.width, parent.width - 32)
height: Math.min(implicitHeight, parent.height - 32)
modal: true; focus: true; visible: n{i}.state.opened
padding: 20; closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside
Overlay.modal: Rectangle {{ color: "#99000000" }}
background: Rectangle {{ color: t.surface; radius: 18; border.color: t.border }}
onAboutToShow: previousFocus = window.activeFocusItem
onOpened: focusSearch()
onClosed: {{ n{i}.close(); if (previousFocus) previousFocus.forceActiveFocus(); previousFocus = null; }}
Shortcut {{ sequence: n{i}.state.shortcut; context: Qt.WindowShortcut
 enabled: (n{i}.state.enabled ?? true) && (n{i}.state.visible ?? true)
 onActivated: n{i}.open() }}
enter: Transition {{ NumberAnimation {{ property: "opacity"; from: 0; to: 1; duration: n0.state.reduced_motion ? 0 : 100 }} }}
exit: Transition {{ NumberAnimation {{ property: "opacity"; to: 0; duration: 0 }} }}
contentItem: ColumnLayout {{ spacing: 12
Label {{ text: n{i}.state.title; textFormat: Text.PlainText; color: t.text; font.pixelSize: 18; font.bold: true
 Layout.fillWidth: true; elide: Text.ElideRight }}
TextField {{ id: search{i}; objectName: "command_search_{i}"
 Layout.fillWidth: true; implicitHeight: 48
 text: n{i}.state.query; placeholderText: n{i}.state.placeholder
 Accessible.name: n{i}.state.placeholder
 selectByMouse: true; color: t.text; placeholderTextColor: t.muted; font.pixelSize: 15
 padding: 13
 background: Rectangle {{ color: t.field; radius: 10; border.width: 2; border.color: t.link }}
 onTextChanged: {{ if (text !== n{i}.state.query) n{i}.search(text); }}
 Keys.onDownPressed: n{i}.move(1)
 Keys.onUpPressed: n{i}.move(-1)
 Keys.onTabPressed: n{i}.move(1)
 Keys.onBacktabPressed: n{i}.move(-1)
 Keys.onReturnPressed: n{i}.activate(n{i}.state.index)
 Keys.onEnterPressed: n{i}.activate(n{i}.state.index)
}}
ListView {{ id: commands{i}; objectName: "command_results_{i}"
 Layout.fillWidth: true; Layout.fillHeight: true
 implicitHeight: count === 0 ? 88 : Math.min(336, contentHeight)
 clip: true; spacing: 4; model: n{i}.results
 currentIndex: n{i}.state.index; boundsBehavior: Flickable.StopAtBounds
 onCurrentIndexChanged: {{ if (currentIndex >= 0) positionViewAtIndex(currentIndex, ListView.Contain); }}
 ScrollBar.vertical: ScrollBar {{}}
 delegate: ItemDelegate {{ id: entry{i}; required property var modelData; required property int index
 objectName: "command_entry_" + index
 width: commands{i}.width; height: 72; enabled: modelData.enabled
 activeFocusOnTab: false; focusPolicy: Qt.NoFocus
 Accessible.name: modelData.text
 Accessible.description: modelData.description
 opacity: enabled ? 1 : 0.45
 highlighted: index === n{i}.state.index
 onClicked: n{i}.activate(index)
 background: Rectangle {{ radius: 10; color: entry{i}.highlighted || entry{i}.hovered ? t.raised : "transparent"
 border.width: entry{i}.highlighted ? 1 : 0; border.color: t.link }}
 contentItem: RowLayout {{ spacing: 12
 Text {{ visible: entry{i}.modelData.checkable; text: entry{i}.modelData.checked ? "✓" : "○"; color: t.link; font.pixelSize: 18 }}
 ColumnLayout {{ spacing: 3; Layout.fillWidth: true
 Text {{ text: entry{i}.modelData.text; textFormat: Text.PlainText; color: t.text; font.pixelSize: t.fontSize
 font.weight: Font.DemiBold; Layout.fillWidth: true; elide: Text.ElideRight }}
 Text {{ text: entry{i}.modelData.description || entry{i}.modelData.category; textFormat: Text.PlainText
 visible: text.length > 0; color: t.muted; font.pixelSize: t.smallFont; Layout.fillWidth: true; elide: Text.ElideRight }}
 }}
 Text {{ text: entry{i}.modelData.shortcut; textFormat: Text.PlainText; color: t.muted; font.pixelSize: t.captionSize }}
 }}
 }}
 Label {{ anchors.centerIn: parent; visible: commands{i}.count === 0
 text: "No commands found"; color: t.muted; font.pixelSize: t.fontSize }}
}}
Label {{ text: commands{i}.count + (commands{i}.count === 1 ? " command" : " commands") + " · ↑ ↓ select · Enter run · Esc close"; color: t.muted; font.pixelSize: t.captionSize
 Layout.fillWidth: true; elide: Text.ElideRight }}
}}
}}"""

# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Qt model/view controls, compatible with Qt 6.8."""


def render_data(kind, i, common):
    n = f"n{i}"
    if kind == "data_table":
        return f"""Pane {{
{common}
padding: 1
background: Rectangle {{ color: t.field; border.color: t.border; radius: 12 }}
contentItem: ColumnLayout {{ spacing: 1
HorizontalHeaderView {{ id: header{i}; objectName: "aurora_data_header"; Layout.fillWidth: true; implicitHeight: Math.max(t.controlHeight, t.smallFont + 24)
syncView: data{i}; clip: true; resizableColumns: true
movableColumns: {n}.state.movable_columns && data{i}.rows > 0
 delegate: Rectangle {{ required property var display; required property int column
 objectName: "data_header_" + column
 Accessible.role: Accessible.ColumnHeader; Accessible.name: String(display ?? "")
 activeFocusOnTab: true
 Keys.onReturnPressed: {n}.sortColumn(column)
 Keys.onSpacePressed: {n}.sortColumn(column)
 implicitWidth: {n}.state.column_widths[column] ?? 180; implicitHeight: Math.max(t.controlHeight, t.smallFont + 24)
 color: t.surface
 Text {{ anchors.fill: parent; anchors.margins: 12; color: t.muted; font.pixelSize: t.smallFont; font.bold: true
 text: String(parent.display ?? "") + ({n}.state.sort_column === parent.column ? ({n}.state.descending ? " ↓" : " ↑") : "")
 textFormat: Text.PlainText; verticalAlignment: Text.AlignVCenter; elide: Text.ElideRight }}
 TapHandler {{ onTapped: {n}.sortColumn(parent.column) }}
 }}
}}
TableView {{ id: data{i}; objectName: "aurora_data_table"
Layout.fillWidth: true; Layout.fillHeight: true; clip: true; activeFocusOnTab: {n}.state.tab_focus ?? true
keyNavigationEnabled: true
Accessible.role: Accessible.Table; Accessible.name: {n}.state.accessible_name || "Data table"
function fetchIfNeeded() {{
    var state = {n}.load_status;
    if (!state.paged || !state.auto_fetch || state.loading || state.paused || state.error ||
        !visible || !window.visible || height <= 0) return;
    forceLayout();
    if (state.loaded === 0 || (contentHeight > 0 && contentHeight <= contentY + height + 84)) {n}.fetch_more();
}}
Component.onCompleted: {{ Qt.callLater(fetchIfNeeded); Qt.callLater({n}.applyColumnLayout); }}
onRowsChanged: Qt.callLater({n}.applyColumnLayout)
onColumnsChanged: Qt.callLater({n}.applyColumnLayout)
onColumnMoved: function(logical, previous, visual) {{ {n}.nativeColumnMoved(logical, visual); }}
columnWidthProvider: function(visual) {{
    var logical = {n}.visualToLogical(visual);
    if ({n}.state.hidden_columns.indexOf(logical) >= 0) return 0;
    var explicitWidth = explicitColumnWidth(visual);
    return explicitWidth >= 36 ? explicitWidth : ({n}.state.column_widths[logical] ?? 180);
}}
onContentYChanged: Qt.callLater(fetchIfNeeded)
onContentHeightChanged: Qt.callLater(fetchIfNeeded)
onHeightChanged: Qt.callLater(fetchIfNeeded)
onVisibleChanged: Qt.callLater(fetchIfNeeded)
Connections {{ target: {n}; function onLoadStatusChanged() {{ Qt.callLater(data{i}.fetchIfNeeded); }} }}
Connections {{ target: {n}; function onColumnLayoutChanged() {{ Qt.callLater({n}.applyColumnLayout); }} }}
Connections {{ target: window; function onVisibleChanged() {{ Qt.callLater(data{i}.fetchIfNeeded); }} }}
model: {n}.qt_model; selectionModel: {n}.qt_selection
selectionBehavior: TableView.SelectRows
selectionMode: {n}.state.multiple ? TableView.ExtendedSelection : TableView.SingleSelection
resizableColumns: true; columnSpacing: 1; rowSpacing: 1
editTriggers: {n}.state.editable ? TableView.DoubleTapped | TableView.EditKeyPressed : TableView.NoEditTriggers
ScrollBar.vertical: ScrollBar {{}}
ScrollBar.horizontal: ScrollBar {{}}
delegate: Rectangle {{ id: cell{i}
required property var display; required property var model
required property int row; required property int column
required property bool selected; required property bool current; required property bool editing
property bool auroraPooled: false
TableView.onPooled: auroraPooled = true
TableView.onReused: auroraPooled = false
property var config: {n}.state.column_cells[column] ?? ({{}})
property string cellType: config.type ?? "text"
objectName: "data_cell_" + row + "_" + column
Accessible.role: Accessible.Cell
Accessible.name: {n}.columnLabel(column) + ": " + String(display ?? "")
Accessible.selected: selected
implicitWidth: {n}.state.column_widths[column] ?? 180; implicitHeight: Math.max(t.rowHeight, t.fontSize + 24)
color: selected ? t.raised : (row % 2 ? t.surface : t.field)
border.width: current && data{i}.activeFocus ? 2 : 0; border.color: t.focus
Text {{ anchors.fill: parent; anchors.margins: 12; visible: !cell{i}.editing && cell{i}.cellType === "text"
text: String(cell{i}.display ?? ""); textFormat: Text.PlainText; color: t.text; font.pixelSize: t.fontSize - 1
verticalAlignment: Text.AlignVCenter; elide: Text.ElideRight }}
CheckBox {{ objectName: "data_checkbox_" + cell{i}.row + "_" + cell{i}.column
anchors.centerIn: parent; visible: cell{i}.cellType === "checkbox"
Accessible.name: String({n}.state.column_cells.length ? "Select " + cell{i}.display : cell{i}.display)
checked: Boolean(cell{i}.display)
enabled: {n}.state.editable && {n}.canEdit(cell{i}.row, cell{i}.column)
onToggled: {{
    {n}.editProxy(cell{i}.row, cell{i}.column, checked);
    checked = Qt.binding(function() {{ return Boolean(cell{i}.display); }});
}}
}}
ComboBox {{ objectName: "data_select_" + cell{i}.row + "_" + cell{i}.column
anchors.fill: parent; anchors.margins: 3; visible: cell{i}.cellType === "select"
model: cell{i}.config.items ?? []; currentIndex: model.indexOf(String(cell{i}.display ?? ""))
displayText: String(cell{i}.display ?? ""); Accessible.name: displayText
 enabled: {n}.state.editable && {n}.canEdit(cell{i}.row, cell{i}.column)
onActivated: {{
    {n}.editProxy(cell{i}.row, cell{i}.column, currentText);
    currentIndex = Qt.binding(function() {{ return model.indexOf(String(cell{i}.display ?? "")); }});
}}
contentItem: Text {{ text: parent.displayText; color: t.text; leftPadding: 8; verticalAlignment: Text.AlignVCenter; elide: Text.ElideRight }}
background: Rectangle {{ color: t.surface; radius: 6; border.color: t.border }}
}}
ProgressBar {{ objectName: "data_progress_" + cell{i}.row + "_" + cell{i}.column
anchors.verticalCenter: parent.verticalCenter; anchors.left: parent.left; anchors.right: parent.right; anchors.margins: 12
visible: cell{i}.cellType === "progress"; from: cell{i}.config.minimum ?? 0; to: cell{i}.config.maximum ?? 100
value: Number(cell{i}.display) || 0; Accessible.name: String(cell{i}.display ?? "")
background: Rectangle {{ implicitHeight: 8; radius: 4; color: t.border }}
contentItem: Item {{ implicitHeight: 8
Rectangle {{ width: parent.width * parent.parent.visualPosition; height: parent.height; radius: 4; color: t.link }} }}
}}
Image {{ objectName: "data_image_" + cell{i}.row + "_" + cell{i}.column
anchors.fill: parent; anchors.margins: 4; visible: cell{i}.cellType === "image"
source: cell{i}.cellType === "image" ? {n}.cellImageSource(String(cell{i}.display ?? "")) : ""
fillMode: Image.PreserveAspectFit; asynchronous: true; Accessible.name: String(cell{i}.display ?? "")
}}
Button {{ objectName: "data_button_" + cell{i}.row + "_" + cell{i}.column
anchors.fill: parent; anchors.margins: 4; visible: cell{i}.cellType === "button"
text: cell{i}.config.text ?? "Open"; onClicked: {n}.activateCell(cell{i}.row, cell{i}.column)
contentItem: Text {{ text: parent.text; color: t.link; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter; elide: Text.ElideRight }}
background: Rectangle {{ radius: 6; color: t.raised; border.color: t.border }}
}}
TableView.editDelegate: TextField {{ objectName: "data_editor"; text: String(cell{i}.display ?? ""); color: t.text
selectByMouse: true; padding: 10; Component.onCompleted: selectAll()
background: Rectangle {{ color: t.surface; border.color: t.link; border.width: 2 }}
TableView.onCommit: cell{i}.model.edit = text
}}
}}
Label {{ anchors.centerIn: parent; visible: data{i}.rows === 0 || ({n}.state.hidden_columns.length === data{i}.columns && data{i}.columns > 0)
text: {n}.state.hidden_columns.length === data{i}.columns && data{i}.columns > 0 ? "No visible columns" : ({n}.load_status.loading ? "Loading…" : ({n}.load_status.error ? "Could not load data" : "No results")); color: t.muted }}
}}
RowLayout {{ visible: {n}.load_status.paged; Layout.fillWidth: true; Layout.margins: 10
Label {{ Layout.fillWidth: true; color: t.muted; font.pixelSize: t.smallFont
text: {n}.load_status.loaded + " loaded" + ({n}.load_status.retained < {n}.load_status.loaded ? " · " + {n}.load_status.retained + " retained" : "") + ({n}.load_status.total !== null && {n}.load_status.total !== undefined ? " of " + {n}.load_status.total : "") + ({n}.load_status.loading ? " · Loading…" : ({n}.load_status.paused ? " · Paused" : "")) }}
Button {{ objectName: "load_more_button"; visible: {n}.load_status.has_more; enabled: !{n}.load_status.loading
text: {n}.load_status.error ? "Try again" : ({n}.load_status.paused ? "Resume" : "Load more")
onClicked: {n}.load_more()
contentItem: Text {{ text: parent.text; color: parent.enabled ? t.accent : t.muted; font.pixelSize: t.smallFont
horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }}
background: Rectangle {{ implicitWidth: 130; implicitHeight: 34; radius: 8; color: t.surface; border.color: t.border }}
}}
}}
Label {{ Layout.fillWidth: true; visible: text.length > 0; text: {n}.state.error || {n}.load_status.error
color: t.danger; padding: 10; wrapMode: Text.Wrap; textFormat: Text.PlainText }}
}}
}}"""
    return f"""Pane {{
{common}
padding: 4
background: Rectangle {{ color: t.field; border.color: t.border; radius: 12 }}
contentItem: ColumnLayout {{ spacing: 0
HorizontalHeaderView {{ id: tree_header{i}; objectName: \"aurora_tree_header\"; syncView: tree{i}; clip: true
Layout.fillWidth: true; Layout.minimumWidth: 220; implicitHeight: 34
delegate: Rectangle {{ implicitWidth: 140; implicitHeight: 34; color: t.surface
border.color: t.border
Text {{ anchors.fill: parent; anchors.leftMargin: 12; text: display; color: t.muted
font.pixelSize: t.smallFont; font.bold: true; verticalAlignment: Text.AlignVCenter
elide: Text.ElideRight }}
}}
}}
TreeView {{ id: tree{i}; objectName: "aurora_tree_view"
Layout.fillWidth: true; Layout.fillHeight: true; Layout.minimumWidth: 220; implicitWidth: 320; clip: true
activeFocusOnTab: {n}.state.tab_focus ?? true
keyNavigationEnabled: true
Accessible.role: Accessible.Tree; Accessible.name: {n}.state.accessible_name || ("Tree: " + {n}.column_names.join(", "))
Accessible.description: "Use the arrow keys to navigate, and Left or Right to collapse or expand a node."
model: {n}.qt_model; selectionModel: {n}.qt_selection
selectionBehavior: TableView.SelectRows; selectionMode: TableView.SingleSelection
columnWidthProvider: function(column) {{
if ({n}.column_count <= 1) return Math.max(220, width)
return column === 0 ? Math.max(220, width * 0.42) : Math.max(120, width * 0.58 / ({n}.column_count - 1))
}}
editTriggers: {n}.state.editable ? TableView.DoubleTapped | TableView.EditKeyPressed : TableView.NoEditTriggers
ScrollBar.vertical: ScrollBar {{}}
delegate: TreeViewDelegate {{ id: entry{i}
required property string nodeId
required property int column
objectName: "tree_node_" + nodeId + "_" + column
implicitWidth: 140; implicitHeight: Math.max(t.rowHeight, t.fontSize + 20)
text: String(model.display ?? ""); indentation: 18; leftMargin: 12; rightMargin: 12
Accessible.role: column === 0 ? Accessible.TreeItem : Accessible.Cell
Accessible.name: column === 0 ? entry{i}.text : ({n}.column_names[column] + ": " + entry{i}.text)
Accessible.selected: selected
leftPadding: column === 0 ? leftMargin + (depth + 1) * indentation : leftMargin
contentItem: Text {{ text: entry{i}.text; textFormat: Text.PlainText; color: t.text
font.pixelSize: t.fontSize; visible: !entry{i}.editing; verticalAlignment: Text.AlignVCenter; elide: Text.ElideRight }}
TableView.editDelegate: TextField {{ objectName: "tree_editor"; text: String(entry{i}.model.edit ?? entry{i}.model.display)
color: t.text; selectByMouse: true; padding: 8; Component.onCompleted: selectAll()
background: Rectangle {{ color: t.surface; border.width: 2; border.color: t.link }}
TableView.onCommit: entry{i}.model.edit = text
}}
background: Rectangle {{ color: entry{i}.selected ? t.raised : (entry{i}.hovered ? t.surface : "transparent"); radius: 7
border.width: entry{i}.current && tree{i}.activeFocus ? 2 : 0; border.color: t.focus }}
indicator: Text {{ x: entry{i}.leftMargin + entry{i}.depth * entry{i}.indentation
y: (entry{i}.height - height) / 2
visible: entry{i}.column === 0 && entry{i}.isTreeNode && entry{i}.hasChildren
text: entry{i}.expanded ? "▾" : "▸"; color: t.muted; font.pixelSize: 18
TapHandler {{ onTapped: tree{i}.toggleExpanded(entry{i}.row) }}
}}
}}
}}
Label {{ Layout.fillWidth: true; visible: text.length > 0; text: {n}.state.error
color: t.danger; padding: 8; wrapMode: Text.Wrap; textFormat: Text.PlainText }}
}}
}}"""

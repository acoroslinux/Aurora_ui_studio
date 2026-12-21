# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Internal Qt Quick compiler. Application code never needs to write QML."""


def render(app, *, fragment=None, surface=None):
    root = surface or app
    qml_components = getattr(app, "_qml_components", {})
    qml_imports = sorted({module for spec in qml_components.values() for module in spec["imports"]})
    qml_import_preamble = "\n".join(f"import {module}" for module in qml_imports)
    nodes = list((fragment or root).walk())
    indices = {id(node): node._uid if getattr(node, "_uid", None) is not None else i for i, node in enumerate(nodes)}

    def emit(node):
        i = indices[id(node)]
        s, ident = f"n{i}.state", f"w{i}"
        p = lambda name: f"{s}.{name}"
        event = lambda name, value="null": f'n{i}.dispatch("{name}", {value})'
        special = [f"id: {ident}", f'objectName: "node_{i}"']
        basic = "\n".join(special)
        kind = node.kind
        if kind == "context_menu":
            return render_context_menu(i, basic)
        if kind == "command_palette":
            from .command_renderer import render_palette

            return render_palette(i, basic)
        if kind == "action":
            ancestors = []
            ancestor = node
            while ancestor is not None:
                uid = indices.get(id(ancestor), getattr(ancestor, "_uid", None))
                ancestors.append(f"(n{uid}.state.enabled ?? true) && (n{uid}.state.visible ?? true)")
                ancestor = getattr(ancestor, "owner", None)
            availability = " && ".join(ancestors)
            action = f"""Action {{ {basic}
text: {p("text")}; shortcut: {p("shortcut")}; enabled: {availability}
checkable: {p("checkable")}; checked: {p("checked")}
onTriggered: {event("trigger")}
onToggled: {event("toggle", "checked")}
}}"""
            return (
                f"MenuItem {{ visible: {p('visible')} ?? true; action: {action} }}"
                if getattr(getattr(node, "owner", None), "kind", None) == "menu"
                else action
            )
        if kind in {"menubar", "menu", "menu_separator"}:
            children = "\n".join(emit(c) for c in node.children)
            if kind == "menu_separator":
                return f"MenuSeparator {{ {basic} }}"
            if kind == "menu":
                return f"""Menu {{ {basic}
title: {p("title")}
background: Rectangle {{ color: t.surface; radius: 10; border.color: t.border }}
{children}
}}"""
            return f"""MenuBar {{ {basic}
background: Rectangle {{ color: t.surface }}
delegate: MenuBarItem {{ id: menuEntry
contentItem: Text {{ text: menuEntry.text; textFormat: Text.PlainText; color: t.text; font.pixelSize: t.fontSize
horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }}
background: Rectangle {{ color: menuEntry.highlighted ? t.raised : "transparent"; radius: 6 }}
}}
{children}
}}"""
        if kind == "dialog":
            children = "\n".join(emit(c) for c in node.children)
            return f"""Dialog {{ {basic}
parent: Overlay.overlay
anchors.centerIn: parent
width: Math.min({p("width")}, window.width - 40)
modal: {p("modal")}; focus: true; visible: {p("opened")}
padding: 24; spacing: 18
closePolicy: Popup.CloseOnEscape
Overlay.modal: Rectangle {{ color: "#99000000" }}
background: Rectangle {{ color: t.surface; radius: 18; border.color: t.border }}
header: Label {{ objectName: "dialog_title_{i}"; text: {p("title")}; textFormat: Text.PlainText; color: t.text
Accessible.role: Accessible.Heading; Accessible.name: {p("accessible_name")} || {p("title")} || "Dialog"
font.pixelSize: 22; font.bold: true; padding: 24; bottomPadding: 0 }}
contentItem: ColumnLayout {{ objectName: 'body_{i}'; spacing: {p("gap")}
Label {{ text: {p("message")}; visible: text.length > 0; textFormat: Text.PlainText
color: t.muted; wrapMode: Text.Wrap; Layout.fillWidth: true }}
{children}
}}
footer: DialogButtonBox {{ padding: 18; spacing: 10
background: Item {{}}
Button {{ text: {p("cancel_text")}; visible: text.length > 0
DialogButtonBox.buttonRole: DialogButtonBox.RejectRole
contentItem: Text {{ text: parent.text; color: t.text; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }}
background: Rectangle {{ implicitWidth: 100; implicitHeight: 42; radius: 10; color: t.raised }} }}
Button {{ text: {p("accept_text")}; visible: text.length > 0
DialogButtonBox.buttonRole: DialogButtonBox.AcceptRole
contentItem: Text {{ text: parent.text; color: t.onAccent; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }}
background: Rectangle {{ implicitWidth: 110; implicitHeight: 42; radius: 10; color: t.accent }} }}
}}
onAccepted: {event("accept")}
onRejected: {event("reject")}
onClosed: {{ if ({p("opened")}) {event("close")}; }}
enter: Transition {{ NumberAnimation {{ property: "opacity"; from: 0; to: 1; duration: n0.state.reduced_motion ? 0 : 140 }} }}
exit: Transition {{ NumberAnimation {{ property: "opacity"; from: 1; to: 0; duration: n0.state.reduced_motion ? 0 : 100 }} }}
}}"""
        if kind in {"file_dialog", "folder_dialog", "color_dialog"}:
            qt = {"file_dialog": "FileDialog", "folder_dialog": "FolderDialog", "color_dialog": "ColorDialog"}[kind]
            extra = f"title: {p('title')}; visible: {p('opened')}\noptions: {p('native')} ? 0 : NativeDialogs.{qt}.DontUseNativeDialog"
            if kind == "file_dialog":
                extra += f"""\nnameFilters: {p("filters")}
currentFolder: {p("folder")} ? n{i}.folderUrl() : ""
fileMode: {p("mode")} === "save" ? NativeDialogs.FileDialog.SaveFile : ({p("mode")} === "open_many" ? NativeDialogs.FileDialog.OpenFiles : NativeDialogs.FileDialog.OpenFile)
onAccepted: {event("accept", "selectedFiles.map(url => url.toString())")}"""
            elif kind == "folder_dialog":
                extra += f'\ncurrentFolder: {p("folder")} ? n{i}.folderUrl() : ""\nonAccepted: {event("accept", "selectedFolder.toString()")}'
            else:
                extra += f"\nselectedColor: {p('color')}\nonAccepted: {event('accept', 'selectedColor.toString()')}"
            return f"NativeDialogs.{qt} {{ {basic}\n{extra}\nonRejected: {event('reject')}\n}}"
        common = [f"id: {ident}", f'objectName: "node_{i}"', f"property var auroraModel: n{i}"]
        common += [
            f"visible: {p('visible')} ?? true",
            f"enabled: {p('enabled')} ?? true",
            f'Accessible.name: {p("accessible_name")} ?? ({p("text")} || {p("placeholder")} || {p("title")} || {p("name")} || "")',
            f"HoverHandler {{ id: hover_{i} }}",
            f'ToolTip.text: {p("error")} || {p("tooltip")} || ""',
            f"ToolTip.visible: hover_{i}.hovered && ToolTip.text.length > 0",
            "ToolTip.delay: 500",
        ]
        description = (
            f"{p('accessible_description')} || ({p('series')}, n{i}.describe())"
            if kind == "chart"
            else f'{p("error")} || {p("accessible_description")} || ""'
        )
        common += [f"Accessible.description: {description}"]
        if kind == "chart":
            common += [
                "Accessible.role: Accessible.Graphic",
                f"Keys.onRightPressed: n{i}.movePoint(1)",
                f"Keys.onLeftPressed: n{i}.movePoint(-1)",
                f"Keys.onReturnPressed: n{i}.activateSelectedPoint()",
                f"Keys.onSpacePressed: n{i}.activateSelectedPoint()",
            ]
        if kind in {
            "button",
            "input",
            "textarea",
            "select",
            "checkbox",
            "switch",
            "slider",
            "spinbox",
            "listbox",
            "data_table",
            "tree",
            "chart",
        }:
            common += [f"activeFocusOnTab: {p('tab_focus')} ?? true"]
        common += [
            f"scale: {p('scale')}",
            f"rotation: {p('rotation')}",
            f"transform: Translate {{ x: {p('offset_x')}; y: {p('offset_y')} }}",
        ]
        if kind == "context_area":
            common += [
                "activeFocusOnTab: true",
                f"""TapHandler {{ acceptedButtons: Qt.RightButton
gesturePolicy: TapHandler.ReleaseWithinBounds
onTapped: function(point, button) {{ n{i}.showContext(point.position.x, point.position.y, false); }} }}
Keys.onPressed: function(event) {{
    if (event.key === Qt.Key_Menu || (event.key === Qt.Key_F10 && event.modifiers === Qt.ShiftModifier)) {{
        n{i}.showContext(width / 2, height / 2, true); event.accepted = true;
    }} else event.accepted = false;
}}""",
            ]
        owner = getattr(node, "owner", None)
        if kind == "page" and getattr(owner, "kind", None) == "tabs":
            owner_id = indices.get(id(owner), owner._uid)
            common[3] = f"visible: n{owner_id}.currentUid === {i} && ({p('visible')} ?? true)"
            common.append("anchors.fill: parent")
        if kind != "button":
            common.append(f"opacity: {p('opacity')}")
        layout_properties = {
            "width": ("preferredWidth", "-1"),
            "height": ("preferredHeight", "-1"),
            "min_width": ("minimumWidth", "0"),
            "min_height": ("minimumHeight", "0"),
            "max_width": ("maximumWidth", "Infinity"),
            "max_height": ("maximumHeight", "Infinity"),
            "fill_width": ("fillWidth", "false" if node.kind in {"row", "spacer", "image"} else "true"),
            "fill_height": ("fillHeight", "false"),
            "stretch": ("horizontalStretchFactor", "-1"),
        }
        for key, (target, fallback) in layout_properties.items():
            common.append(f"Layout.{target}: {p(key)} ?? {fallback}")
        if getattr(getattr(node, "owner", None), "kind", None) == "split":
            for key, target, fallback in (
                ("width", "preferredWidth", "implicitWidth"),
                ("height", "preferredHeight", "implicitHeight"),
                ("min_width", "minimumWidth", "0"),
                ("min_height", "minimumHeight", "0"),
                ("fill_width", "fillWidth", "false"),
                ("fill_height", "fillHeight", "false"),
            ):
                common.append(f"SplitView.{target}: {p(key)} ?? {fallback}")
        if getattr(getattr(node, "owner", None), "kind", None) == "grid":
            common.append("Layout.alignment: Qt.AlignTop")
        common = "\n".join(common)
        children = "\n".join(emit(c) for c in node.children)
        kind = node.kind
        extra = ""
        if kind == "qml_component":
            if node.qml_type not in qml_components:
                raise ValueError(f"QML component is not registered: {node.qml_type}")
            spec = qml_components[node.qml_type]
            custom_common = common.replace(f'objectName: "node_{i}"', f'objectName: "host_{i}"', 1)
            bindings = "\n".join(f"{name}: n{i}.state.{name}" for name in spec["properties"])
            return f"""Item {{ {custom_common}
implicitWidth: qmlLoader{i}.item ? qmlLoader{i}.item.implicitWidth : 0
implicitHeight: qmlLoader{i}.item ? qmlLoader{i}.item.implicitHeight : 0
Loader {{ id: qmlLoader{i}; anchors.fill: parent
sourceComponent: Component {{ {spec['base_type']} {{ objectName: "node_{i}"
{spec['source']}
{bindings}
}} }}
}}
}}"""
        if kind in {"dock_area", "dock_panel"}:
            from .dock_renderer import render_dock

            workspace = (
                f"w{indices[id(node.owner)]}" if node.owner is not None and id(node.owner) in indices else "dockHost"
            )
            return render_dock(node, i, common, children, workspace)
        if kind == "chart":
            return f"""Pane {{ {common}
padding: 1
background: Rectangle {{ color: t.surface; border.color: t.border; radius: 12 }}
contentItem: ChartSurface {{ objectName: "aurora_chart_surface"; node: n{i}; textScale: n0.state.text_scale
colors: ({{text: t.text, muted: t.muted, border: t.border, surface: t.surface}}) }}
}}"""
        if kind in {"data_table", "tree"}:
            from .data_renderer import render_data

            return render_data(kind, i, common)
        if kind == "collapsible":
            return f"""Pane {{ {common}
padding: {p("padding")}; background: null
contentItem: ColumnLayout {{ spacing: {p("gap")}
Button {{ objectName: "collapsible_header_{i}"; Layout.fillWidth: true; implicitHeight: 46
checkable: true; checked: {p("expanded")}; text: {p("title")}
onToggled: {{ if (checked !== {p("expanded")}) n{i}.dispatch("toggle", checked); }}
contentItem: RowLayout {{
Text {{ text: {p("title")}; textFormat: Text.PlainText; color: t.text; font.bold: true; font.pixelSize: t.fontSize; Layout.fillWidth: true }}
Text {{ text: {p("expanded")} ? "▾" : "▸"; color: t.muted; font.pixelSize: 18 }}
}}
background: Rectangle {{ color: t.surface; radius: 10; border.color: t.border }}
}}
Item {{ Layout.fillWidth: true; Layout.preferredHeight: implicitHeight
implicitHeight: {p("expanded")} ? foldBody{i}.implicitHeight : 0
visible: implicitHeight > 0; enabled: {p("expanded")}; clip: true
Behavior on implicitHeight {{ enabled: !n0.state.reduced_motion; NumberAnimation {{ duration: n0.state.reduced_motion ? 0 : {p("duration")}; easing.type: Easing.OutCubic }} }}
ColumnLayout {{ id: foldBody{i}; objectName: "body_{i}"; width: parent.width; spacing: {p("gap")}
{children}
}}
}}
}}
}}"""
        if kind in {"column", "row", "grid", "card", "page", "toolbar", "context_area"}:
            layout = {"row": "RowLayout", "toolbar": "RowLayout", "grid": "GridLayout"}.get(kind, "ColumnLayout")
            grid = (
                f"columns: {p('min_cell_width')} > 0 ? Math.max(1, Math.min({p('columns')}, Math.floor(({ident}.availableWidth + {p('gap')}) / ({p('min_cell_width')} + {p('gap')})))) : {p('columns')}; columnSpacing: {p('gap')}; rowSpacing: {p('gap')}"
                if kind == "grid"
                else f"spacing: {p('gap')}"
            )
            background = (
                f"Rectangle {{ color: t.surface; radius: {p('radius')}; border.color: t.border }}"
                if kind == "card"
                else (
                    "Rectangle { color: t.surface; radius: 12; border.color: t.border }"
                    if kind == "toolbar"
                    else "null"
                )
            )
            return f"Pane {{\n{common}\npadding: {p('padding')}\nbackground: {background}\ncontentItem: {layout} {{ objectName: 'body_{i}'; {grid}\n{children}\n}}\n}}"
        if kind == "split":
            return f"""SplitView {{ {common}
orientation: {p("orientation")} === "vertical" ? Qt.Vertical : Qt.Horizontal
function panelSizes() {{
    var result = [];
    for (var i = 0; i < count; ++i) {{ var item = itemAt(i); result.push(orientation === Qt.Horizontal ? item.width : item.height); }}
    return result;
}}
function applyPanelSizes(sizes) {{
    for (var i = 0; i < Math.min(count, sizes.length); ++i) {{
        let item = itemAt(i);
        item.auroraModel.layoutSize(sizes[i], orientation === Qt.Vertical);
        if (orientation === Qt.Horizontal) item.SplitView.preferredWidth = Qt.binding(function() {{ return item.auroraModel.state.width ?? item.implicitWidth; }});
        else item.SplitView.preferredHeight = Qt.binding(function() {{ return item.auroraModel.state.height ?? item.implicitHeight; }});
    }}
}}
handle: Rectangle {{ implicitWidth: 8; implicitHeight: 8; color: SplitHandle.hovered ? t.accent : t.border }}
{children}
}}"""
        if kind == "listbox":
            return f"""Pane {{ {common}
padding: 4
background: Rectangle {{ color: t.field; radius: 10; border.color: t.border }}
contentItem: ListView {{ id: choices{i}; clip: true; model: {p("items")}; currentIndex: {p("index")}
ScrollBar.vertical: ScrollBar {{}}
delegate: ItemDelegate {{ id: option{i}; required property var modelData; required property int index
width: choices{i}.width; implicitHeight: 44
onClicked: {event("select", "index")}
contentItem: Text {{ text: String(option{i}.modelData); color: option{i}.index === {p("index")} ? t.link : t.text
textFormat: Text.PlainText; font.pixelSize: t.fontSize; verticalAlignment: Text.AlignVCenter; elide: Text.ElideRight }}
background: Rectangle {{ radius: 7; color: option{i}.index === {p("index")} || option{i}.hovered ? t.raised : "transparent" }}
}}
activeFocusOnTab: true
Keys.onUpPressed: {{ if (currentIndex > 0) {event("select", "currentIndex - 1")}; }}
Keys.onDownPressed: {{ if (currentIndex < count - 1) {event("select", "currentIndex + 1")}; }}
}}
}}"""
        if kind == "scroll":
            return f"ScrollView {{\n{common}\nclip: true\npadding: {p('padding')}\ncontentWidth: availableWidth\nColumnLayout {{ objectName: 'body_{i}'; width: {ident}.availableWidth; spacing: {p('gap')}\n{children}\n}}\n}}"
        if kind == "tabs":
            if any(c.kind != "page" for c in node.children):
                raise TypeError("Tabs only accepts Page components")
            return render_tabs(i, common, children)
        if kind == "text":
            qt = "Label"
            extra = f"""text: {p("text")}
font.pixelSize: {p("size")} * n0.state.text_scale
font.weight: {p("weight")} === "bold" ? Font.Bold : ({p("weight")} === "medium" ? Font.DemiBold : Font.Normal)
color: {p("color")} || ({p("muted")} ? t.muted : t.text)
wrapMode: {p("wrap")} ? Text.Wrap : Text.NoWrap
textFormat: Text.PlainText"""
        elif kind == "button":
            ink = f'({p("variant")} === "primary" || {p("variant")} === "danger") ? t.ink({ident}.background.color) : t.text'
            icon = canvas(f"n{i}", s, ink, ident=f"buttonIcon{i}", size=p("icon_size"))
            icon = icon.replace(
                "implicitWidth:",
                f"visible: {p('icon')}.length > 0; Layout.preferredWidth: {p('icon_size')}; Layout.preferredHeight: {p('icon_size')}; implicitWidth:",
                1,
            )
            qt = "Button"
            extra = f"""text: {p("text")}
checkable: {p("checkable")}; checked: {p("checked")}
implicitHeight: Math.max(t.controlHeight, t.fontSize + 20); horizontalPadding: {p("padding")}
hoverEnabled: true
onClicked: {event("click")}
onToggled: {event("toggle", "checked")}
contentItem: RowLayout {{ spacing: 8
{icon}
Text {{ objectName: "aurora_button_label"; text: {ident}.text; visible: text.length > 0; Layout.fillWidth: true
font.pixelSize: t.fontSize; font.weight: Font.DemiBold
horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
color: {ink}; textFormat: Text.PlainText; elide: Text.ElideRight }}
}}
background: Rectangle {{ radius: t.radius
color: {p("variant")} === "danger" ? ({ident}.down ? Qt.darker(t.danger, 1.2) : t.danger) : {p("variant")} === "primary" ? ({ident}.down ? Qt.darker(t.accent, 1.25) : {ident}.hovered ? Qt.lighter(t.accent, 1.12) : t.accent) : ({ident}.hovered || {ident}.checked ? t.raised : "transparent")
border.width: {ident}.activeFocus ? t.focusWidth : ({p("variant")} === "ghost" ? 0 : 1)
border.color: {ident}.activeFocus ? t.focus : ({p("variant")} === "primary" ? t.accent : t.border)
Behavior on color {{ enabled: !n0.state.reduced_motion && !n0.motionActive && !n{i}.motionActive; ColorAnimation {{ duration: n0.state.reduced_motion ? 0 : 130 }} }}
}}
opacity: {p("opacity")} * (enabled ? 1 : 0.45)"""
        elif kind in {"input", "textarea"}:
            qt = "TextField" if kind == "input" else "TextArea"
            extra = f"""text: {p("text")}; placeholderText: {p("placeholder")}
readOnly: {p("read_only")}; selectByMouse: true
color: t.text; placeholderTextColor: t.muted; font.pixelSize: t.fontSize
padding: 13
leftPadding: {p("icon")} ? (t ? t.iconSize : 18) + 26 : 13
rightPadding: clearInput{i}.visible ? 44 : 13
onTextChanged: {{ if (text !== {p("text")}) {event("input", "text")}; }}
background: Rectangle {{ implicitHeight: Math.max(t.inputHeight, t.fontSize + 24); radius: t.radius; color: t.field
border.width: {ident}.activeFocus ? t.focusWidth : 1; border.color: {p("error")} ? t.danger : ({ident}.activeFocus ? t.accent : t.border) }}"""
            leading = canvas(f"n{i}", s, 't ? t.muted : "#9ca7bf"', ident=f"fieldIcon{i}", size="(t ? t.iconSize : 18)")
            leading = leading.replace(
                "implicitWidth:",
                f'objectName: "input_icon_{i}"; visible: {p("icon")}.length > 0; width: (t ? t.iconSize : 18); height: (t ? t.iconSize : 18); x: 13; y: '
                + (
                    f"({ident} ? {ident}.height - height : 0) / 2; implicitWidth:"
                    if kind == "input"
                    else "13; implicitWidth:"
                ),
                1,
            )
            extra += f"""
{leading}
Button {{ id: clearInput{i}; objectName: "input_clear_{i}"
visible: {p("clearable")} && {ident} && {ident}.text.length > 0 && !{p("read_only")}
enabled: {ident} ? {ident}.enabled : false; focusPolicy: Qt.NoFocus
Accessible.name: "Clear text"; ToolTip.text: "Clear text"; ToolTip.visible: hovered; ToolTip.delay: 600
width: 32; height: 32; x: {ident} ? {ident}.width - width - 6 : 0
 y: {"(" + ident + " ? " + ident + ".height - height : 0) / 2" if kind == "input" else "6"}
onClicked: {{ {ident}.forceActiveFocus(); {event("input", "String()")}; }}
contentItem: Text {{ text: "×"; color: t ? t.muted : "#9ca7bf"; font.pixelSize: 22
horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }}
background: Rectangle {{ radius: t ? t.smallRadius : 6; color: parent && t && (parent.hovered || parent.down) ? t.raised : "transparent" }}
}}"""
            if kind == "input":
                extra += f"\nechoMode: {p('password')} ? TextInput.Password : TextInput.Normal\nonAccepted: {event('submit', 'text')}"
            else:
                extra += f"\nwrapMode: {p('wrap')} ? TextEdit.Wrap : TextEdit.NoWrap; implicitHeight: 110"
        elif kind in {"checkbox", "switch"}:
            qt = "CheckBox" if kind == "checkbox" else "Switch"
            extra = f"text: {p('text')}; checked: {p('checked')}; font.pixelSize: t.fontSize\nonToggled: {event('toggle', 'checked')}"
            if kind == "switch":
                indicator = f"""Rectangle {{ implicitWidth: 44; implicitHeight: 26; radius: 13
x: {ident}.leftPadding; y: {ident}.topPadding + ({ident}.availableHeight - height) / 2
color: {ident}.checked ? t.accent : t.raised
border.color: {ident}.activeFocus ? t.focus : t.border
Rectangle {{ width: 20; height: 20; radius: 10; y: 3
x: {ident}.checked ? parent.width - width - 3 : 3; color: "white"
Behavior on x {{ enabled: !n0.state.reduced_motion; NumberAnimation {{ duration: n0.state.reduced_motion ? 0 : 140 }} }} }} }}"""
            else:
                indicator = f"""Rectangle {{ implicitWidth: 22; implicitHeight: 22; radius: 6
x: {ident}.leftPadding; y: {ident}.topPadding + ({ident}.availableHeight - height) / 2
color: {ident}.checked ? t.accent : t.field
border.color: {ident}.activeFocus ? t.focus : ({ident}.checked ? t.accent : t.border)
Text {{ anchors.centerIn: parent; text: "✓"; color: t.onAccent; visible: {ident}.checked; font.pixelSize: 16 }} }}"""
            extra += f"""
implicitHeight: Math.max(t.controlHeight, t.fontSize + 16)
indicator: {indicator}
contentItem: Text {{ text: {ident}.text; color: t.text; font.pixelSize: t.fontSize
textFormat: Text.PlainText; leftPadding: {ident}.indicator.width + {ident}.spacing; verticalAlignment: Text.AlignVCenter }}"""

        elif kind == "select":
            qt = "ComboBox"
            extra = f"""model: {p("items")}; currentIndex: {p("index")}; implicitHeight: Math.max(t.inputHeight, t.fontSize + 24)
onActivated: function(index) {{ {event("select", "index")} }}
background: Rectangle {{ color: t.field; radius: t.radius; border.width: {ident}.activeFocus ? t.focusWidth : 1; border.color: {ident}.activeFocus ? t.focus : t.border }}
contentItem: Text {{ text: {ident}.displayText; color: t.text; font.pixelSize: t.fontSize
textFormat: Text.PlainText; leftPadding: 14; rightPadding: 32; verticalAlignment: Text.AlignVCenter; elide: Text.ElideRight }}
indicator: Text {{ text: "▾"; color: t.muted; font.pixelSize: 18
x: {ident} ? {ident}.width - width - 14 : 0; y: {ident} ? ({ident}.height - height) / 2 : 0 }}
delegate: ItemDelegate {{ id: choice{i}; required property int index; required property var modelData
objectName: "select_option_" + {i} + "_" + index
text: String(modelData); Accessible.name: text
width: {ident} ? {ident}.width - 12 : 0; implicitHeight: Math.max(t.controlHeight, t.fontSize + 20)
highlighted: {ident} && {ident}.highlightedIndex === index
contentItem: Text {{ text: String(choice{i}.modelData); textFormat: Text.PlainText
color: choice{i}.highlighted ? t.link : t.text; font.pixelSize: t.fontSize
verticalAlignment: Text.AlignVCenter; elide: Text.ElideRight }}
background: Rectangle {{ radius: t.smallRadius; color: choice{i}.highlighted || choice{i}.hovered ? t.raised : "transparent" }}
}}
popup: Popup {{ objectName: "select_popup_{i}"; y: {ident} ? {ident}.height + 4 : 0; width: {ident} ? {ident}.width : 0
padding: 6; margins: 8
implicitHeight: Math.min((contentItem ? contentItem.implicitHeight : 0) + 12, Math.max(80, window ? window.height - 48 : 80), 320)
contentItem: ListView {{ clip: true; implicitHeight: contentHeight
model: {ident} && {ident}.popup && {ident}.popup.visible ? {ident}.delegateModel : null
currentIndex: {ident} ? {ident}.highlightedIndex : -1
ScrollBar.vertical: ScrollBar {{}}
}}
background: Rectangle {{ radius: t.largeRadius; color: t.surface; border.color: t.border }}
}}"""
        elif kind in {"slider", "spinbox", "progress"}:
            qt = {"slider": "Slider", "spinbox": "SpinBox", "progress": "ProgressBar"}[kind]
            extra = f"from: {p('minimum')}; to: {p('maximum')}; value: {p('value')}"
            if kind == "progress":
                extra += f"\nindeterminate: {p('indeterminate')}"
            else:
                extra += f"\nstepSize: {p('step')}"
                extra += (
                    f"\nonMoved: {event('change', 'value')}"
                    if kind == "slider"
                    else f"\neditable: true\nonValueModified: {event('change', 'value')}"
                )
            if kind == "spinbox":
                extra += f"""
font.pixelSize: t.fontSize; hoverEnabled: true
implicitHeight: Math.max(t.inputHeight, t.fontSize + 24)
leftPadding: down.indicator.width + 8; rightPadding: up.indicator.width + 8
background: Rectangle {{ radius: t.radius; color: t.field
border.width: {ident}.activeFocus ? t.focusWidth : 1
border.color: {ident}.activeFocus ? t.focus : t.border }}
up.indicator: Rectangle {{ x: {ident}.width - width; height: {ident}.height
implicitWidth: Math.max(36, t.controlHeight); radius: t.radius
color: {ident}.up.pressed || {ident}.up.hovered ? t.raised : "transparent"
Text {{ anchors.centerIn: parent; text: "+"; color: t.text; font.pixelSize: t.fontSize + 6 }} }}
down.indicator: Rectangle {{ x: 0; height: {ident}.height
implicitWidth: Math.max(36, t.controlHeight); radius: t.radius
color: {ident}.down.pressed || {ident}.down.hovered ? t.raised : "transparent"
Text {{ anchors.centerIn: parent; text: "−"; color: t.text; font.pixelSize: t.fontSize + 6 }} }}"""
            if kind in {"slider", "progress"}:
                extra += f"""
background: Rectangle {{ implicitWidth: 180; implicitHeight: 6; radius: 3
x: {ident}.leftPadding; y: {ident}.topPadding + {ident}.availableHeight / 2 - height / 2
width: {ident}.availableWidth; height: implicitHeight; color: t.raised
Rectangle {{ width: {ident}.visualPosition * parent.width; height: parent.height; radius: 3; color: t.accent }} }}"""
                if kind == "slider":
                    extra += f"""
handle: Rectangle {{ width: 20; height: 20; radius: 10; color: t.accent
border.width: {ident}.activeFocus ? 3 : 2; border.color: t.text
x: {ident}.leftPadding + {ident}.visualPosition * ({ident}.availableWidth - width)
y: {ident}.topPadding + {ident}.availableHeight / 2 - height / 2 }}"""
                else:
                    # Basic's default contentItem would cover the custom track.
                    extra += f"""
contentItem: Item {{ implicitHeight: 6
Rectangle {{ width: parent.width * ({ident}.indeterminate ? 0.3 : {ident}.visualPosition)
height: parent.height; radius: 3; color: t.accent
SequentialAnimation on opacity {{ running: {ident}.indeterminate && !n0.state.reduced_motion; loops: Animation.Infinite
NumberAnimation {{ from: 0.35; to: 1; duration: 650 }}
NumberAnimation {{ from: 1; to: 0.35; duration: 650 }} }} }} }}"""
        elif kind in {"badge", "alert"}:
            qt = "Label"
            extra = f"""text: {p("text")}; textFormat: Text.PlainText
property color toneColor: {p("tone")} === "error" ? t.danger : ({p("tone")} === "success" ? t.success : ({p("tone")} === "warning" ? t.warning : t.accent))
color: {p("tone")} === "error" ? t.dangerText : ({p("tone")} === "success" ? t.successText : ({p("tone")} === "warning" ? t.warningText : t.infoText)); padding: {12 if kind == "alert" else 8}; font.pixelSize: {p("size")} * n0.state.text_scale
wrapMode: Text.Wrap
background: Rectangle {{ radius: {10 if kind == "alert" else 16}
color: Qt.rgba(parent.toneColor.r, parent.toneColor.g, parent.toneColor.b, 0.13)
border.color: Qt.rgba(parent.toneColor.r, parent.toneColor.g, parent.toneColor.b, 0.3) }}"""
        elif kind == "busy":
            qt = "BusyIndicator"
            extra = f"""running: {p("running")}
contentItem: Rectangle {{ implicitWidth: 32; implicitHeight: 32; radius: width / 2
color: "transparent"; border.width: 3; border.color: t.border
Rectangle {{ width: 7; height: 7; radius: 4; x: (parent.width - width) / 2; y: 0; color: t.accent }}
RotationAnimator on rotation {{ from: 0; to: 360; duration: 900; loops: Animation.Infinite; running: {ident}.running && !n0.state.reduced_motion }} }}"""
        elif kind == "radio_group":
            return f"""ColumnLayout {{ {common}
spacing: 6
Repeater {{ model: {p("items")}
RadioButton {{ id: radio{i}; required property var modelData; required property int index
text: String(modelData); checked: index === {p("index")}
onClicked: {event("select", "index")}
contentItem: Text {{ text: radio{i}.text; textFormat: Text.PlainText; leftPadding: 30; color: t.text; font.pixelSize: t.fontSize; verticalAlignment: Text.AlignVCenter }}
indicator: Rectangle {{ implicitWidth: 22; implicitHeight: 22; radius: 11
x: radio{i}.leftPadding; y: (radio{i}.height - height) / 2
color: t.field; border.color: radio{i}.checked || radio{i}.activeFocus ? t.accent : t.border
Rectangle {{ anchors.centerIn: parent; width: 12; height: 12; radius: 6; color: t.accent; visible: radio{i}.checked }} }}
}}
}}
}}"""
        elif kind == "icon":
            content = canvas(f"n{i}", s, f"{p('color')} || t.text", ident=f"iconCanvas{i}", size=p("size"))
            return f"Item {{ {common}\nimplicitWidth: {p('size')}; implicitHeight: {p('size')}\n{content.replace('implicitWidth:', 'anchors.fill: parent; implicitWidth:', 1)}\n}}"
        elif kind == "image":
            qt = "Image"
            extra = f"source: {p('source')}; fillMode: Image.PreserveAspectFit; asynchronous: true"
        elif kind == "separator":
            qt = "Rectangle"
            extra = "implicitHeight: 1; color: t.border"
        elif kind == "spacer":
            qt = "Item"
        elif kind == "table":
            return f"""Pane {{
{common}
padding: 1
background: Rectangle {{ color: t.field; radius: 12; border.color: t.border }}
contentItem: ColumnLayout {{ spacing: 0
RowLayout {{ Layout.fillWidth: true; spacing: 0
Repeater {{ model: {p("columns")}
Button {{ required property var modelData; required property int index
objectName: "column_header_" + index
text: String(modelData) + ({p("sort_column")} === index ? ({p("descending")} ? "  ↓" : "  ↑") : "")
Layout.fillWidth: true; Layout.preferredWidth: 1; implicitHeight: 46
onClicked: n{i}.sortColumn(index)
contentItem: Text {{ text: parent.text; color: t.muted; font.bold: true; font.pixelSize: t.smallFont
verticalAlignment: Text.AlignVCenter; leftPadding: 12; elide: Text.ElideRight }}
background: Rectangle {{ color: parent.hovered && {p("sortable")} ? t.raised : "transparent" }}
}}
}}
}}
ListView {{ id: list{i}; objectName: "aurora_table_view"; Layout.fillWidth: true; Layout.fillHeight: true; clip: true
model: n{i}.view
currentIndex: n{i}.view.findIndex(row => row.source === {p("index")})
ScrollBar.vertical: ScrollBar {{}}
delegate: Rectangle {{ required property var modelData; required property int index
property int sourceRow: modelData.source
width: list{i}.width; height: 48
color: sourceRow === {p("index")} ? t.raised : (index % 2 ? t.surface : t.field)
RowLayout {{ anchors.fill: parent; spacing: 0
Repeater {{ model: {p("columns")}.length
TextField {{ required property int index
objectName: "cell_" + parent.parent.sourceRow + "_" + index
text: String(parent.parent.modelData.cells[index] ?? "")
readOnly: !{p("editable")}; selectByMouse: {p("editable")}
autoScroll: {p("editable")}; activeFocusOnPress: {p("editable")}; activeFocusOnTab: {p("editable")}
Layout.fillWidth: true; Layout.preferredWidth: 1; Layout.fillHeight: true
padding: 14; color: t.text; font.pixelSize: t.smallFont
background: Rectangle {{ color: parent.activeFocus && {p("editable")} ? t.surface : "transparent"
border.width: parent.activeFocus && {p("editable")} ? 1 : 0; border.color: t.accent }}
onEditingFinished: {{ if ({p("editable")} && text !== String(parent.parent.modelData.cells[index] ?? "")) n{i}.edit(parent.parent.sourceRow, index, text); }}
onActiveFocusChanged: {{ if (activeFocus) {event("select", "parent.parent.sourceRow")}; }}
}}
}}
}}
TapHandler {{ onTapped: {{ list{i}.forceActiveFocus(); {event("select", "parent.sourceRow")}; }} }}
}}
Keys.onUpPressed: {{ if (currentIndex > 0) {event("select", "n" + str(i) + ".view[currentIndex - 1].source")}; }}
Keys.onDownPressed: {{ if (currentIndex < count - 1) {event("select", "n" + str(i) + ".view[currentIndex + 1].source")}; }}
activeFocusOnTab: true
Label {{ anchors.centerIn: parent; visible: list{i}.count === 0
text: "No results"; color: t.muted }}
}}
}}
}}"""
        else:
            raise ValueError(f"Component has no renderer: {kind}")
        return f"{qt} {{\n{common}\n{extra}\n}}"

    if fragment is not None:
        header = "import QtQuick\nimport AuroraUI 1.0\nimport QtQuick.Controls\nimport QtQuick.Layouts\n"
        return header + (qml_import_preamble + "\n" if qml_import_preamble else "") + emit(fragment)

    overlays = {
        "dialog",
        "menubar",
        "action",
        "file_dialog",
        "folder_dialog",
        "color_dialog",
        "window",
        "command_palette",
        "context_menu",
    }
    main = [c for c in root.children if c.kind not in overlays]
    menus = [c for c in root.children if c.kind == "menubar"]
    if len(main) != 1 or len(menus) > 1:
        raise ValueError("App requires exactly one main layout and at most one MenuBar")
    children = emit(main[0])
    extra = "\n".join(
        ("menuBar: " if c.kind == "menubar" else "") + emit(c)
        for c in root.children
        if c.kind in overlays and c.kind != "window"
    )
    imports = "import QtQuick.Dialogs as NativeDialogs\n" if any(n.kind.endswith("_dialog") for n in nodes) else ""
    source = (
        """import QtQuick
import AuroraUI 1.0
import QtQuick.Controls
import QtQuick.Layouts
ApplicationWindow {
id: window
objectName: "node_0"
visible: true
property bool geometryReady: false
Component.onCompleted: { geometryReady = true; n0.queueGeometry(); }
onWidthChanged: if (geometryReady) n0.queueGeometry()
onHeightChanged: if (geometryReady) n0.queueGeometry()
title: n0.state.title
width: n0.state.width; height: n0.state.height
minimumWidth: n0.state.min_width; minimumHeight: n0.state.min_height
color: t.bg
font.family: n0.state.font_family
QtObject {
id: t
objectName: "aurora_theme"
property var colors: n0.themeColors
property var design: n0.design
property color bg: colors.bg
property color surface: colors.surface
property color raised: colors.raised
property color field: colors.field
property color border: colors.border
property color text: colors.text
property color muted: colors.muted
property color success: colors.success
property color warning: colors.warning
property color danger: colors.danger
property color accent: colors.accent
property color link: colors.link
property color focus: colors.focus
property color onAccent: colors.on_accent
property color onDanger: colors.on_danger
property color infoText: colors.info_text
property color successText: colors.success_text
property color warningText: colors.warning_text
property color dangerText: colors.danger_text
property real controlHeight: design.control_height
property real inputHeight: design.input_height
property real rowHeight: design.row_height
property real radius: design.radius
property real smallRadius: design.small_radius
property real largeRadius: design.large_radius
property real iconSize: design.icon_size
property real fontSize: design.font_size
property real smallFont: design.small_font_size
property real captionSize: design.caption_size
property real focusWidth: design.focus_width
function ink(background) {{
    function linear(value) {{ return value <= 0.04045 ? value / 12.92 : Math.pow((value + 0.055) / 1.055, 2.4); }}
    var light = 0.2126 * linear(background.r) + 0.7152 * linear(background.g) + 0.0722 * linear(background.b);
    return (light + 0.05) / 0.05 >= 1.05 / (light + 0.05) ? "#000000" : "#ffffff";
}}
}
palette.window: t.bg
palette.windowText: t.text
palette.text: t.text
palette.buttonText: t.text
palette.base: t.field
palette.button: t.surface
palette.highlight: t.accent
palette.highlightedText: t.onAccent
palette.mid: t.border
palette.light: t.border
palette.dark: t.bg
palette.placeholderText: t.muted
ColumnLayout { anchors.fill: parent; spacing: 0
"""
        + children
        + "\n}\n"
        + extra
        + TOAST
        + "\n}"
    )
    if qml_import_preamble:
        source = source.replace("import QtQuick.Layouts\n", f"import QtQuick.Layouts\n{qml_import_preamble}\n", 1)
    if surface is not None:
        uid = root._uid
        source = source.replace("n0.queueGeometry()", f"n{uid}.queueGeometry()")
        source = source.replace('objectName: "node_0"', f'objectName: "node_{uid}"', 1)
        source = source.replace(
            "visible: true\nproperty bool geometryReady",
            f"visible: n{uid}.state.opened\nproperty bool geometryReady",
            1,
        )
        for field in ("title", "width", "height", "min_width", "min_height"):
            source = source.replace(f"n0.state.{field}", f"n{uid}.state.{field}")
        source = source.replace(
            "color: t.bg\nfont.family:",
            f"onClosing: function(event) {{ event.accepted = n{uid}.requestClose(); if (event.accepted) n{uid}.windowClosed(); }}\ncolor: t.bg\nfont.family:",
            1,
        )
    else:
        source = source.replace(
            "color: t.bg\nfont.family:",
            "onClosing: function(event) { event.accepted = n0.requestClose(); if (event.accepted) n0.closeChildren(); }\ncolor: t.bg\nfont.family:",
            1,
        )
    return imports + source


TOAST = r"""
Rectangle {
id: notification
objectName: "aurora_notification"
anchors.right: parent.right; anchors.bottom: parent.bottom; anchors.margins: 24
width: Math.min(440, window.width - 48); height: notificationText.implicitHeight + 32
z: 100; radius: 14; visible: n0.state.notice.length > 0
property int serial: n0.state.notice_id
property color tone: n0.state.notice_kind === "error" ? t.danger : (n0.state.notice_kind === "success" ? t.success : (n0.state.notice_kind === "warning" ? t.warning : t.accent))
color: t.surface; border.color: tone
onSerialChanged: { notificationTimer.stop(); if (n0.state.notice_duration > 0) notificationTimer.start(); }
Label { id: notificationText; anchors.left: parent.left; anchors.right: dismissNotice.left
anchors.verticalCenter: parent.verticalCenter; anchors.leftMargin: 16
text: n0.state.notice; textFormat: Text.PlainText; wrapMode: Text.Wrap; color: t.text; font.pixelSize: t.fontSize }
ToolButton { id: dismissNotice; objectName: "aurora_notification_close"
anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter
text: "×"; onClicked: n0.dismissNotification(); Accessible.name: "Close notification"
contentItem: Text { text: parent.text; color: t.muted; font.pixelSize: 22; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter } }
Timer { id: notificationTimer; interval: n0.state.notice_duration; onTriggered: n0.dismissNotification() }
}
"""


def canvas(node, state, ink, *, ident, size):
    return f"""Canvas {{ id: {ident}
implicitWidth: {size}; implicitHeight: {size}
property color ink: {ink}
onInkChanged: requestPaint()
onWidthChanged: requestPaint(); onHeightChanged: requestPaint()
Connections {{ target: {node}; function onStateChanged() {{ {ident}.requestPaint(); }} }}
onPaint: {{
    var ctx = getContext("2d");
    ctx.clearRect(0, 0, width, height); ctx.save(); ctx.scale(width / 24, height / 24);
    ctx.strokeStyle = ink; ctx.lineWidth = 1.8; ctx.lineCap = "round"; ctx.lineJoin = "round";
    var paths = {node}.iconPaths({state}.icon);
    ctx.beginPath();
    for (var i = 0; i < paths.length; ++i) {{
        for (var j = 0; j < paths[i].length; ++j) {{
            var point = paths[i][j]; if (j === 0) ctx.moveTo(point[0], point[1]); else ctx.lineTo(point[0], point[1]);
        }}
    }}
    ctx.stroke(); ctx.restore();
}}
}}"""


def render_tabs(i, common, children):
    return f"""ColumnLayout {{ {common}
property int currentIndex: n{i}.state.index
property bool auroraTabs: true
spacing: 16
function focusTab() {{
    var item = tabItems{i}.itemAt(currentIndex);
    if (item) item.forceActiveFocus();
}}
function revealTab() {{
    var item = tabItems{i}.itemAt(currentIndex);
    if (!item) return;
    if (item.x < tabStrip{i}.contentX) tabStrip{i}.contentX = item.x;
    else if (item.x + item.width > tabStrip{i}.contentX + tabStrip{i}.width)
        tabStrip{i}.contentX = Math.min(Math.max(0, tabStrip{i}.contentWidth - tabStrip{i}.width), item.x + item.width - tabStrip{i}.width);
}}
function ownsFocus() {{
    var item = window.activeFocusItem;
    while (item) {{ if (item.auroraTabs) return item === w{i}; item = item.parent; }}
    return false;
}}
function closeAt(index) {{
    var count = n{i}.pages.length;
    n{i}.request_close(index);
    if (n{i}.pages.length < count) Qt.callLater(focusTab);
}}
Connections {{ target: n{i}
 function onStateChanged() {{ Qt.callLater(w{i}.revealTab); }}
 function onPagesChanged() {{ Qt.callLater(w{i}.revealTab); }}
}}
Shortcut {{ sequence: n{i}.state.close_shortcut; context: Qt.WindowShortcut
 enabled: w{i}.visible && w{i}.enabled && w{i}.ownsFocus() && (n{i}.pages[w{i}.currentIndex]?.closable ?? false)
 onActivated: w{i}.closeAt(w{i}.currentIndex)
}}
Flickable {{ id: tabStrip{i}; objectName: "tab_strip_{i}"
 Layout.fillWidth: true; implicitHeight: 48; clip: true
 contentWidth: tabRow{i}.width; contentHeight: height
 flickableDirection: Flickable.HorizontalFlick; boundsBehavior: Flickable.StopAtBounds
 onWidthChanged: Qt.callLater(w{i}.revealTab)
 ScrollBar.horizontal: ScrollBar {{ active: tabStrip{i}.contentWidth > tabStrip{i}.width; implicitHeight: 4 }}
 Row {{ id: tabRow{i}; spacing: 4
 Repeater {{ id: tabItems{i}; model: n{i}.pages
 delegate: Button {{ id: tabEntry{i}; required property var modelData; required property int index
 objectName: "tab_" + modelData.uid
 property bool active: index === n{i}.state.index
 width: Math.max(76, Math.min(240, tabTitle{i}.implicitWidth + (modelData.closable ? 50 : 16)),
                 (tabStrip{i}.width - Math.max(0, tabItems{i}.count - 1) * 4) / Math.max(1, tabItems{i}.count))
 height: 44; padding: 8; leftPadding: 8; rightPadding: modelData.closable ? 34 : 8
 enabled: modelData.enabled; opacity: enabled ? 1 : 0.45
 Accessible.role: Accessible.PageTab; Accessible.name: modelData.title
 Accessible.description: modelData.closable && n{i}.state.close_shortcut ? n{i}.state.close_shortcut + " to close" : ""
 ToolTip.text: modelData.tooltip; ToolTip.visible: hovered && ToolTip.text.length > 0
 onClicked: n{i}.select_page(index)
 Keys.onLeftPressed: {{ n{i}.step(-1); w{i}.focusTab(); }}
 Keys.onRightPressed: {{ n{i}.step(1); w{i}.focusTab(); }}
 contentItem: Text {{ id: tabTitle{i}; text: tabEntry{i}.modelData.title; textFormat: Text.PlainText
 color: tabEntry{i}.active ? t.accent : t.muted; font.pixelSize: 13; font.weight: Font.DemiBold
 horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter; elide: Text.ElideRight }}
 background: Rectangle {{ radius: 10; color: tabEntry{i}.active || tabEntry{i}.hovered ? t.raised : "transparent"
 border.width: tabEntry{i}.activeFocus ? 1 : 0; border.color: t.accent }}
 ToolButton {{ objectName: "close_tab_" + tabEntry{i}.modelData.uid
 anchors.right: parent.right; anchors.rightMargin: 4; anchors.verticalCenter: parent.verticalCenter
 width: 28; height: 28; visible: tabEntry{i}.modelData.closable
 Accessible.name: "Close " + tabEntry{i}.modelData.title
 onClicked: w{i}.closeAt(tabEntry{i}.index)
 contentItem: Text {{ text: "×"; color: t.muted; font.pixelSize: 19
 horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }}
 background: Rectangle {{ radius: 6; color: parent.hovered || parent.activeFocus ? t.field : "transparent"
 border.width: parent.activeFocus ? 1 : 0; border.color: t.accent }}
 }}
 }}
 }}
 }}
}}
Item {{ id: pageStack{i}; objectName: "body_{i}"; Layout.fillWidth: true; Layout.fillHeight: true
 function maximumSize(vertical) {{
     var result = 0;
     for (var p = 0; p < children.length; ++p)
         result = Math.max(result, vertical ? children[p].implicitHeight : children[p].implicitWidth);
     return result;
 }}
 implicitWidth: maximumSize(false); implicitHeight: maximumSize(true)
{children}
}}
}}"""


def render_context_menu(i, basic):
    return f"""Menu {{ {basic}
parent: Overlay.overlay
width: Math.min(n{i}.state.width, parent.width - 16)
height: Math.min(implicitHeight, parent.height - 16)
modal: true; focus: true; padding: 6
Overlay.modal: Item {{}}
visible: n{i}.state.opened
closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside
enter: Transition {{}}
exit: Transition {{}}
background: Rectangle {{ color: t.surface; radius: 12; border.color: t.border }}
function showAt(px, py, keyboard) {{
    x = Math.max(8, Math.min(px, parent.width - width - 8));
    y = Math.max(8, Math.min(py, parent.height - height - 8));
    open();
    if (keyboard) {{
        currentIndex = -1;
        var rows = n{i}.entries;
        for (var r = 0; r < rows.length; ++r) {{ if (rows[r].enabled) {{ currentIndex = r; break; }} }}
    }}
}}
onClosed: n{i}.popupClosed()
Connections {{ target: window; function onVisibleChanged() {{ if (!window.visible) n{i}.close(); }} }}
Instantiator {{ model: n{i}.entries
 onObjectAdded: function(index, object) {{ w{i}.insertItem(index, object); }}
 onObjectRemoved: function(index, object) {{ w{i}.removeItem(object); }}
 delegate: MenuItem {{ id: menuEntry{i}; required property var modelData; required property int index
 objectName: "context_entry_" + index
 property bool separator: modelData.separator
 implicitWidth: 240; implicitHeight: separator ? 10 : 42
 enabled: modelData.enabled; checkable: modelData.checkable; checked: modelData.checked
 text: modelData.text; padding: 10; leftPadding: 10; rightPadding: 10
 Accessible.name: modelData.text
 Accessible.role: separator ? Accessible.Separator : Accessible.MenuItem
 onTriggered: n{i}.activate(index)
 indicator: null
 contentItem: RowLayout {{ visible: !menuEntry{i}.separator; spacing: 10
 Text {{ text: menuEntry{i}.modelData.checked ? "✓" : ""; Layout.preferredWidth: 16; color: t.accent; font.pixelSize: 15 }}
 Text {{ text: menuEntry{i}.modelData.text; textFormat: Text.PlainText; color: menuEntry{i}.enabled ? t.text : t.muted
 Layout.fillWidth: true; elide: Text.ElideRight; font.pixelSize: 13 }}
 Text {{ text: menuEntry{i}.modelData.shortcut; textFormat: Text.PlainText; color: t.muted; font.pixelSize: t.captionSize }}
 }}
 background: Rectangle {{ radius: 8; color: !menuEntry{i}.separator && menuEntry{i}.highlighted ? t.raised : "transparent"
 Rectangle {{ visible: menuEntry{i}.separator; height: 1; color: t.border
 anchors.left: parent.left; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; anchors.margins: 8 }}
 }}
 }}
}}
}}"""

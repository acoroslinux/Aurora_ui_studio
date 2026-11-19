# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Opt-in appearance, window geometry and named layout state."""

from copy import deepcopy
import math
from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QGuiApplication
from .settings import SettingsError
from PySide6.QtQml import QJSValue


def _host(node):
    while node.kind not in {"app", "window"}:
        node = node.owner
    return node


def _named(app):
    hosts = {app: "main"}
    for window in app.windows:
        name = window.get("name")
        if not name:
            continue
        if name in hosts.values():
            raise SettingsError(f"Duplicate or reserved window name: {name}")
        hosts[window] = name
    splits, tables, docks = {}, {}, {}
    for node in app.walk():
        if node.kind not in {"split", "data_table", "dock_area"} or not node.get("name") or _host(node) not in hosts:
            continue
        target = splits if node.kind == "split" else docks if node.kind == "dock_area" else tables
        key = (hosts[_host(node)], node.get("name"))
        if key in target:
            raise SettingsError(f"Duplicate name within the same host: {key}")
        target[key] = node
    return hosts, splits, tables, docks


def capture(app):
    if app.native is None:
        raise RuntimeError("Build the application before saving the layout")
    app._runtime.assert_thread()
    hosts, splits, tables, docks = _named(app)
    result = {
        "version": 1,
        "appearance": {
            key: app.get(key)
            for key in (
                "theme",
                "accent",
                "colors",
                "font_family",
                "reduced_motion",
                "density",
                "text_scale",
                "high_contrast",
                "design_tokens",
            )
        },
        "windows": {},
        "splits": {},
        "tables": {},
        "docks": {},
    }
    for node, name in hosts.items():
        if node.native is None:
            continue
        rect = node.native.geometry()
        result["windows"][name] = {"x": rect.x(), "y": rect.y(), "width": rect.width(), "height": rect.height()}
    for (host, name), node in splits.items():
        if node.native is None:
            continue
        sizes = node.native.panelSizes()
        if isinstance(sizes, QJSValue):
            sizes = sizes.toVariant()
        if not any(sizes):
            continue  # An unopened window may not have laid out its panels yet.
        result["splits"].setdefault(host, {})[name] = {
            "orientation": node.get("orientation"),
            "children": [child.get("name") or f"@{i}:{child.kind}" for i, child in enumerate(node.children)],
            "sizes": list(sizes),
        }
    for (host, name), node in tables.items():
        if node.native is None:
            continue
        columns = [
            str(node.source_model.headerData(c, Qt.Orientation.Horizontal))
            for c in range(node.source_model.columnCount())
        ]
        widths = [node.column_width(column) for column in range(len(columns))]
        result["tables"].setdefault(host, {})[name] = {
            "columns": columns,
            "widths": widths,
            "order": node.column_order,
            "hidden": node.get("hidden_columns"),
        }
    for (host, name), node in docks.items():
        if node.native is not None:
            result["docks"].setdefault(host, {})[name] = node.save_layout()
    return result


def validate(app, snapshot):
    snapshot = deepcopy(snapshot)
    if not isinstance(snapshot, dict) or snapshot.get("version") != 1:
        raise SettingsError("Unknown layout version")
    appearance = snapshot.get("appearance", {})
    if not isinstance(appearance, dict) or appearance.keys() - {
        "theme",
        "accent",
        "colors",
        "font_family",
        "reduced_motion",
        "density",
        "text_scale",
        "high_contrast",
        "design_tokens",
    }:
        raise SettingsError("Invalid appearance settings")
    try:
        app._validate(appearance)
    except (TypeError, ValueError) as error:
        raise SettingsError("Invalid appearance settings") from error
    windows = snapshot.get("windows", {})
    if not isinstance(windows, dict):
        raise SettingsError("Invalid geometries")
    for name, geometry in windows.items():
        if (
            not isinstance(name, str)
            or not isinstance(geometry, dict)
            or set(geometry) != {"x", "y", "width", "height"}
        ):
            raise SettingsError("Invalid geometry")
        if (
            any(type(value) is not int for value in geometry.values())
            or geometry["width"] < 1
            or geometry["height"] < 1
        ):
            raise SettingsError("Invalid window dimensions")
        if (
            any(not -(2**31) <= value < 2**31 for value in geometry.values())
            or geometry["x"] + geometry["width"] >= 2**31
            or geometry["y"] + geometry["height"] >= 2**31
        ):
            raise SettingsError("Geometry outside Qt limits")
    for group in ("splits", "tables"):
        mapping = snapshot.get(group, {})
        if not isinstance(mapping, dict):
            raise SettingsError("Invalid layout")
        for host, entries in mapping.items():
            if not isinstance(host, str) or not isinstance(entries, dict):
                raise SettingsError("Invalid layout")
            for name, state in entries.items():
                if not isinstance(name, str) or not isinstance(state, dict):
                    raise SettingsError("Invalid layout")
                labels, values = (
                    (state.get("children"), state.get("sizes"))
                    if group == "splits"
                    else (state.get("columns"), state.get("widths"))
                )
                if (
                    not isinstance(labels, list)
                    or not all(isinstance(item, str) for item in labels)
                    or not isinstance(values, list)
                    or len(labels) != len(values)
                ):
                    raise SettingsError("Invalid layout dimensions")
                minimum = 0 if group == "splits" else 36
                if any(
                    type(value) not in (int, float) or not math.isfinite(value) or value < minimum or value >= 2**31
                    for value in values
                ):
                    raise SettingsError("Invalid layout dimensions")
                if group == "splits" and state.get("orientation") not in {"horizontal", "vertical"}:
                    raise SettingsError("Invalid panel orientation")
                if group == "tables":
                    count = len(labels)
                    order, hidden = state.get("order", list(range(count))), state.get("hidden", [])
                    if (
                        not isinstance(order, list)
                        or len(order) != count
                        or any(type(c) is not int for c in order)
                        or sorted(order) != list(range(count))
                    ):
                        raise SettingsError("Invalid column order")
                    if (
                        not isinstance(hidden, list)
                        or any(type(c) is not int or not 0 <= c < count for c in hidden)
                        or len(set(hidden)) != len(hidden)
                    ):
                        raise SettingsError("Invalid hidden columns")
    from .docking import validate_layout

    groups = snapshot.get("docks", {})
    if not isinstance(groups, dict):
        raise SettingsError("Invalid docks")
    for host, entries in groups.items():
        if not isinstance(host, str) or not isinstance(entries, dict):
            raise SettingsError("Invalid docks")
        for name, layout in entries.items():
            if not isinstance(name, str):
                raise SettingsError("Invalid DockArea name")
            try:
                validate_layout(layout)
            except (TypeError, ValueError) as error:
                raise SettingsError("Invalid dock layout") from error
    return snapshot


def apply(app, snapshot, *, scope=None):
    app._runtime.assert_thread()
    hosts, splits, tables, docks = _named(app)
    if scope is not None:
        hosts = {node: name for node, name in hosts.items() if node is scope}
        names = set(hosts.values())
        splits = {key: node for key, node in splits.items() if key[0] in names}
        tables = {key: node for key, node in tables.items() if key[0] in names}
        docks = {key: node for key, node in docks.items() if key[0] in names}
    else:
        app.set(**snapshot.get("appearance", {}))
    screens = QGuiApplication.screens()
    for node, name in hosts.items():
        geometry = snapshot.get("windows", {}).get(name)
        if not geometry or node.native is None:
            continue
        rect = QRect(geometry["x"], geometry["y"], geometry["width"], geometry["height"])
        screen = next(
            (s for s in screens if s.availableGeometry().contains(rect.center())), screens[0] if screens else None
        )
        if screen:
            area = screen.availableGeometry()
            width = max(node.get("min_width"), min(rect.width(), area.width()))
            height = max(node.get("min_height"), min(rect.height(), area.height()))
            x = max(area.left(), min(rect.x(), area.right() - width + 1))
            y = max(area.top(), min(rect.y(), area.bottom() - height + 1))
            rect = QRect(x, y, width, height)
        node.set(width=rect.width(), height=rect.height())
        node.native.setGeometry(rect)
    for (host, name), node in splits.items():
        state = snapshot.get("splits", {}).get(host, {}).get(name)
        labels = [child.get("name") or f"@{i}:{child.kind}" for i, child in enumerate(node.children)]
        if (
            state
            and state["children"] == labels
            and state["orientation"] == node.get("orientation")
            and node.native is not None
        ):
            node.native.applyPanelSizes(state["sizes"])
    for (host, name), node in tables.items():
        state = snapshot.get("tables", {}).get(host, {}).get(name)
        labels = [
            str(node.source_model.headerData(c, Qt.Orientation.Horizontal))
            for c in range(node.source_model.columnCount())
        ]
        if state and state["columns"] == labels and node.native is not None:
            node.set(
                column_widths=state["widths"],
                column_order=state.get("order", list(range(len(labels)))),
                hidden_columns=state.get("hidden", []),
            )
    for (host, name), node in docks.items():
        state = snapshot.get("docks", {}).get(host, {}).get(name)
        if state is not None and node.native is not None:
            node.restore_layout(state)

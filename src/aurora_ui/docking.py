# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Five-region dock workspace with detachable Qt Quick panels."""

from PySide6.QtCore import QObject, QPointF, Slot
from .core import Component
from .models import ui_thread

AREAS = ("left", "right", "top", "bottom", "center")
DOCK_FIELDS = {
    "area",
    "floating",
    "opened",
    "dock_width",
    "dock_height",
    "floating_width",
    "floating_height",
    "float_x",
    "float_y",
}


def validate_layout(layout):
    if not isinstance(layout, dict):
        raise ValueError("Invalid dock layout")
    for name, state in layout.items():
        if not isinstance(name, str) or not isinstance(state, dict) or state.keys() - DOCK_FIELDS:
            raise ValueError("Invalid panel layout")
        validate_panel(state)
    return layout


def validate_panel(state):
    if "area" in state and state["area"] not in AREAS:
        raise ValueError("Invalid dock area")
    for key in ("floating", "opened"):
        if key in state and type(state[key]) is not bool:
            raise TypeError(f"{key} must be bool")
    for key in ("dock_width", "dock_height", "floating_width", "floating_height"):
        if key in state and (type(state[key]) is not int or not 100 <= state[key] <= 8192):
            raise ValueError(f"{key} must be between 100 and 8192")
    for key in ("float_x", "float_y"):
        if key in state and (type(state[key]) is not int or not -(2**30) <= state[key] <= 2**30):
            raise ValueError("Invalid floating position")


class DockArea(Component):
    kind = "dock_area"
    defaults = {"fill_height": True, "gap": 8}

    def add(self, child, *, index=None):
        if not isinstance(child, DockPanel):
            raise TypeError("DockArea only accepts DockPanel children")
        name = child.get("name")
        if name and any(panel.get("name") == name for panel in self.children):
            raise ValueError("Duplicate panel name")
        return super().add(child, index=index)

    def save_layout(self):
        ui_thread(self)
        result = {}
        for panel in self.children:
            name = panel.get("name")
            if not name:
                continue
            state = {key: panel.get(key) for key in DOCK_FIELDS}
            if panel.native is not None:
                if not panel.get("floating") and panel.get("opened"):
                    slot = panel.native.parentItem()
                    if slot is not None:
                        state["dock_width"] = max(100, min(8192, round(slot.width())))
                        state["dock_height"] = max(100, min(8192, round(slot.height())))
                floating = panel.native.findChild(QObject, "aurora_dock_window")
                if floating is not None and floating.isVisible():
                    rect = floating.geometry()
                    state.update(
                        float_x=rect.x(), float_y=rect.y(), floating_width=rect.width(), floating_height=rect.height()
                    )
            result[name] = state
        return result

    def restore_layout(self, layout):
        ui_thread(self)
        validate_layout(layout)
        plans = [(panel, layout[panel.get("name")]) for panel in self.children if panel.get("name") in layout]
        for panel, state in plans:
            panel._validate(state)
        for panel, state in plans:
            panel.set(**state)
        return self


class DockPanel(Component):
    kind = "dock_panel"
    defaults = {
        "title": "Panel",
        "area": "left",
        "floating": False,
        "opened": True,
        "dock_width": 230,
        "dock_height": 180,
        "floating_width": 520,
        "floating_height": 420,
        "float_x": 80,
        "float_y": 80,
        "padding": 12,
        "gap": 10,
        "fill_height": True,
    }
    events = ("dock", "float", "close")

    def _validate(self, properties):
        super()._validate(properties)
        validate_panel(properties)

    def _prepare(self):
        if not isinstance(self.owner, DockArea):
            raise ValueError("DockPanel must be a direct child of DockArea")

    def _floating_geometry(self):
        if self.native is None or not self.get("floating"):
            return {}
        floating = self.native.findChild(QObject, "aurora_dock_window")
        if floating is None or not floating.isVisible():
            return {}
        rect = floating.geometry()
        return {
            "float_x": rect.x(),
            "float_y": rect.y(),
            "floating_width": max(100, min(8192, rect.width())),
            "floating_height": max(100, min(8192, rect.height())),
        }

    @Slot(str)
    def dock(self, area="center"):
        self._validate({"area": area})
        self.set(**self._floating_geometry(), area=area, floating=False, opened=True)
        self._call_callback("dock", area)
        return self

    @Slot()
    def detach(self):
        self.set(floating=True, opened=True)
        self._call_callback("float", None)
        return self

    def open(self):
        return self.set(opened=True)

    @Slot()
    def close(self):
        self.set(**self._floating_geometry(), opened=False)
        self._call_callback("close")

    @Slot(float, float)
    def dropAt(self, x, y):
        if self._removed or self.owner is None or self.owner.native is None:
            return
        workspace = self.owner.native
        point = workspace.mapFromGlobal(QPointF(x, y))
        if not workspace.boundingRect().contains(point):
            self.detach()
            return
        nx, ny = point.x() / max(1, workspace.width()), point.y() / max(1, workspace.height())
        if ny < 0.22:
            area = "top"
        elif ny > 0.78:
            area = "bottom"
        elif nx < 0.25:
            area = "left"
        elif nx > 0.75:
            area = "right"
        else:
            area = "center"
        self.dock(area)

# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Reusable popup menus over existing Actions, with a snapshot of their source."""

from dataclasses import dataclass
from copy import deepcopy
import json
import math
import sys
import shiboken6
from PySide6.QtCore import QPointF, Signal, Property, Slot
from PySide6.QtQuick import QQuickItem
from .core import Component, _AUTO_PARENT, _parent
from .components import Button, Column
from .commands import _label, CommandPalette


def _host(component):
    while component is not None and component.kind not in {"app", "window"}:
        component = component.owner
    return component


@dataclass(frozen=True)
class MenuContext:
    source: Component | None
    data: object
    x: float
    y: float
    keyboard: bool


class ContextMenu(Component):
    kind = "context_menu"
    defaults = {"opened": False, "width": 280}
    events = ("open", "close")
    entriesChanged = Signal()

    def __init__(self, *, actions=(), parent=_AUTO_PARENT, **properties):
        owner = _parent.get() if parent is _AUTO_PARENT else parent
        if not isinstance(owner, Component) or owner.kind not in {"app", "window"}:
            raise ValueError("ContextMenu requires an App or Window parent")
        self._validate_actions(actions, owner.application, owner.thread())
        self._sources, self._observed, self._matches, self._entries = [], [], [], []
        self._menu_context, self._serial, self._shown = None, 0, False
        self._preparing = False
        self._pending_serial = None
        super().__init__(parent=owner, **properties)
        self.set_actions(actions)

    @staticmethod
    def _validate_actions(actions, app, thread):
        if not isinstance(actions, (list, tuple)):
            raise TypeError("actions must be a list of Action objects or None for separators")
        CommandPalette._validate_actions([action for action in actions if action is not None], app, thread)

    def _validate(self, properties):
        super()._validate(properties)
        if "width" in properties and not 160 <= properties["width"] <= 2**20:
            raise ValueError("width must be between 160 and 1048576")

    def _check_thread(self):
        if self._removed or self.application is None:
            raise RuntimeError("The menu has been removed")
        self.application._runtime.assert_thread()

    @property
    def context(self):
        return self._menu_context

    @Property("QVariantList", notify=entriesChanged)
    def entries(self):
        return deepcopy(self._entries)

    def set_actions(self, actions):
        self._check_thread()
        self._validate_actions(actions, self.application, self.thread())
        if not self._preparing:
            self._serial += 1  # A replaced collection cancels queued selections.
        for node in self._observed:
            if shiboken6.isValid(node):
                node.stateChanged.disconnect(self._refresh)
                node.destroyed.disconnect(self._refresh)
        self._sources = list(actions)
        observed = set()
        for action in self._sources:
            node = action
            while node is not None and node.kind not in {"app", "window"}:
                observed.add(node)
                node = node.owner
        self._observed = list(observed)
        for node in self._observed:
            node.stateChanged.connect(self._refresh)
            node.destroyed.connect(self._refresh)
        self._refresh()
        return self

    @Slot()
    def _refresh(self):
        if self._removed:
            return
        selected = None
        if self.native is not None:
            index = self.native.property("currentIndex")
            if 0 <= index < len(self._matches):
                selected = self._matches[index]
        entries, matches = [], []
        for action in self._sources:
            if action is None:
                if entries and not entries[-1]["separator"]:
                    entries.append(
                        {
                            "separator": True,
                            "text": "",
                            "enabled": False,
                            "shortcut": "",
                            "checkable": False,
                            "checked": False,
                        }
                    )
                    matches.append(None)
            elif shiboken6.isValid(action) and not action._removed and action.get("visible", True):
                entries.append(
                    {
                        "separator": False,
                        "text": _label(action.get("text")),
                        "enabled": action.available,
                        "shortcut": action.get("shortcut"),
                        "checkable": action.get("checkable"),
                        "checked": action.get("checked"),
                    }
                )
                matches.append(action)
        if entries and entries[-1]["separator"]:
            entries.pop()
            matches.pop()
        if entries == self._entries and matches == self._matches:
            return
        self._entries, self._matches = entries, matches
        self.entriesChanged.emit()
        if not self._removed and self.native is not None and self.get("opened"):
            if selected is not None and selected in matches and selected.available:
                self.native.setProperty("currentIndex", matches.index(selected))
            elif self._menu_context and self._menu_context.keyboard:
                self.native.setProperty(
                    "currentIndex", next((i for i, entry in enumerate(entries) if entry["enabled"]), -1)
                )
        if not entries and self.get("opened"):
            self.close()

    def _prepare(self):
        CommandPalette._validate_actions([a for a in self._sources if a is not None], self.application, self.thread())

    def _observe_source(self, source):
        previous = self._menu_context.source if self._menu_context else None
        if previous is not None and shiboken6.isValid(previous):
            previous.destroyed.disconnect(self._source_gone)
            previous.stateChanged.disconnect(self._source_changed)
        if source is not None:
            source.destroyed.connect(self._source_gone)
            source.stateChanged.connect(self._source_changed)

    @Slot()
    def _source_changed(self):
        if not self._removed and self._menu_context and self._menu_context.source is not None:
            source = self._menu_context.source
            if (
                source.get("context_data") != self._menu_context.data
                or not source.get("enabled", True)
                or not source.get("visible", True)
            ):
                self.close()

    @Slot()
    def _source_gone(self):
        if not self._removed:
            self.close()
            self._menu_context = None

    def _clear_context(self):
        self._observe_source(None)
        self._menu_context = None

    def popup(self, x=0, y=0, *, data=None, keyboard=False):
        return self._popup(None, x, y, data, keyboard)

    def open_for(self, source, x=0, y=0, *, keyboard=False):
        self._check_thread()
        if not isinstance(source, Component) or source._removed or not isinstance(source.native, QQuickItem):
            raise ValueError("The source component must be mounted and active")
        if _host(source) is not self.owner:
            raise ValueError("The menu and source must belong to the same window")
        point = source.native.mapToItem(self.native.property("parent"), QPointF(x, y)) if self.native else QPointF(x, y)
        return self._popup(source, point.x(), point.y(), source.get("context_data"), keyboard)

    def _popup(self, source, x, y, data, keyboard):
        self._check_thread()
        if self.native is None:
            raise RuntimeError("Build the window before opening the menu")
        if type(keyboard) is not bool or any(type(v) not in (int, float) or not math.isfinite(v) for v in (x, y)):
            raise ValueError("Use finite coordinates and a bool keyboard value")
        json.dumps(data, allow_nan=False)
        if not self.owner.native.isVisible() or not self.get("enabled", True) or not self.get("visible", True):
            return False
        if source is not None and (not source.native.isVisible() or not source.native.isEnabled()):
            return False
        self._serial += 1
        serial = self._serial
        self._hide()
        for sibling in list(self.owner.children):
            if sibling is not self and sibling.kind == "context_menu" and sibling.get("opened"):
                sibling.close()
        if self._serial != serial or self._removed:
            return False
        self._observe_source(source)
        self._menu_context = MenuContext(source, deepcopy(data), float(x), float(y), keyboard)
        context = self._menu_context
        callback = self._callbacks.get("open")
        if callback:
            self._preparing = True
            try:
                callback(self._menu_context)
            except Exception as error:
                self.callbackFailed.emit(str(error))
                sys.excepthook(type(error), error, error.__traceback__)
                self.close()
                return False
            finally:
                self._preparing = False
        self._refresh()
        if self._serial != serial or self._removed or not self._entries or not self._context_active(context):
            if self._menu_context is context and not self.get("opened"):
                self._clear_context()
            return False
        self._shown = True
        self.native.showAt(float(x), float(y), keyboard)
        self.set(opened=True)
        return True

    def _hide(self):
        if not self._removed:
            self.set(opened=False)

    @Slot()
    def close(self):
        if not self._removed:
            self._serial += 1
            self._hide()
            if not self._shown:
                self._pending_serial = None
                self._clear_context()
        return self

    @Slot()
    def popupClosed(self):
        if self._removed:
            return
        self.set(opened=False)
        if self._shown:
            self._shown = False
            context, serial = self._menu_context, self._serial
            self._call_callback("close")
            if context is self._menu_context and serial == self._serial and self._pending_serial != serial:
                self._clear_context()

    @Slot(int, result=bool)
    def activate(self, index):
        self._check_thread()
        if type(index) is not int or not 0 <= index < len(self._matches) or not self.get("opened"):
            return False
        action = self._matches[index]
        context, serial = self._menu_context, self._serial
        if action is None or not action.available or context is None or not self._context_active(context):
            return False
        app = self.application
        self._pending_serial = serial
        self._hide()

        def execute():
            try:
                if (
                    not self._removed
                    and serial == self._serial
                    and self._context_active(context)
                    and action.application in (None, app)
                ):
                    action.trigger()
            finally:
                if self._pending_serial == serial:
                    self._pending_serial = None
                if not self._removed and self._menu_context is context and not self.get("opened"):
                    self._clear_context()

        app.call_soon(execute)
        return True

    @staticmethod
    def _context_active(context):
        source = context.source
        return source is None or (
            shiboken6.isValid(source)
            and not source._removed
            and source.native is not None
            and source.native.isVisible()
            and source.native.isEnabled()
            and source.get("context_data") == context.data
        )


class _MenuSource:
    def _prepare(self):
        if self.menu._removed or _host(self) is not self.menu.owner:
            raise ValueError("The menu and source must belong to the same window")


class ContextArea(_MenuSource, Column):
    kind = "context_area"
    defaults = {"context_data": None}

    def __init__(self, *, menu, **properties):
        if not isinstance(menu, ContextMenu):
            raise TypeError("menu must be a ContextMenu")
        self.menu = menu
        super().__init__(**properties)

    @Slot(float, float, bool)
    def showContext(self, x, y, keyboard):
        self.menu.open_for(self, x, y, keyboard=keyboard)


class MenuButton(_MenuSource, Button):
    defaults = {"context_data": None, "variant": "secondary"}

    def __init__(self, text="Actions ▾", *, menu, **properties):
        if not isinstance(menu, ContextMenu):
            raise TypeError("menu must be a ContextMenu")
        self.menu = menu
        super().__init__(text, **properties)

    @Slot(str, "QVariant")
    def dispatch(self, event, value):
        if not self._removed and event == "click":
            if self.native is None:
                raise RuntimeError("Build the button before opening the menu")
            self.menu.open_for(self, 0, self.native.height(), keyboard=True)
        super().dispatch(event, value)

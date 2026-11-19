# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Searchable command palette sharing the application's existing Actions."""

import unicodedata
import shiboken6
from PySide6.QtCore import Property, Signal, Slot
from .core import Component, _AUTO_PARENT, _parent
from .components import Action


def _normalize(text):
    return "".join(char for char in unicodedata.normalize("NFKD", text.casefold()) if not unicodedata.combining(char))


def _label(text):
    return text.replace("&&", "\0").replace("&", "").replace("\0", "&")


class CommandPalette(Component):
    kind = "command_palette"
    defaults = {
        "title": "Commands",
        "placeholder": "Search commands…",
        "query": "",
        "shortcut": "Ctrl+K",
        "opened": False,
        "index": -1,
        "width": 620,
    }
    resultsChanged = Signal()

    def __init__(self, *, actions=None, parent=_AUTO_PARENT, **properties):
        owner = _parent.get() if parent is _AUTO_PARENT else parent
        if not isinstance(owner, Component) or owner.kind not in {"app", "window"}:
            raise ValueError("CommandPalette requires an App or Window parent")
        self._sources = []
        self._observed = []
        self._matches = []
        self._results = []
        self._automatic = actions is None
        if actions is not None:
            self._validate_actions(actions, owner.application, owner.thread())
        super().__init__(parent=owner, **properties)
        if actions is not None:
            self.set_actions(actions)

    def _validate(self, properties):
        super()._validate(properties)
        if "query" in properties and not isinstance(properties["query"], str):
            raise TypeError("query must be a string")
        if "index" in properties and (type(properties["index"]) is not int or properties["index"] < -1):
            raise ValueError("index must be an integer greater than or equal to -1")
        if "width" in properties and not 240 <= properties["width"] <= 2**20:
            raise ValueError("width must be between 240 and 1048576")

    @Property("QVariantList", notify=resultsChanged)
    def results(self):
        from copy import deepcopy

        return deepcopy(self._results)

    def _check_thread(self):
        app = self.application
        if self._removed or app is None:
            raise RuntimeError("The palette has been removed")
        app._runtime.assert_thread()

    def _replace_sources(self, actions):
        for node in self._observed:
            if shiboken6.isValid(node):
                node.stateChanged.disconnect(self._source_changed)
                node.destroyed.disconnect(self._source_changed)
        self._sources = list(actions)
        observed = set()
        for action in self._sources:
            node = action
            while node is not None and node.kind not in {"app", "window"}:
                observed.add(node)
                node = node.owner
        self._observed = list(observed)
        for node in self._observed:
            node.stateChanged.connect(self._source_changed)
            node.destroyed.connect(self._source_changed)
        self._refresh()

    @staticmethod
    def _validate_actions(actions, app, thread):
        if not isinstance(actions, (list, tuple)) or any(not isinstance(a, Action) for a in actions):
            raise TypeError("actions must be a list of Action objects")
        if len(set(actions)) != len(actions):
            raise ValueError("Duplicate actions")
        if any(
            not shiboken6.isValid(a) or a._removed or a.application not in (None, app) or a.thread() != thread
            for a in actions
        ):
            raise ValueError("Actions must be active and belong to the same thread and application")

    def set_actions(self, actions):
        """Replace the explicit collection; Actions may also be detached."""
        self._check_thread()
        self._validate_actions(actions, self.application, self.thread())
        self._automatic = False
        self._replace_sources(actions)
        return self

    def _prepare(self):
        if self._automatic:

            def walk(node):
                for child in node.children:
                    if child.kind != "window":
                        yield child
                        yield from walk(child)

            self._replace_sources([node for node in walk(self.owner) if isinstance(node, Action)])

    def set(self, **properties):
        old_query = self.get("query")
        super().set(**properties)
        if "query" in properties and old_query != properties["query"]:
            self._refresh(reset=True)
        return self

    @Slot()
    def _source_changed(self):
        self._refresh()

    def _refresh(self, *, reset=False):
        if self._removed:
            return
        old_index = self.get("index")
        current = self._matches[old_index] if 0 <= old_index < len(self._matches) else None
        tokens = _normalize(self.get("query")).split()
        ranked = []
        for action in self._sources:
            if not shiboken6.isValid(action) or action._removed or not action.get("visible", True):
                continue
            text = _label(action.get("text"))
            haystack = _normalize(
                " ".join(
                    [
                        text,
                        action.get("description"),
                        action.get("category"),
                        action.get("shortcut"),
                        *action.get("keywords"),
                    ]
                )
            )
            if all(token in haystack for token in tokens):
                title = _normalize(text)
                query = " ".join(tokens)
                score = 0 if title == query else (1 if title.startswith(query) else 2)
                ranked.append(
                    (
                        score,
                        action,
                        {
                            "text": text,
                            "description": action.get("description"),
                            "category": action.get("category"),
                            "shortcut": action.get("shortcut"),
                            "enabled": action.available,
                            "checkable": action.get("checkable"),
                            "checked": action.get("checked"),
                        },
                    )
                )
        ranked.sort(key=lambda entry: entry[0])
        self._matches = [entry[1] for entry in ranked]
        self._results = [entry[2] for entry in ranked]
        if not reset and current in self._matches and current.available:
            index = self._matches.index(current)
        else:
            index = next((i for i, entry in enumerate(self._results) if entry["enabled"]), -1)
        Component.set(self, index=index)
        self.resultsChanged.emit()

    @Slot()
    def open(self):
        self._check_thread()
        for sibling in list(self.owner.children):
            if sibling.kind == "context_menu" and sibling.get("opened"):
                sibling.close()
        self._prepare()
        self.set(query="")
        self._refresh(reset=True)
        self.set(opened=True)
        if self.native is not None:
            self.native.focusSearch()
        return self

    @Slot()
    def close(self):
        if not self._removed:
            self.set(opened=False)
        return self

    @Slot(str)
    def search(self, text):
        self.set(query=text)

    @Slot(int)
    def move(self, step):
        self._check_thread()
        if type(step) is not int or step not in (-1, 1):
            raise ValueError("step must be -1 or 1")
        enabled = [i for i, entry in enumerate(self._results) if entry["enabled"]]
        if enabled:
            index = self.get("index")
            position = enabled.index(index) if index in enabled else (-1 if step == 1 else 0)
            self.set(index=enabled[(position + step) % len(enabled)])

    @Slot(int, result=bool)
    def activate(self, index):
        self._check_thread()
        if type(index) is not int or not 0 <= index < len(self._matches):
            return False
        action = self._matches[index]
        if not action.available:
            self._refresh()
            return False
        self.close()
        app = self.application

        def execute():
            if not self._removed and (action.application in (None, app)):
                action.trigger()

        app.call_soon(execute)
        return True

# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Bounded, failure-aware undo history, independent of Qt Widgets."""

from dataclasses import dataclass
from PySide6.QtCore import QObject, Property, Signal, Slot
from .models import ui_thread


@dataclass
class _Command:
    text: str
    redo: object
    undo: object


class UndoStack(QObject):
    stateChanged = Signal()

    def __init__(self, *, limit=100, parent=None):
        super().__init__(parent)
        if type(limit) is not int or limit < 1:
            raise ValueError("limit must be a positive integer")
        self.limit = limit
        self._commands, self._index, self._clean, self._busy = [], 0, 0, False

    @Property("QVariantMap", notify=stateChanged)
    def state(self):
        return {
            "can_undo": self.can_undo,
            "can_redo": self.can_redo,
            "undo_text": self.undo_text,
            "redo_text": self.redo_text,
            "count": len(self._commands),
            "index": self._index,
            "clean": self.is_clean,
        }

    @property
    def can_undo(self):
        return self._index > 0

    @property
    def can_redo(self):
        return self._index < len(self._commands)

    @property
    def undo_text(self):
        return self._commands[self._index - 1].text if self.can_undo else ""

    @property
    def redo_text(self):
        return self._commands[self._index].text if self.can_redo else ""

    @property
    def is_clean(self):
        return self._clean == self._index

    def _run(self, callback):
        ui_thread(self)
        if self._busy:
            raise RuntimeError("The history does not allow reentrant operations")
        self._busy = True
        try:
            callback()
        finally:
            self._busy = False

    def execute(self, text, redo, undo):
        if not isinstance(text, str) or not text or not callable(redo) or not callable(undo):
            raise TypeError("Provide a name and callable redo/undo functions")
        self._run(redo)  # Failed callbacks never enter history or discard the redo branch.
        if self._clean > self._index:
            self._clean = -1
        del self._commands[self._index :]
        self._commands.append(_Command(text, redo, undo))
        self._index += 1
        if len(self._commands) > self.limit:
            del self._commands[0]
            self._index -= 1
            self._clean -= 1
        self.stateChanged.emit()
        return self

    @Slot(result=bool)
    def undo(self):
        ui_thread(self)
        if not self.can_undo:
            return False
        self._run(self._commands[self._index - 1].undo)
        self._index -= 1
        self.stateChanged.emit()
        return True

    @Slot(result=bool)
    def redo(self):
        ui_thread(self)
        if not self.can_redo:
            return False
        self._run(self._commands[self._index].redo)
        self._index += 1
        self.stateChanged.emit()
        return True

    @Slot()
    def clear(self):
        ui_thread(self)
        if self._busy:
            raise RuntimeError("The history is executing an operation")
        self._commands, self._index, self._clean = [], 0, 0
        self.stateChanged.emit()

    def mark_clean(self):
        ui_thread(self)
        self._clean = self._index
        self.stateChanged.emit()

    def create_actions(self, parent):
        from .components import Action

        undo = Action("Undo", parent=parent, shortcut="Ctrl+Z", on_trigger=self.undo)
        redo = Action("Redo", parent=parent, shortcut="Ctrl+Shift+Z", on_trigger=self.redo)

        def sync():
            if not undo._removed:
                undo.set(text="Undo" + (": " + self.undo_text if self.can_undo else ""), enabled=self.can_undo)
            if not redo._removed:
                redo.set(text="Redo" + (": " + self.redo_text if self.can_redo else ""), enabled=self.can_redo)

        self.stateChanged.connect(sync)
        sync()
        return undo, redo

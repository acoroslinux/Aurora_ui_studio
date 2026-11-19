# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Qt item models: data stays in Python rather than a serialized component state map."""

from copy import deepcopy
import csv
import math
from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt, Signal, QThread


def ui_thread(obj):
    if QThread.currentThread() != obj.thread():
        raise RuntimeError("Update the model on the main thread; use App.call_soon().")


class TableModel(QAbstractTableModel):
    edited = Signal(int, int, object)
    validationFailed = Signal(str)

    def __init__(self, columns, rows=(), *, types=None, validators=None, undo_stack=None, parent=None):
        super().__init__(parent)
        if not isinstance(columns, (list, tuple)) or not all(isinstance(c, str) for c in columns):
            raise TypeError("columns must contain column names")
        from .history import UndoStack

        if undo_stack is not None and not isinstance(undo_stack, UndoStack):
            raise TypeError("undo_stack must be an UndoStack or None")
        if undo_stack is not None and undo_stack.thread() != self.thread():
            raise RuntimeError("The history and model must belong to the same thread")
        self.undo_stack = undo_stack
        self.columns = list(columns)
        self.types = list(types) if types is not None else [None] * len(columns)
        if len(self.types) != len(columns) or any(t not in (None, str, int, float, bool) for t in self.types):
            raise ValueError("types must contain one type per column: str, int, float, bool or None")
        self.validators = dict(validators or {})
        if any(type(c) is not int or not 0 <= c < len(columns) or not callable(v) for c, v in self.validators.items()):
            raise ValueError("validators must map column indices to callables")
        self.last_error = ""
        self._rows = self._validate_rows(rows)

    def _convert(self, column, value):
        target = self.types[column]
        if target is bool:
            if isinstance(value, str):
                choices = {"true": True, "false": False, "1": True, "0": False}
                if value.lower() not in choices:
                    raise ValueError("Use true, false, 1 or 0")
                value = choices[value.lower()]
            elif type(value) not in (bool, int) or value not in (0, 1):
                raise ValueError("Invalid boolean")
            else:
                value = bool(value)
        elif target is int:
            if isinstance(value, bool) or isinstance(value, float) and not value.is_integer():
                raise ValueError("An integer is required")
            value = int(value)
        elif target is not None:
            value = target(value)
        if type(value) not in (str, int, float, bool, type(None)):
            raise TypeError("Cells must contain scalar values")
        if isinstance(value, float) and not math.isfinite(value):
            raise ValueError("The number must be finite")
        validator = self.validators.get(column)
        if validator:
            error = validator(value)
            if error:
                raise ValueError(str(error))
        return value

    def _validate_rows(self, rows):
        result = []
        for row in rows:
            if not isinstance(row, (list, tuple)) or len(row) != len(self.columns):
                raise ValueError("Each row must have one cell per column")
            result.append([self._convert(c, value) for c, value in enumerate(row)])
        return result

    @property
    def rows(self):
        return deepcopy(self._rows)

    def row(self, index):
        return deepcopy(self._rows[index])

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self._rows)

    def columnCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.columns)

    def roleNames(self):
        return {int(Qt.ItemDataRole.DisplayRole): b"display", int(Qt.ItemDataRole.EditRole): b"edit"}

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if index.isValid() and 0 <= index.row() < len(self._rows) and 0 <= index.column() < len(self.columns):
            if role in (Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.EditRole):
                return self._rows[index.row()][index.column()]
        return None

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if role == Qt.ItemDataRole.DisplayRole:
            if orientation == Qt.Orientation.Horizontal and 0 <= section < len(self.columns):
                return self.columns[section]
            if orientation == Qt.Orientation.Vertical:
                return section + 1
        return None

    def flags(self, index):
        return (
            (Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEditable)
            if index.isValid()
            else Qt.ItemFlag.NoItemFlags
        )

    def setData(self, index, value, role=Qt.ItemDataRole.EditRole):
        ui_thread(self)
        if (
            role != Qt.ItemDataRole.EditRole
            or not index.isValid()
            or not 0 <= index.row() < len(self._rows)
            or not 0 <= index.column() < len(self.columns)
        ):
            return False
        try:
            value = self._convert(index.column(), value)
        except (ValueError, TypeError, OverflowError) as error:
            self.last_error = str(error)
            self.validationFailed.emit(self.last_error)
            return False
        self.last_error = ""
        if self._rows[index.row()][index.column()] != value:
            row, column = index.row(), index.column()
            before = self._rows[row][column]
            if self.undo_stack is not None:
                self.undo_stack.execute(
                    f"Edit {self.columns[column]}",
                    lambda: self._write_cell(row, column, value),
                    lambda: self._write_cell(row, column, before),
                )
            else:
                self._write_cell(row, column, value)
        return True

    def _write_cell(self, row, column, value):
        ui_thread(self)
        self._rows[row][column] = value
        index = self.index(row, column)
        self.dataChanged.emit(index, index, [int(Qt.ItemDataRole.DisplayRole), int(Qt.ItemDataRole.EditRole)])
        self.edited.emit(row, column, value)

    def _clear_history(self):
        if self.undo_stack is not None:
            self.undo_stack.clear()

    def append_rows(self, rows):
        ui_thread(self)
        values = self._validate_rows(rows)
        if values:
            self._clear_history()
            start = len(self._rows)
            self.beginInsertRows(QModelIndex(), start, start + len(values) - 1)
            self._rows.extend(values)
            self.endInsertRows()

    def remove_rows(self, row, count=1):
        ui_thread(self)
        if type(row) is not int or type(count) is not int or count < 1 or row < 0 or row + count > len(self._rows):
            raise IndexError("Rows out of range")
        self._clear_history()
        self.beginRemoveRows(QModelIndex(), row, row + count - 1)
        del self._rows[row : row + count]
        self.endRemoveRows()

    def set_rows(self, rows):
        ui_thread(self)
        values = self._validate_rows(rows)
        self._clear_history()
        self.beginResetModel()
        self._rows = values
        self.endResetModel()

    def load_csv(self, path):
        with open(path, encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.reader(stream))
        if not rows or rows[0] != self.columns:
            raise ValueError("The CSV header does not match the model")
        self.set_rows(rows[1:])

    def export_csv(self, path):
        with open(path, "w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(self.columns)
            writer.writerows(self._rows)

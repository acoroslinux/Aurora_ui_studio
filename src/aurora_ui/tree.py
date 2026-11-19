# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Hierarchical data with stable IDs and a real QAbstractItemModel."""

from copy import deepcopy
from dataclasses import dataclass, field
import json
from PySide6.QtCore import QAbstractItemModel, QItemSelectionModel, QModelIndex, QObject, Property, Qt, Signal, Slot
from .core import Component
from .models import ui_thread


@dataclass(eq=False)
class _Node:
    key: str
    text: str
    data: object = None
    parent: object = None
    row: int = 0
    children: list = field(default_factory=list)


class TreeModel(QAbstractItemModel):
    validationFailed = Signal(str)
    IdRole = int(Qt.ItemDataRole.UserRole) + 1
    DataRole = IdRole + 1

    def __init__(self, nodes=(), *, parent=None):
        super().__init__(parent)
        self._root = _Node("", "")
        self._ids = {}
        children, ids = self._parse(nodes, self._root, set())
        self._root.children, self._ids = children, ids

    def _parse(self, nodes, parent, used):
        children, ids = [], {}
        for row, node in enumerate(nodes):
            if not isinstance(node, dict):
                raise TypeError("Each node must be a dictionary")
            key, text = node.get("id"), node.get("text")
            if not isinstance(key, str) or not key or key in used:
                raise ValueError("Each node requires a unique, nonempty string id")
            if not isinstance(text, str) or not text.strip():
                raise ValueError("Node text cannot be empty")
            nested = node.get("children", [])
            if not isinstance(nested, list):
                raise TypeError("children must be a list")
            data = deepcopy(node.get("data"))
            json.dumps(data, allow_nan=False)
            used.add(key)
            item = _Node(key, text, data, parent, row)
            item.children, nested_ids = self._parse(nested, item, used)
            children.append(item)
            ids[key] = item
            ids.update(nested_ids)
        return children, ids

    def roleNames(self):
        return {
            int(Qt.ItemDataRole.DisplayRole): b"display",
            int(Qt.ItemDataRole.EditRole): b"edit",
            self.IdRole: b"nodeId",
            self.DataRole: b"nodeData",
        }

    def rowCount(self, parent=QModelIndex()):
        if parent.isValid() and parent.column() != 0:
            return 0
        return len((parent.internalPointer() if parent.isValid() else self._root).children)

    def columnCount(self, parent=QModelIndex()):
        return 1

    def index(self, row, column=0, parent=QModelIndex()):
        if column != 0 or row < 0 or parent.isValid() and parent.column() != 0:
            return QModelIndex()
        node = parent.internalPointer() if parent.isValid() else self._root
        return self.createIndex(row, 0, node.children[row]) if row < len(node.children) else QModelIndex()

    def parent(self, index):
        if not index.isValid():
            return QModelIndex()
        node = index.internalPointer().parent
        return QModelIndex() if node is self._root else self.createIndex(node.row, 0, node)

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        node = index.internalPointer()
        if role in (Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.EditRole):
            return node.text
        if role == self.IdRole:
            return node.key
        if role == self.DataRole:
            return deepcopy(node.data)
        return None

    def flags(self, index):
        return (
            (Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEditable)
            if index.isValid()
            else Qt.ItemFlag.NoItemFlags
        )

    def setData(self, index, value, role=Qt.ItemDataRole.EditRole):
        ui_thread(self)
        if not index.isValid() or role != Qt.ItemDataRole.EditRole:
            return False
        if not isinstance(value, str) or not value.strip():
            self.validationFailed.emit("The name cannot be empty")
            return False
        index.internalPointer().text = value
        self.dataChanged.emit(index, index, [int(Qt.ItemDataRole.DisplayRole), int(Qt.ItemDataRole.EditRole)])
        return True

    def index_for_id(self, key):
        node = self._ids.get(key)
        if node is None:
            raise KeyError(f"Node not found: {key}")
        return self.createIndex(node.row, 0, node)

    def node(self, key):
        item = self._ids[key]
        return {"id": item.key, "text": item.text, "data": deepcopy(item.data)}

    def append(self, node, *, parent_id=None):
        ui_thread(self)
        parent = self._root if parent_id is None else self._ids[parent_id]
        children, ids = self._parse([node], parent, set(self._ids))
        item = children[0]
        item.row = len(parent.children)
        parent_index = QModelIndex() if parent is self._root else self.index_for_id(parent.key)
        self.beginInsertRows(parent_index, item.row, item.row)
        parent.children.append(item)
        self._ids.update(ids)
        self.endInsertRows()

    def remove(self, key):
        ui_thread(self)
        node = self._ids[key]
        parent = node.parent
        parent_index = QModelIndex() if parent is self._root else self.index_for_id(parent.key)
        self.beginRemoveRows(parent_index, node.row, node.row)
        parent.children.pop(node.row)

        def erase(item):
            del self._ids[item.key]
            for child in item.children:
                erase(child)

        erase(node)
        for row, child in enumerate(parent.children):
            child.row = row
        self.endRemoveRows()

    def rename(self, key, text):
        return self.setData(self.index_for_id(key), text)

    def set_nodes(self, nodes):
        ui_thread(self)
        children, ids = self._parse(nodes, self._root, set())
        self.beginResetModel()
        self._root.children, self._ids = children, ids
        self.endResetModel()


class Tree(Component):
    kind = "tree"
    defaults = {"height": 320, "selected_id": "", "editable": False, "error": ""}
    events = ("select", "edit")

    def __init__(self, *, nodes=None, model=None, **properties):
        if model is not None and (not isinstance(model, TreeModel) or nodes is not None):
            raise TypeError("Use either nodes or a TreeModel, not both")
        owned = model is None
        self.model = model or TreeModel(nodes or [])
        super().__init__(**properties)
        if owned:
            self.model.setParent(self)
        self._selection = QItemSelectionModel(self.model, self)
        self._selection.currentChanged.connect(self._selected)
        self.model.dataChanged.connect(self._edited)
        self.model.validationFailed.connect(self._error)
        self.model.modelReset.connect(self._reset_selection)

    @Property(QObject, constant=True)
    def qt_model(self):
        return self.model

    @Property(QObject, constant=True)
    def qt_selection(self):
        return self._selection

    def _selected(self, current, previous):
        if self._removed:
            return
        key = self.model.data(current, TreeModel.IdRole) if current.isValid() else ""
        self.set(selected_id=key)
        self._call_callback("select", self.model.node(key) if key else None)

    def _reset_selection(self):
        if self._removed:
            return
        self.set(selected_id="")

    def _edited(self, first, last, roles=None):
        if self._removed:
            return
        self.set(error="")
        self._call_callback("edit", self.model.node(self.model.data(first, TreeModel.IdRole)))

    @Slot(str)
    def _error(self, message):
        if self._removed:
            return
        self.set(error=message)

    def _view(self):
        ui_thread(self)
        if self.native is None:
            raise RuntimeError("Build the tree view before expanding nodes")
        return self.native.findChild(QObject, "aurora_tree_view")

    def expand(self, key):
        view = self._view()
        index = self.model.index_for_id(key)
        ancestors = []
        current = index
        while current.isValid():
            ancestors.append(current)
            current = self.model.parent(current)
        for current in reversed(ancestors):
            row = view.rowAtIndex(current)
            if row >= 0:
                view.expand(row)

    def collapse(self, key):
        row = self._view().rowAtIndex(self.model.index_for_id(key))
        if row >= 0:
            self._view().collapse(row)

    def expand_all(self):
        self._view().expandRecursively(-1, -1)

    def collapse_all(self):
        self._view().collapseRecursively(-1)

    def select(self, key):
        ui_thread(self)
        index = self.model.index_for_id(key)
        if self.native is not None:
            parent = self.model.parent(index)
            if parent.isValid():
                self.expand(self.model.data(parent, TreeModel.IdRole))
        self._selection.setCurrentIndex(
            index, QItemSelectionModel.SelectionFlag.ClearAndSelect | QItemSelectionModel.SelectionFlag.Rows
        )

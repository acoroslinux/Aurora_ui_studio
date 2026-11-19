# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Components backed by Qt item models, without copying all rows on .set()."""

import csv
from PySide6.QtCore import (
    QAbstractItemModel,
    QItemSelectionModel,
    QObject,
    Property,
    QSortFilterProxyModel,
    QModelIndex,
    Qt,
    Slot,
    Signal,
    QUrl,
)
from .core import Component
from .models import TableModel, ui_thread


class _DataProxy(QSortFilterProxyModel):
    def __init__(self, parent):
        super().__init__(parent)
        from .paging import PagedTableModel

        source = parent.source_model
        # Only exact built-ins have the scalar representation assumed here.
        self._plain_source = source if type(source) in (TableModel, PagedTableModel) else None

    def _plain_model(self):
        return self._plain_source

    def lessThan(self, left, right):
        source = self._plain_model()
        column = left.column()
        if source is not None and source.types[column] in (int, float, bool):
            return source._rows[left.row()][column] < source._rows[right.row()][column]
        return super().lessThan(left, right)

    def filterAcceptsRow(self, row, parent):
        from .filters import matches

        table = self.parent()
        source = self._plain_model()
        query = table._state["filter_text"]
        # Direct access avoids repeated Python/C++ data() crossings. Floats and
        # untyped/custom sources retain Qt's exact display-string conversions.
        simple = source is not None and all(kind in (str, int, bool) for kind in source.types)
        if simple:
            needle = query.casefold()
            if needle and not any(needle in str(value).casefold() for value in source._rows[row]):
                return False
        elif not super().filterAcceptsRow(row, parent):
            return False
        rules = table._state["column_filters"]
        if not rules:
            return True
        if source is not None:
            values = (matches(source._rows[row][rule["column"]], rule) for rule in rules)
        else:
            source = self.sourceModel()
            values = (
                matches(source.data(source.index(row, rule["column"], parent), Qt.ItemDataRole.EditRole), rule)
                for rule in rules
            )
        return all(values) if table._state["filter_mode"] == "all" else any(values)

    def flags(self, index):
        flags = super().flags(index)
        table = self.parent()
        configs = table._state["column_cells"]
        kind = (
            configs[index.column()].get("type", "text")
            if index.isValid() and configs and index.column() < len(configs)
            else "text"
        )
        if not table._state["editable"] or kind != "text":
            flags &= ~Qt.ItemFlag.ItemIsEditable
        return flags

    # Quick TableView may prefetch during layout, even away from the end.
    # Paged sources are requested explicitly by the visible viewport instead.
    def canFetchMore(self, parent=QModelIndex()):
        from .paging import PagedTableModel

        return False if isinstance(self.sourceModel(), PagedTableModel) else super().canFetchMore(parent)

    def fetchMore(self, parent=QModelIndex()):
        from .paging import PagedTableModel

        if not isinstance(self.sourceModel(), PagedTableModel):
            super().fetchMore(parent)


class DataTable(Component):
    loadStatusChanged = Signal()
    columnLayoutChanged = Signal()
    kind = "data_table"
    defaults = {
        "height": 340,
        "filter_text": "",
        "sort_column": -1,
        "descending": False,
        "editable": False,
        "multiple": False,
        "selected_rows": [],
        "index": -1,
        "column_widths": [],
        "error": "",
        "column_order": [],
        "hidden_columns": [],
        "movable_columns": True,
        "column_cells": [],
        "column_filters": [],
        "filter_mode": "all",
    }
    events = ("select", "selection", "edit", "column_move", "cell_action")

    def __init__(self, *, model, **properties):
        if not isinstance(model, QAbstractItemModel):
            raise TypeError("model must be a QAbstractItemModel, such as TableModel")
        self.source_model = model
        self._known_column_count = model.columnCount()
        self._native_order = list(range(self._known_column_count))
        self._applying_columns = False
        self._column_sync_pending = False
        self._widths_dirty = True
        self._schema_changing = False
        self._reset_native_columns = False
        self._reset_widths = None
        self._model_change_pending = False
        super().__init__(**properties)
        # Handle schema notifications before the proxy forwards them to the view.
        for signal in (model.columnsAboutToBeInserted, model.columnsAboutToBeRemoved, model.modelAboutToBeReset):
            signal.connect(self._model_about_to_change)
        for signal in (model.columnsInserted, model.columnsRemoved, model.modelReset):
            signal.connect(self._schema_changed)
        self._proxy = _DataProxy(self)
        self._proxy.setSourceModel(model)
        self._proxy.setFilterKeyColumn(-1)
        self._proxy.setFilterCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self._proxy.setSortCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self._selection = QItemSelectionModel(self._proxy, self)
        self._selection.selectionChanged.connect(self._selection_changed)
        self._selection.currentChanged.connect(self._current_changed)
        model.dataChanged.connect(self._edited)
        if hasattr(model, "validationFailed"):
            model.validationFailed.connect(self._validation_error)
        if hasattr(model, "statusChanged"):
            model.statusChanged.connect(self._load_changed)
        self._apply_view()
        for signal in (model.rowsRemoved, model.rowsInserted, model.modelReset):
            signal.connect(self._refresh_selection)
        if self.get("selected_rows"):
            self.select_rows(self.get("selected_rows"))
        elif self.get("index") >= 0:
            self.select_rows([self.get("index")])

    def _refresh_selection(self, *args):
        if self._removed:
            return
        self._selection_changed()
        self._current_changed(self._selection.currentIndex(), self._selection.currentIndex())

    def _validate(self, properties):
        super()._validate(properties)
        state = {**self._state, **properties}
        if "index" in properties and (
            type(state["index"]) is not int or not -1 <= state["index"] < self.source_model.rowCount()
        ):
            raise ValueError("Invalid selected row")
        if "selected_rows" in properties and (
            not isinstance(state["selected_rows"], list)
            or any(
                type(row) is not int or not 0 <= row < self.source_model.rowCount() for row in state["selected_rows"]
            )
        ):
            raise ValueError("Invalid selected rows")
        if not state["multiple"] and len(state["selected_rows"]) > 1 and "selected_rows" in properties:
            raise ValueError("Enable multiple=True to select multiple rows")
        if type(state["sort_column"]) is not int or not -1 <= state["sort_column"] < self.source_model.columnCount():
            raise ValueError("Invalid sort column")
        if not isinstance(state["column_widths"], list) or any(
            type(v) not in (int, float) or v < 36 for v in state["column_widths"]
        ):
            raise ValueError("Column widths must be numbers greater than or equal to 36")
        count = self.source_model.columnCount()
        from .cells import validate_cell
        from .filters import validate_filters

        configs = state["column_cells"]
        if not isinstance(configs, list) or configs and len(configs) != count:
            raise ValueError("column_cells requires one configuration per column, or []")
        for config in configs:
            validate_cell(config)
        validate_filters(state["column_filters"], count)
        if state["filter_mode"] not in ("all", "any"):
            raise ValueError("filter_mode must be all or any")
        order, hidden = state["column_order"], state["hidden_columns"]
        if not isinstance(order, list) or (
            order
            and (len(order) != count or any(type(c) is not int for c in order) or sorted(order) != list(range(count)))
        ):
            raise ValueError("column_order must be a permutation of all columns, or []")
        if (
            not isinstance(hidden, list)
            or len(set(hidden)) != len(hidden)
            or any(type(c) is not int or not 0 <= c < count for c in hidden)
        ):
            raise ValueError("hidden_columns must contain unique, valid column indices")
        if type(state["movable_columns"]) is not bool:
            raise TypeError("movable_columns must be bool")

    @property
    def column_order(self):
        if self._column_sync_pending and sorted(self._native_order) == list(range(self.source_model.columnCount())):
            return list(self._native_order)
        return self.get("column_order") or list(range(self.source_model.columnCount()))

    @property
    def visible_columns(self):
        hidden = set(self.get("hidden_columns"))
        return [column for column in self.column_order if column not in hidden]

    @Slot()
    def _model_about_to_change(self, *args):
        if self._removed:
            return
        self._reset_widths = [self.column_width(c) for c in range(self.source_model.columnCount())]
        self._schema_changing = True
        if self.native is not None:
            view = self.native.findChild(QObject, "aurora_data_table")
            if view is not None:
                self._applying_columns = True
                try:
                    view.clearColumnReordering()
                    view.setProperty("selectionModel", None)
                    view.setProperty("model", None)
                    self._reset_native_columns = True
                finally:
                    self._applying_columns = False

    @Slot()
    def _schema_changed(self, *args):
        if self._removed:
            return
        count = self.source_model.columnCount()
        if count != self._known_column_count:
            self._known_column_count = count
            self._native_order = list(range(count))
            self._column_sync_pending = False
            Component.set(
                self,
                column_order=[],
                hidden_columns=[],
                column_widths=[],
                sort_column=-1,
                column_cells=[],
                column_filters=[],
            )
        elif self._reset_widths is not None:
            Component.set(self, column_widths=self._reset_widths)
        self._reset_widths = None
        self._widths_dirty = True
        if self._built and not self._model_change_pending:
            self._model_change_pending = True
            self.application.call_soon(self._finish_model_change)
        elif not self._built:
            self._schema_changing = False

    def _finish_model_change(self):
        self._model_change_pending = False
        self._schema_changing = False
        if not self._removed:
            self._apply_view()
            self.columnLayoutChanged.emit()
            self.applyColumnLayout()

    @Slot(int, result=str)
    def columnLabel(self, column):
        return str(self.source_model.headerData(column, Qt.Orientation.Horizontal) or "")

    @Slot(int, result=int)
    def visualToLogical(self, visual):
        return self._native_order[visual] if 0 <= visual < len(self._native_order) else visual

    def _read_native_order(self, view):
        count = self.source_model.columnCount()
        order = [-1] * count
        for logical in range(count):
            visual = view.columnAtIndex(self._proxy.index(0, logical))
            if not 0 <= visual < count or order[visual] != -1:
                return None
            order[visual] = logical
        return order

    @Slot()
    def applyColumnLayout(self):
        if self._removed or self.native is None or self._applying_columns or self._schema_changing:
            return
        view = self.native.findChild(QObject, "aurora_data_table")
        if view is None:
            return
        if self._reset_native_columns:
            self._reset_native_columns = False
            self._applying_columns = True
            try:
                # Rebind after a schema change: Qt 6.8 can retain stale move mappings.
                view.setProperty("selectionModel", None)
                view.setProperty("model", None)
                view.setProperty("model", self._proxy)
                view.setProperty("selectionModel", self._selection)
                self._native_order = list(range(self.source_model.columnCount()))
            finally:
                self._applying_columns = False
        # Qt 6.8 moveColumn can crash with no rows. Keep the requested order pending.
        if view.property("rows") > 0 and self._proxy.rowCount() > 0:
            actual = self._read_native_order(view)
            if actual is not None:
                self._native_order = actual
                self._applying_columns = True
                try:
                    for position, logical in enumerate(self.column_order):
                        previous = self._native_order.index(logical)
                        if previous != position:
                            view.moveColumn(previous, position)
                    if self._widths_dirty:
                        view.clearColumnWidths()
                        for logical, width in enumerate(self.get("column_widths")[: len(self._native_order)]):
                            view.setColumnWidth(self._native_order.index(logical), width)
                        self._widths_dirty = False
                finally:
                    self._applying_columns = False
        view.forceLayout()

    @Slot(int, int)
    def nativeColumnMoved(self, logical, visual):
        if self._removed or not 0 <= visual < len(self._native_order):
            return
        self._native_order[visual] = logical
        if self._applying_columns or self._column_sync_pending:
            return
        self._column_sync_pending = True
        self.application.call_soon(self._sync_native_columns)

    def _sync_native_columns(self):
        if not self._column_sync_pending:
            return
        self._column_sync_pending = False
        if self._removed or self.native is None:
            return
        if sorted(self._native_order) != list(range(self.source_model.columnCount())):
            return
        order = list(self._native_order)
        if order != (self.get("column_order") or list(range(self.source_model.columnCount()))):
            Component.set(self, column_order=order)
            self.columnLayoutChanged.emit()
            self._call_callback("column_move", {"order": order, "visible_columns": self.visible_columns})

    def move_column(self, column, position):
        ui_thread(self)
        count = self.source_model.columnCount()
        if any(type(v) is not int or not 0 <= v < count for v in (column, position)):
            raise ValueError("Invalid column or position")
        order = self.column_order
        order.remove(column)
        order.insert(position, column)
        return self.set(column_order=order)

    def hide_column(self, column):
        if type(column) is not int or not 0 <= column < self.source_model.columnCount():
            raise ValueError("Invalid column")
        return self.set(hidden_columns=sorted(set(self.get("hidden_columns")) | {column}))

    def show_column(self, column):
        if type(column) is not int or not 0 <= column < self.source_model.columnCount():
            raise ValueError("Invalid column")
        return self.set(hidden_columns=[c for c in self.get("hidden_columns") if c != column])

    def column_width(self, column):
        if type(column) is not int or not 0 <= column < self.source_model.columnCount():
            raise ValueError("Invalid column")
        configured = self.get("column_widths")
        if self.native is not None and not self._widths_dirty and column in self._native_order:
            view = self.native.findChild(QObject, "aurora_data_table")
            visual = self._native_order.index(column)
            width = view.explicitColumnWidth(visual)
            if width < 36:
                width = view.columnWidth(visual)
            if width >= 36:
                return width
        return configured[column] if column < len(configured) else 180

    @Property(QObject, constant=True)
    def qt_model(self):
        return self._proxy

    @Property("QVariantMap", notify=loadStatusChanged)
    def load_status(self):
        from .paging import PagedTableModel

        return (
            self.source_model.status
            if isinstance(self.source_model, PagedTableModel)
            else {
                "paged": False,
                "loading": False,
                "paused": False,
                "loaded": 0,
                "total": None,
                "has_more": False,
                "error": "",
                "auto_fetch": False,
            }
        )

    @Slot()
    def _load_changed(self):
        if not self._removed:
            self.loadStatusChanged.emit()

    @Slot()
    def load_more(self):
        from .paging import PagedTableModel

        if isinstance(self.source_model, PagedTableModel) and not self._removed:
            self.source_model.load_more()

    @Slot()
    def fetch_more(self):
        from .paging import PagedTableModel

        if isinstance(self.source_model, PagedTableModel) and not self._removed and self.source_model.canFetchMore():
            self.source_model.fetchMore()

    @Property(QObject, constant=True)
    def qt_selection(self):
        return self._selection

    def _apply_view(self):
        self._proxy.setFilterFixedString(self.get("filter_text"))
        self._proxy.invalidateFilter()
        self._proxy.sort(
            self.get("sort_column"),
            Qt.SortOrder.DescendingOrder if self.get("descending") else Qt.SortOrder.AscendingOrder,
        )

    def set(self, **properties):
        if "column_order" in properties:
            ui_thread(self)
            self._validate(properties)
            self._column_sync_pending = False
        result = super().set(**properties)
        if (
            hasattr(self, "_proxy")
            and {"filter_text", "sort_column", "descending", "column_filters", "filter_mode"} & properties.keys()
        ):
            self._apply_view()
            self._selection_changed()
        if hasattr(self, "_selection"):
            if "selected_rows" in properties:
                self.select_rows(properties["selected_rows"])
            elif "index" in properties:
                self.select_rows([] if properties["index"] == -1 else [properties["index"]])
            elif properties.get("multiple") is False and len(self.get("selected_rows")) > 1:
                self.select_rows(self.get("selected_rows")[-1:])
        if {"column_order", "hidden_columns", "column_widths"} & properties.keys():
            if "column_widths" in properties:
                self._widths_dirty = True
            self.columnLayoutChanged.emit()
            self.applyColumnLayout()
        return result

    def set_filters(self, rules, *, mode="all"):
        return self.set(column_filters=rules, filter_mode=mode)

    def clear_filters(self):
        return self.set(column_filters=[], filter_text="")

    def set_column_cell(self, column, config):
        if type(column) is not int or not 0 <= column < self.source_model.columnCount():
            raise ValueError("Invalid column")
        configs = self.get("column_cells") or [{} for _ in range(self.source_model.columnCount())]
        configs[column] = config
        return self.set(column_cells=configs)

    @Slot(int, int, result=bool)
    def canEdit(self, row, column):
        index = self._proxy.mapToSource(self._proxy.index(row, column))
        return bool(
            index.isValid() and self.get("editable") and self.source_model.flags(index) & Qt.ItemFlag.ItemIsEditable
        )

    @Slot(int, int, "QVariant", result=bool)
    def editProxy(self, row, column, value):
        index = self._proxy.mapToSource(self._proxy.index(row, column))
        if not self.canEdit(row, column):
            return False
        config = (self.get("column_cells") or [{}] * self.source_model.columnCount())[column]
        if config.get("type") == "select" and value not in config["items"]:
            return False
        return self.edit(index.row(), index.column(), value)

    @Slot(int, int)
    def activateCell(self, row, column):
        index = self._proxy.mapToSource(self._proxy.index(row, column))
        if index.isValid():
            self.activate_cell(index.row(), index.column())

    def activate_cell(self, row, column):
        ui_thread(self)
        if not self.get("enabled", True):
            return False
        index = self.source_model.index(row, column)
        if not index.isValid():
            raise IndexError("Cell out of range")
        configs = self.get("column_cells")
        if not configs or configs[column].get("type") != "button":
            raise ValueError("The cell is not a button")
        self._call_callback(
            "cell_action",
            {
                "row": row,
                "column": column,
                "value": self.source_model.data(index, Qt.ItemDataRole.EditRole),
                "row_data": [
                    self.source_model.data(self.source_model.index(row, c), Qt.ItemDataRole.EditRole)
                    for c in range(self.source_model.columnCount())
                ],
            },
        )
        return True

    @Slot(str, result=str)
    def cellImageSource(self, value):
        from pathlib import Path

        return (
            QUrl.fromLocalFile(str(Path(value).expanduser().resolve())).toString()
            if value and not QUrl(value).scheme()
            else value
        )

    def filter(self, text):
        return self.set(filter_text=text)

    def sort(self, column, *, descending=False):
        return self.set(sort_column=column, descending=descending)

    @Slot(int)
    def sortColumn(self, column):
        self.sort(column, descending=not self.get("descending") if column == self.get("sort_column") else False)

    @Slot(str)
    def _validation_error(self, message):
        if self._removed:
            return
        self.set(error=message)

    def _edited(self, top_left, bottom_right, roles=None):
        if self._removed:
            return
        self.set(error="")
        for row in range(top_left.row(), bottom_right.row() + 1):
            for column in range(top_left.column(), bottom_right.column() + 1):
                self._call_callback(
                    "edit",
                    {
                        "row": row,
                        "column": column,
                        "value": self.source_model.data(self.source_model.index(row, column), Qt.ItemDataRole.EditRole),
                    },
                )

    def _selection_changed(self, *args):
        if self._removed:
            return
        rows = sorted({self._proxy.mapToSource(index).row() for index in self._selection.selectedRows()})
        if rows != self.get("selected_rows"):
            super().set(selected_rows=rows)
            self._call_callback("selection", rows)

    def _current_changed(self, current, previous):
        if self._removed:
            return
        row = self._proxy.mapToSource(current).row() if current.isValid() else -1
        super().set(index=row)
        self._call_callback("select", row)

    def select_rows(self, rows):
        ui_thread(self)
        rows = list(dict.fromkeys(rows))
        if not self.get("multiple") and len(rows) > 1:
            raise ValueError("Enable multiple=True to select multiple rows")
        if any(type(row) is not int or not 0 <= row < self.source_model.rowCount() for row in rows):
            raise IndexError("Row out of range")
        self._selection.clearSelection()
        applied = False
        for row in rows:
            index = self._proxy.mapFromSource(self.source_model.index(row, 0))
            if index.isValid():
                applied = True
                self._selection.select(
                    index, QItemSelectionModel.SelectionFlag.Select | QItemSelectionModel.SelectionFlag.Rows
                )
                self._selection.setCurrentIndex(index, QItemSelectionModel.SelectionFlag.NoUpdate)
        if not applied:
            self._selection.clearCurrentIndex()

    @Slot(int, int, "QVariant", result=bool)
    def edit(self, row, column, value):
        ui_thread(self)
        if not self.get("editable"):
            raise ValueError("The table is not editable")
        if not 0 <= row < self.source_model.rowCount() or not 0 <= column < self.source_model.columnCount():
            raise IndexError("Cell out of range")
        if not self.source_model.flags(self.source_model.index(row, column)) & Qt.ItemFlag.ItemIsEditable:
            return False
        accepted = self.source_model.setData(self.source_model.index(row, column), value, Qt.ItemDataRole.EditRole)
        if not accepted and not self.get("error"):
            self.set(error="The model rejected the edit")
        return accepted

    def resize_column(self, column, width):
        if (
            type(column) is not int
            or not 0 <= column < self.source_model.columnCount()
            or type(width) not in (int, float)
            or width < 36
        ):
            raise ValueError("Invalid column or width")
        widths = [self.column_width(c) for c in range(self.source_model.columnCount())]
        widths[column] = width
        self.set(column_widths=widths)

    def export_csv(self, path, *, filtered=False, visible_only=False):
        if type(visible_only) is not bool:
            raise TypeError("visible_only must be bool")
        columns = self.visible_columns if visible_only else list(range(self.source_model.columnCount()))
        if visible_only and not columns:
            raise ValueError("There are no visible columns to export")
        model = self._proxy if filtered else self.source_model
        with open(path, "w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow([model.headerData(c, Qt.Orientation.Horizontal) for c in columns])
            for row in range(model.rowCount()):
                writer.writerow([model.data(model.index(row, c), Qt.ItemDataRole.DisplayRole) for c in columns])

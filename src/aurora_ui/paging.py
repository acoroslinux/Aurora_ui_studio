# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Incremental read-only tables with background providers and stale-result protection."""

from dataclasses import dataclass
import json
import weakref
import shiboken6
from PySide6.QtCore import QModelIndex, Property, Signal, Qt
from .models import TableModel, ui_thread


@dataclass(frozen=True)
class PageRequest:
    offset: int
    limit: int
    query: dict


@dataclass(frozen=True)
class PageResult:
    rows: list | tuple
    total: int | None = None
    has_more: bool | None = None


def _total(value):
    if value is not None and (type(value) is not int or not 0 <= value < 2**31):
        raise ValueError("total must be None or a nonnegative integer less than 2**31")
    return value


def _query(value):
    if not isinstance(value, dict) or any(not isinstance(key, str) for key in value):
        raise TypeError("query must be a JSON dictionary with string keys")
    return json.loads(json.dumps(value, allow_nan=False))


class PagedTableModel(TableModel):
    """A loader receives PageRequest in a worker and returns rows or PageResult."""

    statusChanged = Signal()
    pageLoaded = Signal(int, int)
    loadFailed = Signal(str)

    def __init__(
        self,
        columns,
        loader,
        *,
        app,
        page_size=100,
        query=None,
        total=None,
        auto_fetch=True,
        types=None,
        validators=None,
    ):
        from .core import App

        if not isinstance(app, App) or app._disposed:
            raise TypeError("app must be an active App")
        app._runtime.assert_thread()
        if not callable(loader):
            raise TypeError("loader must be callable")
        if type(page_size) is not int or not 1 <= page_size <= 10_000:
            raise ValueError("page_size must be an integer between 1 and 10000")
        if type(auto_fetch) is not bool:
            raise TypeError("auto_fetch must be bool")
        query = _query({} if query is None else query)
        total = _total(total)
        super().__init__(columns, types=types, validators=validators, parent=app)
        self._app_ref, self._loader = weakref.ref(app), loader
        self._page_size, self._query, self._auto_fetch = page_size, query, auto_fetch
        self._total, self._has_more = total, total != 0
        self._loading, self._paused, self._error = False, False, ""
        self._request_id, self._future = 0, None

    def _app(self):
        app = self._app_ref()
        if not shiboken6.isValid(self) or app is None or app._disposed:
            raise RuntimeError("The model or application has already been disposed")
        ui_thread(self)
        return app

    @Property("QVariantMap", notify=statusChanged)
    def status(self):
        return {
            "paged": True,
            "loading": self._loading,
            "paused": self._paused,
            "loaded": len(self._rows),
            "total": self._total,
            "has_more": self._has_more,
            "error": self._error,
            "auto_fetch": self._auto_fetch,
        }

    @property
    def query(self):
        return _query(self._query)

    def flags(self, index):
        return (
            (Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable) if index.isValid() else Qt.ItemFlag.NoItemFlags
        )

    def canFetchMore(self, parent=QModelIndex()):
        return (
            not parent.isValid()
            and self._auto_fetch
            and self._has_more
            and not self._loading
            and not self._paused
            and not self._error
        )

    def fetchMore(self, parent=QModelIndex()):
        if self.canFetchMore(parent):
            self.load_more()

    def load_more(self):
        app = self._app()
        if self._loading or not self._has_more:
            return None
        request = PageRequest(len(self._rows), self._page_size, self.query)
        self._request_id += 1
        token = self._request_id
        self._loading, self._paused, self._error = True, False, ""
        self.statusChanged.emit()
        if not shiboken6.isValid(self) or app._disposed or token != self._request_id:
            return None
        loader = self._loader
        model_ref = weakref.ref(self)

        def deliver(result, *, failed=False):
            model = model_ref()
            if model is not None and shiboken6.isValid(model) and token == model._request_id:
                if failed:
                    model._failed(str(result))
                else:
                    model._accept(request, result)

        try:
            # The worker closes over plain data and the provider, never the QObject model.
            future = app.run_task(
                lambda: loader(request), on_success=deliver, on_error=lambda error: deliver(error, failed=True)
            )
        except Exception as error:
            self._failed(str(error))
            return None
        self._future = future
        return future

    def _accept(self, request, result):
        try:
            if isinstance(result, PageResult):
                rows, total, more = result.rows, _total(result.total), result.has_more
            else:
                rows, total, more = result, None, None
            if not isinstance(rows, (list, tuple)) or len(rows) > request.limit:
                raise ValueError("The provider must return a list/tuple containing at most limit rows")
            if more is not None and type(more) is not bool:
                raise ValueError("has_more must be bool or None")
            values = self._validate_rows(rows)
            loaded = len(self._rows) + len(values)
            total = self._total if total is None else total
            if loaded >= 2**31 or total is not None and total < loaded:
                raise ValueError("The total is below the loaded row count or exceeds Qt limits")
            if more is None:
                more = loaded < total if total is not None else len(values) == request.limit
            if more and not values:
                raise ValueError("An empty page cannot indicate more results")
            if total is not None and more != (loaded < total):
                raise ValueError("total and has_more are inconsistent")
            if not more and total is None:
                total = loaded
        except Exception as error:
            self._failed(str(error))
            return
        self._total, self._has_more = total, more
        if values:
            self.beginInsertRows(QModelIndex(), request.offset, loaded - 1)
            self._rows.extend(values)
            self.endInsertRows()
        self._loading, self._future = False, None
        self.pageLoaded.emit(request.offset, len(values))
        if shiboken6.isValid(self):
            self.statusChanged.emit()

    def _failed(self, message):
        self._loading, self._future, self._error = False, None, message or "Failed to load the page"
        self.loadFailed.emit(self._error)
        if shiboken6.isValid(self):
            self.statusChanged.emit()

    def cancel(self):
        self._app()
        self._request_id += 1
        if self._future is not None:
            self._future.cancel()
        self._future, self._loading, self._paused = None, False, True
        self.statusChanged.emit()

    def reload(self, *, query=None, total=None):
        app = self._app()
        query = self.query if query is None else _query(query)
        total = _total(total)
        # Validate everything before invalidating an in-flight request.
        self.cancel()
        if not shiboken6.isValid(self) or app._disposed:
            return None
        self._loading = True  # Block Qt fetchMore re-entry during modelReset.
        self.beginResetModel()
        self._rows = []
        self._query, self._total, self._has_more = query, total, total != 0
        self._error, self._paused = "", False
        self.endResetModel()
        self._loading = False
        self.statusChanged.emit()
        return self.load_more()

    def setData(self, index, value, role=Qt.ItemDataRole.EditRole):
        self._app()
        self.last_error = "PagedTableModel is read-only; update the source and use reload()"
        self.validationFailed.emit(self.last_error)
        return False

    def append_rows(self, rows):
        raise TypeError("PagedTableModel is read-only; use load_more()")

    def remove_rows(self, row, count=1):
        raise TypeError("PagedTableModel is read-only; update the source and use reload()")

    def set_rows(self, rows):
        raise TypeError("PagedTableModel is read-only; use reload()")

    def load_csv(self, path):
        raise TypeError("Use TableModel to import and edit CSV")

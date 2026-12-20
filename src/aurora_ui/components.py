# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Public components. Every widget supports live .set() and layout properties."""

import re
from PySide6.QtCore import Property, Signal, Slot, QUrl, QThread
from PySide6.QtQml import QJSValue
from PySide6.QtGui import QColor
from .core import Component


class Column(Component):
    kind = "column"
    defaults = {"gap": 12, "padding": 0}


class Row(Column):
    kind = "row"


class Grid(Column):
    kind = "grid"
    defaults = {**Column.defaults, "columns": 2, "min_cell_width": 0}


class Card(Column):
    kind = "card"
    defaults = {"gap": 14, "padding": 24, "radius": 18}


class Scroll(Column):
    kind = "scroll"


class Tabs(Component):
    kind = "tabs"
    defaults = {"index": 0, "close_shortcut": "Ctrl+W"}
    events = ("select", "close_request")
    pagesChanged = Signal()
    currentChanged = Signal()

    def __init__(self, **properties):
        self._active_page = None
        self._observed_pages = []
        super().__init__(**properties)

    def _validate(self, properties):
        super()._validate(properties)
        if "close_shortcut" in properties and not isinstance(properties["close_shortcut"], str):
            raise TypeError("close_shortcut must be a string")
        if "index" in properties:
            index = properties["index"]
            if type(index) is not int or index < -1 or (self._built and not -1 <= index < len(self.children)):
                raise ValueError("Invalid tab index")

    def _check_thread(self):
        if self._removed:
            raise RuntimeError("The tabs have been removed")
        if QThread.currentThread() != self.thread():
            raise RuntimeError("Update tabs on the main thread; use App.call_soon().")

    def add(self, child, *, index=None):
        self._check_thread()
        return super().add(child, index=index)

    @property
    def current(self):
        return self._active_page

    @Property(int, notify=currentChanged)
    def currentUid(self):
        return self._active_page._uid if self._active_page is not None and self._active_page._uid is not None else -1

    @Property("QVariantList", notify=pagesChanged)
    def pages(self):
        return [
            {
                "uid": page._uid,
                "title": page.get("title"),
                "enabled": page.get("enabled", True),
                "closable": page.get("closable"),
                "tooltip": page.get("tooltip", ""),
            }
            for page in self.children
        ]

    @Slot()
    def _page_changed(self):
        if not self._removed:
            self.pagesChanged.emit()

    def _children_changed(self):
        import shiboken6

        was_empty = not self._observed_pages
        for page in self._observed_pages:
            if page not in self.children and shiboken6.isValid(page):
                page.stateChanged.disconnect(self._page_changed)
        for page in self.children:
            if page not in self._observed_pages:
                page.stateChanged.connect(self._page_changed)
            if self._built and page._uid is None:
                runtime = self.application._runtime
                page._uid, runtime.next_id = runtime.next_id, runtime.next_id + 1
        self._observed_pages = list(self.children)
        if self._active_page in self.children:
            index = self.children.index(self._active_page)
        elif self._active_page is not None or (self._built and (self.get("index") >= 0 or was_empty)):
            index = min(max(0, self.get("index")), len(self.children) - 1)
        else:
            index = self.get("index")
        self.set(index=index)
        self.pagesChanged.emit()

    def set(self, **properties):
        self._check_thread()
        self._validate(properties)
        previous = self._active_page
        if "index" in properties:
            index = properties["index"]
            self._active_page = self.children[index] if 0 <= index < len(self.children) else None
        result = super().set(**properties)
        if previous is not self._active_page:
            self.currentChanged.emit()
        return result

    def _prepare(self):
        index = self.get("index")
        if not self.children:
            self.set(index=-1)
        elif not -1 <= index < len(self.children):
            raise ValueError("Initial Tabs index out of range")

    def add_page(self, title="Page", *, index=None, select=True, **properties):
        self._check_thread()
        if type(select) is not bool:
            raise TypeError("select must be bool")
        page = Page(title=title, parent=None, **properties)
        self.add(page, index=index)
        if select:
            self.set(index=self.children.index(page))
        return page

    def move_page(self, page, index):
        self._check_thread()
        if page not in self.children or type(index) is not int or not 0 <= index < len(self.children):
            raise ValueError("Invalid page or position")
        if self.children.index(page) == index:
            return page
        self.children.remove(page)
        self.children.insert(index, page)
        if page.native is not None:
            after = next((p for p in self.children[index + 1 :] if p.native is not None), None)
            before = next((p for p in reversed(self.children[:index]) if p.native is not None), None)
            if after is not None:
                page.native.stackBefore(after.native)
            elif before is not None:
                page.native.stackAfter(before.native)
        self._children_changed()
        return page

    @Slot(int)
    def select_page(self, index):
        self._check_thread()
        if 0 <= index < len(self.children) and index != self.get("index") and self.children[index].get("enabled", True):
            self.dispatch("select", index)

    @Slot(int)
    def step(self, direction):
        self._check_thread()
        if type(direction) is not int or direction not in (-1, 1):
            raise ValueError("direction must be -1 or 1")
        enabled = [i for i, page in enumerate(self.children) if page.get("enabled", True)]
        if enabled:
            current = self.get("index")
            position = enabled.index(current) if current in enabled else (-1 if direction == 1 else 0)
            self.select_page(enabled[(position + direction) % len(enabled)])

    @Slot(int, result=bool)
    def request_close(self, index):
        self._check_thread()
        if type(index) is not int or not 0 <= index < len(self.children):
            return False
        page = self.children[index]
        if not page.get("closable") or not page.get("enabled", True):
            return False
        if "close_request" in self._callbacks:
            self._call_callback("close_request", page)
        else:
            page.remove()
        return True


class Page(Column):
    kind = "page"
    defaults = {**Column.defaults, "title": "Page", "closable": False}

    def _validate(self, properties):
        super()._validate(properties)
        if "closable" in properties and type(properties["closable"]) is not bool:
            raise TypeError("closable must be bool")

    def replace(self, replacement):
        owner = self.owner
        selected = isinstance(owner, Tabs) and owner.current is self
        result = super().replace(replacement)
        if selected:
            owner.set(index=owner.children.index(result))
        return result


class Text(Component):
    kind = "text"
    defaults = {"text": "", "size": 14, "weight": "normal", "color": "", "muted": False, "wrap": True}

    def __init__(self, text="", **kwargs):
        super().__init__(text=text, **kwargs)


class Button(Component):
    kind = "button"
    defaults = {
        "text": "",
        "variant": "primary",
        "checked": False,
        "checkable": False,
        "icon": "",
        "icon_size": 20,
        "padding": 18,
    }
    events = ("click", "toggle")

    def __init__(self, text="", **kwargs):
        super().__init__(text=text, **kwargs)

    def _validate(self, properties):
        from .icons import ICONS

        super()._validate(properties)
        if "icon" in properties and properties["icon"] != "" and properties["icon"] not in ICONS:
            raise ValueError("Unknown icon")
        if "icon_size" in properties and (
            type(properties["icon_size"]) not in (int, float) or properties["icon_size"] <= 0
        ):
            raise ValueError("icon_size must be positive")


class Input(Component):
    kind = "input"
    defaults = {
        "text": "",
        "placeholder": "",
        "password": False,  # nosec B105 -- a boolean UI property default, not a credential.
        "read_only": False,
        "required": False,
        "pattern": "",
        "error": "",
        "icon": "",
        "clearable": False,
    }
    events = ("input", "submit")

    def __init__(self, *, validator=None, **kwargs):
        if validator is not None and not callable(validator):
            raise TypeError("validator must be callable")
        self.validator = validator
        super().__init__(**kwargs)

    def _validate(self, properties):
        super()._validate(properties)
        from .icons import ICONS

        if "icon" in properties and properties["icon"] != "" and properties["icon"] not in ICONS:
            raise ValueError("Unknown icon")
        if "clearable" in properties and type(properties["clearable"]) is not bool:
            raise TypeError("clearable must be bool")
        if "pattern" in properties:
            re.compile(properties["pattern"])

    def set(self, **properties):
        if "text" in properties and properties["text"] != self.get("text"):
            properties.setdefault("error", "")
        return super().set(**properties)

    def validate(self):
        text = self.get("text")
        error = ""
        if self.get("required") and not text.strip():
            error = "This field is required."
        elif text and self.get("pattern") and not re.fullmatch(self.get("pattern"), text):
            error = "Invalid format."
        elif self.validator is not None:
            error = self.validator(text) or ""
            if not isinstance(error, str):
                raise TypeError("validator must return an error message or None")
        self.set(error=error)
        return not error


class TextArea(Input):
    kind = "textarea"
    defaults = {**Input.defaults, "wrap": True}
    events = ("input",)


class CheckBox(Component):
    kind = "checkbox"
    defaults = {"text": "", "checked": False}
    events = ("toggle",)


class Switch(CheckBox):
    kind = "switch"


class Select(Component):
    kind = "select"
    defaults = {"items": [], "index": 0}
    events = ("select",)


class Slider(Component):
    kind = "slider"
    defaults = {"value": 0, "minimum": 0, "maximum": 100, "step": 1}
    events = ("change",)


class Progress(Component):
    kind = "progress"
    defaults = {"value": 0, "minimum": 0, "maximum": 100, "indeterminate": False}


class SpinBox(Component):
    kind = "spinbox"
    defaults = {"value": 0, "minimum": 0, "maximum": 100, "step": 1}
    events = ("change",)


class Separator(Component):
    kind = "separator"
    defaults = {}


class Spacer(Component):
    kind = "spacer"
    defaults = {"fill_height": True, "fill_width": True}


class Image(Component):
    kind = "image"
    defaults = {"source": "", "width": 160, "height": 100}


class Table(Component):
    """Scrollable table. Selection/edit indices always refer to source rows."""

    kind = "table"
    viewChanged = Signal()
    defaults = {
        "columns": [],
        "rows": [],
        "index": -1,
        "height": 260,
        "filter_text": "",
        "sort_column": -1,
        "descending": False,
        "sortable": True,
        "editable": False,
    }
    events = ("select", "edit")

    def _validate(self, properties):
        super()._validate(properties)
        state = {**self._state, **properties}
        columns, rows = state["columns"], state["rows"]
        if not all(isinstance(name, str) for name in columns):
            raise TypeError("Headers must be strings")
        if not all(isinstance(row, list) and len(row) == len(columns) for row in rows):
            raise ValueError("Each row must have one cell per column")
        for name in ("index", "sort_column"):
            if type(state[name]) is not int:
                raise TypeError(f"{name} must be an integer")
        if state["sort_column"] < -1 or state["sort_column"] >= len(columns):
            raise ValueError("Sort column out of range")
        if state["index"] < -1 or state["index"] >= len(rows):
            raise ValueError("Selected row out of range")

    def set(self, **properties):
        keys = ("rows", "filter_text", "sort_column", "descending")
        before = tuple(self.get(key) for key in keys)
        result = super().set(**properties)
        if before != tuple(self.get(key) for key in keys):
            self.viewChanged.emit()
        return result

    @Property("QVariantList", notify=viewChanged)
    def view(self):
        query = self.get("filter_text").casefold()
        rows = [
            {"source": i, "cells": row}
            for i, row in enumerate(self.get("rows"))
            if query in " ".join(str(cell) for cell in row).casefold()
        ]
        column = self.get("sort_column")
        if column >= 0:

            def key(row):
                value = row["cells"][column]
                return (0, float(value)) if type(value) in (int, float) else (1, str(value).casefold())

            rows.sort(key=key, reverse=self.get("descending"))
        return rows

    def filter(self, text):
        return self.set(filter_text=text)

    def sort(self, column, *, descending=False):
        return self.set(sort_column=column, descending=descending)

    def export_csv(self, path, *, filtered=False):
        """Write headers and rows as UTF-8 CSV; filtered=True exports the current view."""
        import csv

        rows = [row["cells"] for row in self.view] if filtered else self.get("rows")
        with open(path, "w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(self.get("columns"))
            writer.writerows(rows)

    def load_csv(self, path):
        """Load a CSV with a header; cells are strings. Invalid data leaves state intact."""
        import csv

        with open(path, encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.reader(stream))
        if not rows:
            raise ValueError("The CSV file is empty")
        return self.set(columns=rows[0], rows=rows[1:], index=-1, sort_column=-1, filter_text="")

    @Slot(int)
    def sortColumn(self, column):
        if self.get("sortable"):
            self.sort(column, descending=not self.get("descending") if self.get("sort_column") == column else False)

    @Slot(int, int, "QVariant")
    def edit(self, row, column, value):
        if not self.get("editable"):
            raise ValueError("The table is not editable")
        rows = self.get("rows")
        if not 0 <= row < len(rows) or not 0 <= column < len(self.get("columns")):
            raise IndexError("Cell out of range")
        rows[row][column] = value
        self.set(rows=rows)
        self._call_callback("edit", {"row": row, "column": column, "value": value})


class Dialog(Column):
    """Modal content, attached to App. Call open()/close(); callbacks have no args."""

    kind = "dialog"
    defaults = {
        **Column.defaults,
        "title": "",
        "message": "",
        "opened": False,
        "modal": True,
        "width": 460,
        "accept_text": "Confirm",
        "cancel_text": "Cancel",
    }
    events = ("accept", "reject", "close")
    no_arg_events = Component.no_arg_events | {"accept"}

    def open(self):
        return self.set(opened=True)

    def close(self):
        return self.set(opened=False)

    @Slot(str, "QVariant")
    def dispatch(self, event, value):
        if self._removed:
            return
        if event in self.events:
            self.set(opened=False)
        super().dispatch(event, value)


class MenuBar(Component):
    kind = "menubar"


class Menu(Component):
    kind = "menu"
    defaults = {"title": ""}

    def __init__(self, title="", **kwargs):
        super().__init__(title=title, **kwargs)


class Action(Component):
    """Menu action or standalone shortcut; on_trigger receives no arguments."""

    kind = "action"
    defaults = {
        "text": "",
        "shortcut": "",
        "checkable": False,
        "checked": False,
        "description": "",
        "category": "",
        "keywords": [],
    }
    events = ("trigger", "toggle")

    def __init__(self, text="", **kwargs):
        super().__init__(text=text, **kwargs)

    def _validate(self, properties):
        super()._validate(properties)
        for name in ("description", "category"):
            if name in properties and not isinstance(properties[name], str):
                raise TypeError(f"{name} must be a string")
        if "keywords" in properties and (
            not isinstance(properties["keywords"], list)
            or any(not isinstance(word, str) for word in properties["keywords"])
        ):
            raise TypeError("keywords must be a list of strings")

    @property
    def available(self):
        import shiboken6

        if not shiboken6.isValid(self):
            return False
        node = self
        while node is not None:
            if node._removed or not node.get("enabled", True) or not node.get("visible", True):
                return False
            node = node.owner
        return True

    @Slot(result=bool)
    def trigger(self):
        """Execute the same action used by menus and shortcuts, once."""
        if not self.available:
            return False
        if QThread.currentThread() != self.thread():
            raise RuntimeError("Run actions on the main thread; use App.call_soon().")
        if self.native is not None:
            self.native.trigger(None)
        else:
            if self.get("checkable"):
                self.dispatch("toggle", not self.get("checked"))
            self.dispatch("trigger", None)
        return True


class MenuSeparator(Component):
    kind = "menu_separator"


class Badge(Text):
    kind = "badge"
    defaults = {**Text.defaults, "tone": "info", "fill_width": False}


class Alert(Text):
    kind = "alert"
    defaults = {**Text.defaults, "tone": "info"}


class Busy(Component):
    kind = "busy"
    defaults = {"running": True, "width": 32, "height": 32, "fill_width": False}


class RadioGroup(Component):
    kind = "radio_group"
    defaults = {"items": [], "index": 0}
    events = ("select",)


class Form(Column):
    """A Column that reads and validates its named descendant fields."""

    @property
    def fields(self):
        result = {}
        for node in self.walk():
            if node is not self and node.get("name"):
                if node.get("name") in result:
                    raise ValueError(f"Duplicate field name: {node.get('name')}")
                result[node.get("name")] = node
        return result

    @property
    def values(self):
        fields = {
            "input": "text",
            "textarea": "text",
            "checkbox": "checked",
            "switch": "checked",
            "slider": "value",
            "spinbox": "value",
            "select": "index",
            "radio_group": "index",
        }
        return {name: node.get(fields[node.kind]) for name, node in self.fields.items() if node.kind in fields}

    @property
    def errors(self):
        return {name: node.get("error") for name, node in self.fields.items() if node.get("error")}

    def validate(self):
        self.fields  # Reject duplicate names before modifying field state.
        valid = True
        for node in self.walk():
            if isinstance(node, Input):
                valid = node.validate() and valid
        return valid


class FileDialog(Component):
    """File picker. on_accept receives local file paths, not file:// URLs."""

    kind = "file_dialog"
    defaults = {
        "title": "Select file",
        "opened": False,
        "folder": "",
        "mode": "open",
        "filters": ["All files (*)"],
        "selected_files": [],
        "native": False,
    }
    events = ("accept", "reject")

    def _validate(self, properties):
        super()._validate(properties)
        if "color" in properties and not QColor(properties["color"]).isValid():
            raise ValueError("Invalid color")

    @Slot(result=str)
    def folderUrl(self):
        folder = self.get("folder")
        from pathlib import Path

        return (
            folder
            if QUrl(folder).isLocalFile()
            else QUrl.fromLocalFile(str(Path(folder).expanduser().resolve())).toString()
        )

    def open(self):
        return self.set(opened=True)

    def close(self):
        return self.set(opened=False)

    @Slot(str, "QVariant")
    def dispatch(self, event, value):
        if self._removed or event not in self.events:
            return
        if isinstance(value, QJSValue):
            value = value.toVariant()
        if event == "accept":
            if self.kind == "file_dialog":
                value = [QUrl(url).toLocalFile() for url in value]
                self.set(selected_files=value, opened=False)
            elif self.kind == "folder_dialog":
                value = QUrl(value).toLocalFile()
                self.set(folder=value, opened=False)
            else:
                self.set(color=value, opened=False)
        else:
            self.set(opened=False)
        self._call_callback(event, value)


class FolderDialog(FileDialog):
    kind = "folder_dialog"
    defaults = {"title": "Select folder", "opened": False, "folder": "", "native": False}


class ColorDialog(FileDialog):
    kind = "color_dialog"
    defaults = {"title": "Choose color", "opened": False, "color": "#8b7cf8", "native": False}


class Split(Component):
    """Resizable horizontal or vertical panels."""

    kind = "split"
    defaults = {"orientation": "horizontal"}


class ListBox(Component):
    kind = "listbox"
    defaults = {"items": [], "index": -1, "height": 220}
    events = ("select",)


class ToolBar(Row):
    kind = "toolbar"
    defaults = {"padding": 8, "gap": 6}


class Icon(Component):
    kind = "icon"
    defaults = {"icon": "plus", "size": 20, "color": "", "fill_width": False}

    def __init__(self, icon="plus", **kwargs):
        super().__init__(icon=icon, **kwargs)

    def _validate(self, properties):
        from .icons import ICONS

        super()._validate(properties)
        if "icon" in properties and properties["icon"] not in ICONS:
            raise ValueError("Unknown icon")
        if "size" in properties and properties["size"] <= 0:
            raise ValueError("size must be positive")
        if properties.get("color") and not QColor(properties["color"]).isValid():
            raise ValueError("Invalid icon color")


class IconButton(Button):
    defaults = {"variant": "ghost", "padding": 10, "width": 44, "fill_width": False}

    def __init__(self, icon, *, label, **kwargs):
        if not isinstance(label, str) or not label.strip():
            raise ValueError("IconButton requires a description in label")
        kwargs.setdefault("accessible_name", label)
        kwargs.setdefault("tooltip", label)
        super().__init__(icon=icon, **kwargs)


class Collapsible(Column):
    kind = "collapsible"
    defaults = {"title": "Details", "expanded": False, "duration": 180}
    events = ("toggle",)

    def _validate(self, properties):
        super()._validate(properties)
        if "duration" in properties and (
            type(properties["duration"]) is not int or not 0 <= properties["duration"] < 2**31
        ):
            raise ValueError("duration must be a nonnegative integer")

    def expand(self):
        return self.set(expanded=True)

    def collapse(self):
        return self.set(expanded=False)

    @Slot(str, "QVariant")
    def dispatch(self, event, value):
        if not self._removed and event == "toggle":
            self.set(expanded=bool(value))
            self._call_callback(event, bool(value))

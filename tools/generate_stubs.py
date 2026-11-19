# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Generate checked public API stubs; explicit constructor types support completion."""

import inspect
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

TYPES = {
    "text": "str",
    "title": "str",
    "name": "str",
    "key": "str",
    "path": "str | Path",
    "event": "str",
    "source_property": "str",
    "column": "int",
    "row": "int",
    "index": "int",
    "position": "int",
    "count": "int",
    "step": "int",
    "direction": "int",
    "width": "float",
    "height": "float",
    "duration": "int",
    "limit": "int",
    "select": "bool",
    "descending": "bool",
    "filtered": "bool",
    "visible_only": "bool",
    "autosave": "bool",
    "restore": "bool",
    "finish": "bool",
    "callback": "Callable[..., Any]",
    "on_finished": "Callable[[], Any] | None",
    "transform": "Callable[[Any], Any] | None",
    "redo": "Callable[[], Any]",
    "undo": "Callable[[], Any]",
    "parent": "Component | QObject | None",
    "model": "QAbstractItemModel",
    "settings": "Settings | None",
    "data": "Any",
    "value": "Any",
    "values": "Any",
    "properties": "Any",
    "kwargs": "Any",
    "series": "int",
    "area": "str",
    "source": "Component",
    "child": "Component",
    "replacement": "Component",
    "page": "Page",
    "rules": "list[dict[str, Any]]",
    "mode": "str",
    "config": "dict[str, Any]",
    "items": "list[str]",
    "actions": "list[Action | None] | None",
    "loader": "Callable[[PageRequest], PageResult | list[list[Any]]]",
    "app": "App",
    "columns": "list[str]",
    "rows": "TypingSequence[TypingSequence[Any]]",
    "types": "TypingSequence[type | None] | None",
    "validators": "dict[int, Callable[[Any], str | None]] | None",
    "undo_stack": "UndoStack | None",
    "query": "dict[str, Any] | None",
    "total": "int | None",
    "auto_fetch": "bool",
    "page_size": "int",
    "identifier": "str",
    "node_id": "str",
    "parent_id": "str | None",
    "nodes": "list[dict[str, Any]]",
    "shortcut": "str",
    "font_family": "str",
    "accent": "str",
    "theme": "str | None",
    "minimum": "float",
    "maximum": "float",
    "easing": "str",
}
RETURNS = {
    "get": "Any",
    "set": "Self",
    "on": "Self",
    "bind": "Self",
    "unbind": "Self",
    "clear": "Self",
    "add": "Component",
    "replace": "Component",
    "remove": "None",
    "focus": "bool",
    "build": "Any",
    "run": "int",
    "close": "Any",
    "dispose": "None",
    "flush": "None",
    "call_soon": "None",
    "run_task": "Future[Any]",
    "save_state": "dict[str, Any]",
    "restore_state": "bool",
    "use_settings": "Self",
    "configure_theme": "Self",
    "configure_design": "Self",
    "audit_accessibility": "list[dict[str, Any]]",
    "filter": "Self",
    "sort": "Self",
    "set_filters": "Self",
    "clear_filters": "Self",
    "column_width": "float",
    "move_column": "Self",
    "hide_column": "Self",
    "show_column": "Self",
    "resize_column": "None",
    "export_csv": "Any",
    "load_csv": "Any",
    "edit": "bool",
    "validate": "bool",
    "add_page": "Page",
    "move_page": "Page",
    "request_close": "bool",
    "point": "dict[str, Any]",
    "export_png": "Path",
    "describe": "str",
    "movePoint": "bool",
    "undo": "bool",
    "redo": "bool",
    "execute": "Self",
    "create_actions": "tuple[Action, Action]",
    "mark_clean": "None",
    "row": "list[Any]",
    "create": "Self",
    "reload": "Any",
    "save": "Self",
    "update": "Self",
    "open": "Self",
    "save_layout": "dict[str, Any]",
    "restore_layout": "Self",
    "history": "Any",
    "accept": "bool",
    "reject": "bool",
    "cancel_close": "bool",
    "available_icons": "list[str]",
}
PROPERTIES = {
    "application": "App | None",
    "native": "Any",
    "state": "dict[str, Any]",
    "rows": "list[list[Any]]",
    "row": "list[Any]",
    "column_order": "list[int]",
    "visible_columns": "list[int]",
    "can_undo": "bool",
    "can_redo": "bool",
    "is_clean": "bool",
    "undo_text": "str",
    "redo_text": "str",
    "values": "dict[str, Any]",
    "errors": "dict[str, str]",
    "current": "Page | None",
    "pages": "list[dict[str, Any]]",
    "available": "bool",
    "windows": "list[Window]",
    "results": "list[dict[str, Any]]",
    "entries": "list[dict[str, Any]]",
    "context": "MenuContext | None",
}
CONSTRUCTORS = {
    "Button": "text: str = ..., *, on_click: Callable[[], Any] | None = ..., on_toggle: Callable[[bool], Any] | None = ..., parent: Component | None = ..., icon: str = ..., variant: str = ..., **properties: Any",
    "Text": "text: str = ..., *, size: float = ..., weight: str = ..., muted: bool = ..., parent: Component | None = ..., **properties: Any",
    "Input": "*, text: str = ..., placeholder: str = ..., icon: str = ..., clearable: bool = ..., required: bool = ..., validator: Callable[[str], str | None] | None = ..., on_input: Callable[[str], Any] | None = ..., on_submit: Callable[[str], Any] | None = ..., parent: Component | None = ..., **properties: Any",
    "App": "*, title: str = ..., width: float = ..., height: float = ..., theme: str = ..., density: str = ..., text_scale: float = ..., high_contrast: bool = ..., settings: Settings | None = ..., settings_key: str = ..., on_close_request: Callable[[CloseRequest], Any] | None = ..., **properties: Any",
    "DataTable": "*, model: QAbstractItemModel, parent: Component | None = ..., editable: bool = ..., multiple: bool = ..., column_widths: list[float] = ..., column_order: list[int] = ..., hidden_columns: list[int] = ..., column_cells: list[dict[str, Any]] = ..., on_select: Callable[[int], Any] | None = ..., on_edit: Callable[[dict[str, Any]], Any] | None = ..., **properties: Any",
    "Chart": "*, parent: Component | None = ..., title: str = ..., chart_type: str = ..., series: list[dict[str, Any]] = ..., categories: list[str] = ..., on_point: Callable[[dict[str, Any]], Any] | None = ..., on_hover: Callable[[dict[str, Any] | None], Any] | None = ..., **properties: Any",
}


def method(name, func, static=False):
    sig = inspect.signature(func)
    values = []
    has_varargs = False
    for p in sig.parameters.values():
        if p.name in ("self", "cls"):
            values.append(p.name)
            continue
        if p.kind == p.KEYWORD_ONLY and not has_varargs:
            values.append("*")
            has_varargs = True
        prefix = "**" if p.kind == p.VAR_KEYWORD else "*" if p.kind == p.VAR_POSITIONAL else ""
        if p.kind == p.VAR_POSITIONAL:
            has_varargs = True
        annotation = TYPES.get(p.name, "Any")
        text = prefix + p.name + ": " + annotation
        if p.default is not p.empty:
            text += " = ..."
        values.append(text)
    return f"    def {name}({', '.join(values)}) -> {RETURNS.get(name, 'Any')}: ..."


def generate():
    import aurora_ui as ui
    from PySide6.QtCore import QObject, Property, Signal

    lines = [
        "# SPDX-License-Identifier: GPL-3.0-only",
        "# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>",
        '"""Public typing surface for Aurora UI; generated signatures, reviewed constructors."""',
        "from typing import Any, Callable, Sequence as TypingSequence, Self",
        "from pathlib import Path",
        "from concurrent.futures import Future",
        "from PySide6.QtCore import QObject, QAbstractItemModel, QAbstractTableModel, QItemSelectionModel, SignalInstance",
        "from PySide6.QtGui import QColor",
        "from dataclasses import dataclass",
        "",
    ]
    # Self is supported by type checkers on Python 3.10 through typing_extensions.
    lines[1] = "from typing import Any, Callable, Sequence as TypingSequence\nfrom typing_extensions import Self"
    lines.append("__version__: str")
    lines.extend(
        [
            "class _Composition:",
            "    def __init__(self, *steps: Tween | _Composition) -> None: ...",
            "    def play(self, *, on_finished: Callable[[], Any] | None = ...) -> Animation: ...",
            "",
            "class _MenuSource:",
            "    pass",
            "",
        ]
    )
    ordered = []
    remaining = [getattr(ui, name) for name in ui.__all__ if inspect.isclass(getattr(ui, name))]
    while remaining:
        for obj in list(remaining):
            bases = [base for base in obj.__bases__ if base in remaining]
            if not bases:
                ordered.append(obj)
                remaining.remove(obj)
    for obj in ordered:
        name = obj.__name__
        bases = [
            base.__name__
            if base.__module__.startswith("aurora_ui")
            else base.__name__
            if base.__name__ in ("QAbstractTableModel", "QAbstractItemModel")
            else "QObject"
            if issubclass(base, QObject)
            else "ValueError"
            if issubclass(base, ValueError)
            else "object"
            for base in obj.__bases__
        ]
        if name in ("PageRequest", "PageResult", "MenuContext"):
            fields = {
                "PageRequest": {"offset": "int", "limit": "int", "query": "dict[str, Any]"},
                "PageResult": {
                    "rows": "TypingSequence[TypingSequence[Any]]",
                    "total": "int | None",
                    "has_more": "bool | None",
                },
                "MenuContext": {
                    "source": "Component | None",
                    "data": "Any",
                    "x": "float",
                    "y": "float",
                    "keyboard": "bool",
                },
            }[name]
            lines.extend(["@dataclass(frozen=True)", f"class {name}:"])
            for field, typ in fields.items():
                lines.append(f"    {field}: {typ}" + (" = ..." if field in ("total", "has_more") else ""))
            lines.append("")
            continue
        lines.append(f"class {name}({', '.join(bases)}):")
        body = []
        if name == "Component":
            body += [
                "    children: list[Component]",
                "    owner: Component | None",
                "    defaults: dict[str, Any]",
                "    events: tuple[str, ...]",
                "    kind: str",
            ]
        if name == "App":
            body += ["    engine: Any", "    qt_app: Any"]
        constructor = CONSTRUCTORS.get(name)
        if constructor:
            body.append(f"    def __init__(self, {constructor}) -> None: ...")
        elif "__init__" in obj.__dict__ and inspect.isfunction(obj.__dict__["__init__"]):
            value = method("__init__", obj.__dict__["__init__"]).replace(" -> Any:", " -> None:")
            body.append(value)
        for member, value in obj.__dict__.items():
            if member.startswith("_"):
                continue
            if issubclass(obj, (ui.TableModel, ui.TreeModel)) and member in {
                "rowCount",
                "columnCount",
                "roleNames",
                "data",
                "headerData",
                "flags",
                "setData",
                "canFetchMore",
                "fetchMore",
                "index",
                "parent",
            }:
                continue
            if isinstance(value, Signal):
                body.append(f"    {member}: SignalInstance")
            elif isinstance(value, (property, Property)):
                body.extend(["    @property", f"    def {member}(self) -> {PROPERTIES.get(member, 'Any')}: ..."])
            elif isinstance(value, staticmethod):
                body.extend(["    @staticmethod", method(member, value.__func__, True)])
            elif inspect.isfunction(value):
                body.append(method(member, value))
        if name == "Cell":
            body = [line.replace(" -> Any:", " -> dict[str, Any]:") for line in body]
        lines.extend(body or ["    pass"])
        lines.append("")
    for name in ui.__all__:
        obj = getattr(ui, name)
        if inspect.isfunction(obj):
            lines.append(method(name, obj).strip())
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    destination = ROOT / "src/aurora_ui/__init__.pyi"
    destination.write_text(generate())
    (destination.parent / "py.typed").touch()
    print(destination)

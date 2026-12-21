# Models, trees and multiple windows

Examples use `import aurora_ui as ui`.

## Table and DataTable

`Table` retains its simple `columns`/`rows` API for smaller lists. `DataTable` uses Qt Quick `TableView`, a `QSortFilterProxyModel` and a Qt source model. It virtualizes both rows and columns, creating only the visible delegates instead of serializing every cell into component state. `TableModel` still stores its dataset in memory; it is not a database or an automatic server-side pager.

```python
model = ui.TableModel(
    ["Product", "Stock", "Price"],
    [["Keyboard", 12, 35.0], ["Mouse", 28, 18.5]],
    types=[str, int, float],
    validators={1: lambda value: "Negative stock" if value < 0 else None},
    parent=app,
)
table = ui.DataTable(
    parent=layout, model=model, editable=True, multiple=True,
    column_widths=[260, 120, 140], fill_height=True,
    on_edit=lambda cell: print(cell),
)
```

Column names are strings. `types` contains one entry per column: `str`, `int`, `float`, `bool` or `None`. `None` preserves the original scalar type. Integers reject fractions; floats must be finite. Booleans accept booleans, 0/1 and `true`/`false`/`0`/`1` strings. Validators receive converted values and return an error message or `None`.

Construction, `append_rows()` and `set_rows()` validate the entire change before mutation. An invalid edit returns `False`, preserves the prior value and emits `validationFailed(str)`. `DataTable` displays the error below the table; a valid edit clears it.

```python
model.append_rows([["Monitor", 6, 190.0]])
model.remove_rows(0, count=1)
model.set_rows([["New product", 4, 22.0]])
print(model.row(0))  # Copy of one row
print(model.rows)    # Full defensive copy; potentially expensive
```

`TableModel` is a `QAbstractTableModel`. Direct edits use `setData(model.index(row, column), value)`. Do not mutate `columns`, `types`, `validators` or private data directly: public methods emit the required Qt notifications. Use another model/component for a different fixed schema.

## Sorting, filtering and selection

```python
table.sort(1, descending=True)
table.filter("keyboard")
table.select_rows([0, 2])  # Requires multiple=True
table.resize_column(0, 320)
```

Sorting uses model types. Global filtering searches every column, case-insensitively, without regular expressions. Header clicks toggle sorting; dragging header edges resizes columns. `column_widths` supplies initial sizes; `resize_column()` changes them programmatically. Since 0.12, column order and visibility are customizable; see [columns](columns.md). `column_width()` always uses the original model index.

`index`, `selected_rows`, `on_select` and `on_edit.row`/`.column` refer to the **source model**, not visual positions. These are current positional indices; Qt adjusts them after insertion/removal. Keep an ID in your own records if identity must survive complete replacements.

- `on_select`: current source row, or `-1`.
- `on_selection`: selected source-row indices.
- `on_edit`: accepted `row`, `column` and `value`.
- `multiple=True`: Qt Ctrl/Shift selection.

Filtered-out rows leave the visible selection. `select_rows()` ignores rows outside the view. Use it or `.set(index=..., selected_rows=...)`; `selected_rows` takes precedence when both are supplied.

```python
table.edit(0, 1, "15")  # Typed edit; requires editable=True
model.export_csv("data.csv")
model.load_csv("data.csv")  # Requires matching headers; preserves types
table.export_csv("view.csv", filtered=True, visible_only=True)
```

CSV import validates the complete file before replacement. Without `filtered=True`, export uses source-row order. CSV is UTF-8 with headers; file/validation errors propagate.

Other flat `QAbstractItemModel` sources are supported with DisplayRole/EditRole and suitable flags. The model owns conversion, editing and notifications. Expose `validationFailed(str)` to display custom validation messages. A table retains a reference to its model but does not take QObject ownership or delete it when the view is removed. Shared models must outlive their views.

## Trees with stable IDs

```python
tree = ui.Tree(parent=layout, editable=True, nodes=[
    {"id": "projects", "text": "Projects", "children": [
        {"id": "p42", "text": "Project 42", "data": {"project_id": 42}},
        {"id": "p7", "text": "Project 7"},
    ]},
], on_select=lambda node: print(node))

tree.expand("projects")
tree.select("p42")
tree.collapse("projects")
tree.expand_all()
tree.collapse_all()
tree.model.append({"id": "p9", "text": "Project 9"}, parent_id="projects")
tree.model.rename("p42", "Desktop application")
tree.model.remove("p7")
```

Nodes require a unique nonempty string `id` and nonempty `text`, with optional `children` and JSON-compatible `data`. IDs are independent of visual position. Selecting a node expands its ancestors after building. Expansion methods require a built view. Read `selected_id`; change selection through `select()` rather than writing that property alone.

`on_select` receives `id`, `text`, `data`, or `None`. `on_edit` receives the renamed node. Double-click/keyboard editing requires `editable=True`; empty names are rejected.

`TreeModel` is a hierarchical `QAbstractItemModel` with one or more named columns. Pass `columns=["Name", "Status"]` to `Tree` or `TreeModel`; each node can supply `values=["Build", "Ready"]`, with `text` retained as a shorthand for the first column. Nodes without `values` get `None` in additional columns. The first column must be a nonempty string because it carries the hierarchy. Additional columns accept `str`, `int`, `float`, `bool` or `None` values; set `types` to convert and validate them and `validators` to enforce column-specific rules. `node()` and callbacks include a typed `values` list when the model has multiple columns.

```python
model = ui.TreeModel(
    columns=["Name", "Open issues", "Health"],
    types=[str, int, float],
    validators={1: lambda count: "Use a nonnegative count" if count < 0 else None},
    nodes=[{"id": "project", "values": ["Aurora", 3, 0.92]}],
)
```

A tree created with `nodes=...` owns its model; `model=...` leaves ownership with the caller. Configure `columns`, `types` and `validators` on `TreeModel` when sharing it. `set_nodes()` validates before replacement, resets selection and may lose expansion. Incremental `append()`/`remove()` preserve other nodes. Duplicate IDs, invalid cells and malformed values are rejected before mutation. When `editable=True`, editing any cell updates the model; `rename()` continues to update the first column.


For metadata columns, declare their headers on the model and provide a `values` list for each node:

```python
model = ui.TreeModel(
    columns=["Name", "Status", "Owner"],
    nodes=[
        {"id": "team", "text": "Desktop", "children": [
            {"id": "app", "values": ["Aurora UI", "Ready", "Manuel"]},
            {"id": "docs", "values": ["Documentation", "Review", "Manuel"]},
        ]},
    ],
)
tree = ui.Tree(model=model, editable=True, fill_height=True)
```

Only the first column is indented and carries expand/collapse controls. Additional cells display and edit as ordinary tree columns. The header labels come from `TreeModel.columns` and remain shared with the model.

## Secondary windows

```python
with app:
    with ui.Column(fill_width=True, fill_height=True):
        shared = ui.Input(placeholder="Shared note")
        ui.Button("Open inspector", on_click=lambda: inspector.open())
    with ui.Window(title="Inspector", width=740, height=520) as inspector:
        with ui.Column(padding=24, fill_width=True, fill_height=True):
            ui.Text("Second window", size=24, weight="bold")
            ui.Text().bind("text", shared, "text")
            ui.DataTable(model=model, editable=True, fill_height=True)
            ui.Button("Close", on_click=inspector.close)
```

`Window` is a direct `App` child with one main content component, plus optional declared menus/dialogs. It starts closed (`opened=False`). Windows share the Qt engine, application font and theme, but have separate scenes and support dynamic layouts/routes.

- `open()`: build if needed, show and request platform activation.
- `close()`: request closing while preserving controls/state; a guard may defer/reject.
- `remove()`: permanently remove and release content after the callback.
- `on_close`: no-argument callback after closing a visible window.
- `app.windows`: managed secondary windows.

The main window consults guards before closing secondaries; see [closing](closing.md). `dispose()` remains final cleanup. Do not create another `App` or event loop for a secondary window.

```python
with ui.Window(parent=app, title="New window") as extra:
    with ui.Column(padding=24, fill_width=True, fill_height=True):
        ui.Text("Created at runtime")
extra.open()
```

Finish constructing content before `open()`. Each window's main structure becomes fixed after building, while its layouts remain dynamic.

## Communication between windows

Bindings are one-way. For a field editable in both windows, combine a binding with input forwarding:

```python
secondary = ui.Input(parent=secondary_layout,
                     on_input=lambda text: shared.set(text=text))
secondary.bind("text", shared, "text")
```

Pass the same `TableModel` to multiple tables to share cells while retaining independent filtering, sorting and selection. `TreeModel` follows the same principle. Mutate models, views and windows on the main thread; use `run_task(..., on_success=model.set_rows)` or `call_soon()` for background results.

## Examples and limits

```bash
/usr/bin/python3 examples/showcase.py
/usr/bin/python3 examples/data_windows.py
```

Tests cover real keyboard edits, validation, multiple selection, CSV, incremental mutations, tree IDs/expansion, shared data and window removal. A 10,000-row/12-column test verifies delegate virtualization; it is not a performance benchmark or a maximum-capacity promise.

Tree drag-and-drop between parents and multiple tree columns are not implemented. [Settings](settings-toolbars.md) describes geometry/layout persistence. Platform activation and window-manager behavior need graphical-session testing.

For background batches, use [PagedTableModel](paging.md). For specialized cells, compound filters and `UndoStack`, see [professional features](professional.md). `TableModel` retains its local editing API.

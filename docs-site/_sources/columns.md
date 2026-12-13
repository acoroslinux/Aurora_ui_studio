# Customizable columns

Available since experimental version 0.12. Examples use `import aurora_ui as ui`.

## Order and visibility

```python
model = ui.TableModel(
    ["Name", "Stock", "Price"], [["Monitor", 12, 249.90]],
    types=[str, int, float], parent=app,
)
with ui.Column(parent=app, fill_height=True):
    table = ui.DataTable(
        name="products", model=model, editable=True, fill_height=True,
        column_widths=[240, 100, 120],
        column_order=[2, 0, 1], hidden_columns=[1],
    )

table.move_column(0, 0)  # Move Name to the first position
table.show_column(1)
table.hide_column(2)
print(table.column_order)     # [0, 2, 1]
print(table.visible_columns)  # [0, 1]
table.set(column_order=[], hidden_columns=[])  # Original order, all visible
```

Indices always identify **original model columns**. `move_column(column, position)` uses the final position in the full order, including hidden columns. The model, edits, selection, sorting and callback coordinates remain unchanged.

`column_order` accepts a complete permutation without duplicates. `[]` means original order. Python `table.column_order` always returns the complete effective order; `get("column_order")` may return the `[]` marker. `visible_columns` returns visible indices in presentation order. Returned lists are copies.

`hidden_columns` accepts unique indices. Hiding preserves position/width; showing restores them. Hiding every column is allowed and displays **No visible columns**. Provide an external menu/control for recovery. Invalid layouts are rejected before changing state.

## Headers and widths

Headers use Qt 6.8+ `HorizontalHeaderView` reordering. Drag a header body to move it, click to sort, and drag edges to resize. `movable_columns=False` disables gesture reordering while retaining programmatic methods.

```python
table.set(movable_columns=False)
table.resize_column(2, 150)
print(table.column_width(2))
```

Width APIs use logical model indices. `column_width()` also reads user-adjusted native widths. `column_widths` stores configured values and does not update for every pointer movement. Explicitly replacing that list reapplies the configured widths.

The same native table/model are retained. Qt may recycle visual delegates; do not treat delegate references as permanent record identities.

For views with no rows, requested order is retained and applied when results arrive. Header dragging is disabled until rows exist. This avoids a Qt 6.8 `moveColumn()` crash on empty models and supports filtering/paging. Ordinary `TableModel` columns are fixed; if a custom Qt model changes column count, incompatible layout and sorting are reset.

## Movement notifications

```python
def moved(layout):
    print(layout["order"], layout["visible_columns"])

table.on("column_move", moved)
# Or DataTable(..., on_column_move=moved)
```

The event is delivered after Qt finishes the move-notification sequence, with the full new order. Programmatic methods and preference restore do not emit this interaction event. `table.columnLayoutChanged.connect(callback)` also tracks programmatic order, visibility and width changes; it has no arguments. `column_order` participates in normal state/bindings.

## Export the view

```python
table.export_csv("view.csv", filtered=True, visible_only=True)
```

`filtered=True` selects filtered rows in current sort order. `visible_only=True` selects visible columns in presentation order. Options are independent. Without `visible_only`, all columns retain source order. If no columns are visible, visible-only export raises `ValueError` before opening/replacing the file.

Paged sources export loaded records only. CSV is UTF-8 with headers; write errors propagate.

## Persist the layout

```python
settings = ui.Settings("config/preferences.json")
app.use_settings(settings)  # Restore at startup, save on closing
# Or, with a built interface:
app.save_state(settings)
app.restore_state(settings)
```

Named tables persist order, visibility and logical widths. Tables in secondary windows also require a stable window name. Tables sharing a model can have independent layouts.

The snapshot remains version 1. Table entries add `order` and `hidden` alongside `columns` and `widths`. Older entries restore original order/all visible. Different headers skip the saved table layout. Invalid orders/hidden indices reject the entire snapshot before applying changes. Model data, filters, selection and edited cells are not saved.

## Try it

```bash
/usr/bin/python3 examples/columns.py
/usr/bin/python3 examples/showcase.py
```

The standalone example saves/restores `artifacts/columns-settings.json`. Calling `create_app()` without a path performs no preference I/O. In the showcase, open **View → Customize columns…**, find it through `Ctrl+K` or use Resources. The Columns menu controls visibility/reset; a list and arrow buttons provide an alternative to dragging. Search filters records; Export view asks for a CSV destination.

Tests cover native moves, sorting clicks, edits, widths, empty models, paging, CSV and restart restoration. Native header dragging uses an OS drag-and-drop loop that offscreen tests cannot reproduce; verify the physical gesture in a graphical session.

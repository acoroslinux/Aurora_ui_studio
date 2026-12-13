# An editable data table

Typed model columns, search, boolean cells, selection and undo/redo.

## Run this example

```bash
/usr/bin/python3 examples/recipes/data_table.py
/usr/bin/python3 examples/recipes/data_table.py --smoke-test
```

The commands above run from the source checkout. Installed Debian recipes are under `/usr/share/aurora-ui/examples/recipes/`.

[Download this file](../downloads/recipes/data_table.py) · [Download shared runner](../downloads/recipes/_support.py) · [Download all recipes](../downloads/aurora-recipes.zip)

Keep `_support.py` beside the downloaded example. It handles the smoke/screenshot CLI and source-checkout imports. Aurora/PySide6 must be installed separately.

## Complete source

```python
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""A typed, editable table with search, selection and undo/redo."""

from _support import launch
import aurora_ui as ui


def build_app(*, smoke=False):
    """Build an editable product table with session-only data."""
    app = ui.App(title="Editable data", width=1020, height=640)
    history = ui.UndoStack(parent=app)
    model = ui.TableModel(
        ["Product", "Stock", "Active"],
        [["Studio display", 12, True], ["Mechanical keyboard", 28, True], ["USB hub", 0, False]],
        types=[str, int, bool],
        validators={1: lambda value: "Stock cannot be negative." if value < 0 else None},
        undo_stack=history,
        parent=app,
    )
    with app:
        with ui.MenuBar():
            with ui.Menu("Edit") as edit_menu:
                history.create_actions(edit_menu)
        with ui.Column(padding=28, gap=16, fill_width=True, fill_height=True):
            ui.Text("Products", size=28, weight="bold")
            search = ui.Input(placeholder="Search loaded records", accessible_name="Search products")
            table = ui.DataTable(
                name="products",
                model=model,
                editable=True,
                column_cells=[ui.Cell.text(), ui.Cell.text(), ui.Cell.checkbox()],
                fill_width=True,
                fill_height=True,
            )
            search.on("input", table.filter)
            selection = ui.Text("Select a row to inspect its source record.", muted=True)
            table.on("select", lambda row: selection.set(text=f"Source row: {row}"))
            ui.Text("Double-click text cells to edit. Use Edit → Undo or Ctrl+Z.", muted=True)
    return app


if __name__ == "__main__":
    raise SystemExit(launch(build_app))
```

## Adapt it

Replace the example's data and callbacks with your application services. Keep Qt mutations on the main thread and handle expected storage errors. For a normal application without the recipe runner, remove its import and call `build_app().run()` from your entry point. See the [application guide](../application-guide.md).

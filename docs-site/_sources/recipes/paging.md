# A paged source catalog

Batched loading and source-side search before offset/limit slicing.

## Run this example

```bash
/usr/bin/python3 examples/recipes/paging.py
/usr/bin/python3 examples/recipes/paging.py --smoke-test
```

The commands above run from the source checkout. Installed Debian recipes are under `/usr/share/aurora-ui/examples/recipes/`.

[Download this file](../downloads/recipes/paging.py) · [Download shared runner](../downloads/recipes/_support.py) · [Download all recipes](../downloads/aurora-recipes.zip)

Keep `_support.py` beside the downloaded example. It handles the smoke/screenshot CLI and source-checkout imports. Aurora/PySide6 must be installed separately.

## Complete source

```python
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Load a large source in small batches and search before pagination."""

from _support import launch
import aurora_ui as ui


def build_app(*, smoke=False):
    """Build a read-only catalog using a simulated source-side provider."""
    app = ui.App(title="Paged catalog", width=960, height=640)

    def load_page(request):
        # A real provider applies WHERE/ORDER BY before LIMIT/OFFSET.
        search = request.query.get("search", "").casefold()
        matches = [[i, f"Product {i:05d}"] for i in range(10_000) if search in f"Product {i:05d}".casefold()]
        return ui.PageResult(matches[request.offset : request.offset + request.limit], total=len(matches))

    model = ui.PagedTableModel(
        ["ID", "Product"], load_page, app=app, types=[int, str], page_size=100, query={"search": ""}
    )
    with app:
        with ui.Column(padding=28, gap=16, fill_width=True, fill_height=True):
            ui.Text("A catalog that loads as you scroll.", size=28, weight="bold")
            ui.Input(
                placeholder="Search the full source",
                accessible_name="Search catalog",
                on_submit=lambda text: model.reload(query={"search": text}),
            )
            ui.Text("Press Enter to search. Local table filters cover loaded rows only.", muted=True)
            ui.DataTable(model=model, fill_width=True, fill_height=True)
    return app


if __name__ == "__main__":
    raise SystemExit(launch(build_app))
```

## Adapt it

Replace the example's data and callbacks with your application services. Keep Qt mutations on the main thread and handle expected storage errors. For a normal application without the recipe runner, remove its import and call `build_app().run()` from your entry point. See the [application guide](../application-guide.md).

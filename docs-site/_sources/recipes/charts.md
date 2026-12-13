# Interactive charts and export

Line/bar/pie switching, point callbacks and a user-chosen PNG destination.

## Run this example

```bash
/usr/bin/python3 examples/recipes/charts.py
/usr/bin/python3 examples/recipes/charts.py --smoke-test
```

The commands above run from the source checkout. Installed Debian recipes are under `/usr/share/aurora-ui/examples/recipes/`.

[Download this file](../downloads/recipes/charts.py) · [Download shared runner](../downloads/recipes/_support.py) · [Download all recipes](../downloads/aurora-recipes.zip)

Keep `_support.py` beside the downloaded example. It handles the smoke/screenshot CLI and source-checkout imports. Aurora/PySide6 must be installed separately.

## Complete source

```python
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Switch chart types and choose a destination for PNG export."""

from _support import launch
import aurora_ui as ui


def build_app(*, smoke=False):
    """Build an interactive chart with an explicit save dialog."""
    app = ui.App(title="Charts and export", width=980, height=680)
    with app:
        picker = ui.FileDialog(
            title="Export chart", mode="save", filters=["PNG images (*.png)"], on_accept=lambda paths: export(paths)
        )
        with ui.Column(padding=28, gap=16, fill_width=True, fill_height=True):
            ui.Text("Weekly activity", size=28, weight="bold")
            with ui.Row():
                ui.Select(
                    items=["Line", "Bar", "Pie"],
                    accessible_name="Chart type",
                    on_select=lambda index: chart.set(chart_type=["line", "bar", "pie"][index]),
                )
                ui.Button("Export PNG", icon="save", on_click=picker.open)
            chart = ui.Chart(
                title="Completed tasks",
                categories=["Mon", "Tue", "Wed", "Thu", "Fri"],
                series=[{"name": "Tasks", "values": [18, 32, 24, 40, 35]}],
                accessible_name="Completed tasks by weekday",
                fill_width=True,
                fill_height=True,
            )
            detail = ui.Text("Click a point, or focus the chart and use arrow keys and Enter.", muted=True)
            chart.on("point", lambda point: detail.set(text=f"{point['category']}: {point['value']} completed"))

    def export(paths):
        if paths:
            try:
                chart.export_png(paths[0])
                app.notify("Chart exported.", kind="success")
            except (OSError, ValueError) as error:
                app.notify(str(error), kind="error")

    return app


if __name__ == "__main__":
    raise SystemExit(launch(build_app))
```

## Adapt it

Replace the example's data and callbacks with your application services. Keep Qt mutations on the main thread and handle expected storage errors. For a normal application without the recipe runner, remove its import and call `build_app().run()` from your entry point. See the [application guide](../application-guide.md).

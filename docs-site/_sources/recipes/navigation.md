# Reusable views and routes

A custom View, lazy route factories and preserved page state.

## Run this example

```bash
/usr/bin/python3 examples/recipes/navigation.py
/usr/bin/python3 examples/recipes/navigation.py --smoke-test
```

The commands above run from the source checkout. Installed Debian recipes are under `/usr/share/aurora-ui/examples/recipes/`.

[Download this file](../downloads/recipes/navigation.py) · [Download shared runner](../downloads/recipes/_support.py) · [Download all recipes](../downloads/aurora-recipes.zip)

Keep `_support.py` beside the downloaded example. It handles the smoke/screenshot CLI and source-checkout imports. Aurora/PySide6 must be installed separately.

## Complete source

```python
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Compose a reusable view and navigate between cached routes."""

from _support import launch
import aurora_ui as ui


class MetricCard(ui.View):
    defaults = {"title": "Metric", "metric": "0"}

    def compose(self):
        with ui.Card():
            ui.Text(muted=True).bind("text", self, "title")
            ui.Text(size=32, weight="bold").bind("text", self, "metric")


def build_app(*, smoke=False):
    """Build a routed workspace with a reusable metric component."""
    app = ui.App(title="Reusable views", width=900, height=640)
    with app:
        with ui.Column(padding=28, fill_width=True, fill_height=True):
            with ui.Row():
                ui.Button("Overview", variant="secondary", on_click=lambda: router.go("/"))
                ui.Button("Project 42", variant="secondary", on_click=lambda: router.go("/projects/42"))
            router = ui.Router(initial="/", fill_height=True)

    @router.route("/")
    def overview(params):
        ui.Text("Workspace overview", size=28, weight="bold")
        MetricCard(title="Active projects", metric="12")
        ui.Input(placeholder="Notes stay here when you return", accessible_name="Overview notes")

    @router.route("/projects/:id")
    def project(params):
        ui.Text(f"Project {params['id']}", size=28, weight="bold")
        ui.TextArea(placeholder="Project notes", accessible_name="Project notes", fill_height=True)
        ui.Button("Back", on_click=router.back)

    return app


if __name__ == "__main__":
    raise SystemExit(launch(build_app))
```

## Adapt it

Replace the example's data and callbacks with your application services. Keep Qt mutations on the main thread and handle expected storage errors. For a normal application without the recipe runner, remove its import and call `build_app().run()` from your entry point. See the [application guide](../application-guide.md).

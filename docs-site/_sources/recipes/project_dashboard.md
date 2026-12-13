# A modern project dashboard

Responsive cards, input icons/clearing, themed selection popups and local filters.

## Run this example

```bash
/usr/bin/python3 examples/recipes/project_dashboard.py
/usr/bin/python3 examples/recipes/project_dashboard.py --smoke-test
```

The commands above run from the source checkout. Installed Debian recipes are under `/usr/share/aurora-ui/examples/recipes/`.

[Download this file](../downloads/recipes/project_dashboard.py) · [Download shared runner](../downloads/recipes/_support.py) · [Download all recipes](../downloads/aurora-recipes.zip)

Keep `_support.py` beside the downloaded example. It handles the smoke/screenshot CLI and source-checkout imports. Aurora/PySide6 must be installed separately.

## Complete source

```python
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""A responsive project dashboard with searchable data and themed controls."""

from _support import launch
import aurora_ui as ui


def build_app(*, smoke=False):
    """Build a dashboard with optional input adornments and local filters."""
    app = ui.App(title="Project workspace", width=1120, height=800)
    rows = [
        ["Desktop experience", "Design", "Active", 75],
        ["Component library", "Platform", "Active", 88],
        ["Release checklist", "Quality", "Review", 60],
        ["Documentation portal", "Documentation", "Active", 95],
        ["Accessibility review", "Quality", "Review", 45],
        ["Mobile exploration", "Research", "Paused", 25],
        ["Theme collection", "Design", "Active", 70],
        ["User feedback", "Research", "Active", 50],
    ]
    model = ui.TableModel(["Project", "Team", "Status", "Progress"], rows, types=[str, str, str, int], parent=app)
    statuses = ["All statuses", "Active", "Review", "Paused"]

    def apply_filters():
        table.set(
            column_filters=[]
            if status.get("index") == 0
            else [{"column": 2, "operator": "equals", "value": statuses[status.get("index")]}],
            filter_text=search.get("text"),
        )

    def reset():
        search.set(text="")
        status.set(index=0)
        apply_filters()

    with app:
        with ui.Scroll(fill_width=True, fill_height=True):
            with ui.Column(padding=28, gap=20, fill_width=True):
                with ui.Row(fill_width=True):
                    ui.Text("Your project workspace", size=28, weight="bold")
                    ui.Spacer(fill_height=False)
                    theme_switch = ui.Switch(
                        text="Light theme", on_toggle=lambda enabled: app.set(theme="light" if enabled else "dark")
                    )
                    theme_switch.bind("checked", app, "theme", transform=lambda theme: theme == "light")
                ui.Text("A focused overview of your teams and ongoing work.", muted=True)
                with ui.Grid(columns=3, min_cell_width=220, gap=14):
                    for label, value, tone in [
                        ("Projects", "08", "info"),
                        ("Active", "05", "success"),
                        ("In review", "02", "warning"),
                    ]:
                        with ui.Card(gap=8):
                            ui.Badge(label, tone=tone)
                            ui.Text(value, size=32, weight="bold")
                with ui.Card(gap=16):
                    with ui.Row(fill_width=True):
                        ui.Text("Project overview", size=22, weight="bold")
                        ui.Spacer(fill_height=False)
                        ui.IconButton("refresh", label="Reset filters", on_click=reset)
                    with ui.Grid(columns=2, min_cell_width=260, gap=12):
                        search = ui.Input(
                            icon="search",
                            clearable=True,
                            placeholder="Search projects or teams",
                            accessible_name="Search projects",
                            on_input=lambda text: apply_filters(),
                        )
                        status = ui.Select(
                            items=statuses, accessible_name="Project status", on_select=lambda index: apply_filters()
                        )
                    table = ui.DataTable(
                        model=model,
                        height=310,
                        fill_width=True,
                        column_widths=[350, 180, 160, 160],
                        column_cells=[ui.Cell.text(), ui.Cell.text(), ui.Cell.text(), ui.Cell.progress()],
                    )
                    detail = ui.Text("Select a project to see its name here.", muted=True)
                    table.on(
                        "select",
                        lambda row: detail.set(
                            text=f"Selected: {model.row(row)[0]}" if row >= 0 else "Select a project."
                        ),
                    )
                ui.Text(
                    "Local sample data · clear the search or reset the filters to explore again.", muted=True, size=12
                )
    return app


if __name__ == "__main__":
    raise SystemExit(launch(build_app))
```

## Adapt it

Replace the example's data and callbacks with your application services. Keep Qt mutations on the main thread and handle expected storage errors. For a normal application without the recipe runner, remove its import and call `build_app().run()` from your entry point. See the [application guide](../application-guide.md).

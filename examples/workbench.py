# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Integrated table cells, filters, charts, docks and undo/redo demonstration."""

from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
sys.path.insert(0, str(root / "src"))
import aurora_ui as ui


class WorkbenchDemo(ui.View):
    def compose(self):
        host = self.owner
        while host.kind not in {"app", "window"}:
            host = host.owner
        self.history = ui.UndoStack(parent=self.application)
        icon = str(Path(__file__).resolve().parent / "assets/product.svg")
        self.model = ui.TableModel(
            ["ID", "Product", "Active", "Status", "Stock", "Progress", "Image", "Action", "Date"],
            [
                [
                    i,
                    f"Product {i:02}",
                    i % 3 != 0,
                    ("Ready", "In progress", "Paused")[i % 3],
                    i * 3 % 80,
                    15 + i * 7 % 85,
                    icon,
                    str(i),
                    f"2026-11-{i % 28 + 1:02}",
                ]
                for i in range(1, 25)
            ],
            types=[int, str, bool, str, int, int, str, str, str],
            undo_stack=self.history,
            validators={
                4: lambda v: "Stock cannot be negative" if v < 0 else None,
                5: lambda v: "Use a progress value between 0 and 100" if not 0 <= v <= 100 else None,
            },
            parent=self.application,
        )
        with ui.MenuBar(parent=host):
            with ui.Menu("Edit") as edit_menu:
                self.undo_action, self.redo_action = self.history.create_actions(edit_menu)
        self.details = ui.Dialog(parent=host, title="Product details", accept_text="Close", cancel_text="")
        self.csv_dialog = ui.FileDialog(
            parent=host, title="Export view", mode="save", filters=["CSV (*.csv)"], on_accept=self.export_csv
        )
        self.png_dialog = ui.FileDialog(
            parent=host, title="Export chart", mode="save", filters=["PNG (*.png)"], on_accept=self.export_chart
        )
        column_actions = [
            ui.Action(
                label,
                parent=host,
                checkable=True,
                checked=True,
                on_toggle=lambda checked, c=c: self.toggle_column(c, checked),
            )
            for c, label in enumerate(self.model.columns)
        ]
        self.column_actions = column_actions
        column_menu = ui.ContextMenu(parent=host, actions=column_actions)
        self.panels_menu = ui.ContextMenu(parent=host)
        ui.Text("Professional workbench", size=25, weight="bold")
        ui.Text(
            "Edit data, combine filters and organize panels. Charts follow the current view; Ctrl+Z undoes edits.",
            muted=True,
        )
        with ui.ToolBar():
            self.undo_button = ui.Button("Undo", icon="back", variant="secondary", on_click=self.history.undo)
            self.redo_button = ui.Button("Redo", icon="forward", variant="secondary", on_click=self.history.redo)
            ui.MenuButton("Columns ▾", menu=column_menu)
            ui.MenuButton("Panels ▾", menu=self.panels_menu)
            ui.Button("Export CSV…", icon="save", variant="secondary", on_click=self.csv_dialog.open)
        with ui.DockArea(name="professional_workspace", fill_height=True) as self.workspace:
            with ui.DockPanel(name="filters", title="Filters", area="left", dock_width=250) as self.filters_panel:
                with ui.Scroll(fill_height=True):
                    ui.Text("Search and conditions", weight="bold")
                    self.search = ui.Input(placeholder="Search…", on_input=lambda text: self.apply_filters())
                    self.state_picker = ui.Select(
                        items=["All statuses", "Ready", "In progress", "Paused"],
                        on_select=lambda index: self.apply_filters(),
                    )
                    ui.Text("Stock range", muted=True, size=12)
                    ui.Text("Minimum", muted=True, size=12)
                    self.minimum = ui.SpinBox(
                        value=0, minimum=0, maximum=10000, on_change=lambda value: self.apply_filters()
                    )
                    ui.Text("Maximum", muted=True, size=12)
                    self.maximum = ui.SpinBox(
                        value=100, minimum=0, maximum=10000, on_change=lambda value: self.apply_filters()
                    )
                    self.active_only = ui.CheckBox(text="Active only", on_toggle=lambda checked: self.apply_filters())
                    ui.Text("Dates (YYYY-MM-DD)", muted=True, size=12)
                    self.date_from = ui.Input(placeholder="Start date")
                    self.date_to = ui.Input(placeholder="End date")
                    self.mode = ui.Select(items=["All conditions", "Any condition"])
                    ui.Button("Apply filters", icon="search", on_click=self.apply_filters)
                    ui.Button("Clear filters", variant="secondary", on_click=self.clear_filters)
                    ui.Text(
                        "Drag a panel title to an edge or outside the workspace. You can also use its title-bar list.",
                        muted=True,
                        size=12,
                    )
            with ui.DockPanel(
                name="inventory", title="Editable inventory", area="center", floating_width=1100, floating_height=640
            ) as self.table_panel:
                self.table = ui.DataTable(
                    name="professional_records",
                    model=self.model,
                    editable=True,
                    multiple=True,
                    fill_height=True,
                    column_widths=[90, 170, 75, 140, 85, 140, 80, 100, 140],
                    column_order=[1, 2, 3, 4, 5, 0, 6, 7, 8],
                    column_cells=[
                        ui.Cell.text(),
                        ui.Cell.text(),
                        ui.Cell.checkbox(),
                        ui.Cell.select(["Ready", "In progress", "Paused"]),
                        ui.Cell.text(),
                        ui.Cell.progress(),
                        ui.Cell.image(),
                        ui.Cell.button("Details"),
                        ui.Cell.text(),
                    ],
                    on_cell_action=self.show_details,
                )
                self.table_status = ui.Text(muted=True, size=12)
            with ui.DockPanel(name="dashboard", title="Dashboard", area="right", dock_width=320) as self.chart_panel:
                with ui.Scroll(fill_height=True):
                    self.chart_picker = ui.Select(
                        items=["Bars · Stock", "Lines · Progress", "Pie · Status"],
                        on_select=lambda index: self.refresh_charts(),
                    )
                    self.summary = ui.Text(size=16, weight="bold")
                    self.chart = ui.Chart(
                        height=300, min_height=230, on_point=self.chart_point, on_hover=self.chart_hover
                    )
                    self.chart_status = ui.Text("Hover over the data or click a point.", muted=True, size=12)
                    ui.Button("Export PNG…", icon="save", variant="secondary", on_click=self.png_dialog.open)
            with ui.DockPanel(
                name="activity", title="Activity", area="bottom", dock_height=180, opened=False
            ) as self.activity_panel:
                self.activity = ui.TextArea(
                    text="Demo data stays in memory. The layout can be saved in preferences.",
                    read_only=True,
                    fill_height=True,
                )
        self.initial_layout = self.workspace.save_layout()
        panel_actions = []
        for panel in self.workspace.children:
            action = ui.Action(
                panel.get("title"),
                parent=host,
                checkable=True,
                checked=panel.get("opened"),
                on_toggle=lambda checked, p=panel: p.open() if checked else p.close(),
            )

            def sync_panel(p=panel, a=action):
                if not a._removed:
                    a.set(checked=p.get("opened"))

            panel.stateChanged.connect(sync_panel)
            panel_actions.append(action)
        reset_action = ui.Action(
            "Reset panels", parent=host, on_trigger=lambda: self.workspace.restore_layout(self.initial_layout)
        )
        self.panels_menu.set_actions([*panel_actions, None, reset_action])
        self.model.dataChanged.connect(self.data_changed)
        self.history.stateChanged.connect(self.update_history)
        self.table.columnLayoutChanged.connect(self.update_columns)
        self.update_columns()
        self.update_history()
        self.refresh_charts()

    def toggle_column(self, column, visible):
        self.table.show_column(column) if visible else self.table.hide_column(column)

    def update_columns(self):
        if not self._removed:
            hidden = set(self.table.get("hidden_columns"))
            for column, action in enumerate(self.column_actions):
                action.set(checked=column not in hidden)

    def update_history(self):
        if not self._removed:
            self.undo_button.set(enabled=self.history.can_undo, tooltip=self.history.undo_text)
            self.redo_button.set(enabled=self.history.can_redo, tooltip=self.history.redo_text)

    def apply_filters(self):
        if not hasattr(self, "table"):
            return
        rules = []
        if self.state_picker.get("index"):
            rules.append(
                {
                    "column": 3,
                    "operator": "equals",
                    "value": self.state_picker.get("items")[self.state_picker.get("index")],
                }
            )
        if self.minimum.get("value") != 0 or self.maximum.get("value") != 100:
            rules.append(
                {"column": 4, "operator": "between", "value": [self.minimum.get("value"), self.maximum.get("value")]}
            )
        if self.active_only.get("checked"):
            rules.append({"column": 2, "operator": "equals", "value": True})
        start, end = self.date_from.get("text").strip(), self.date_to.get("text").strip()
        if start or end:
            rules.append({"column": 8, "operator": "date_between", "value": [start, end]})
        try:
            self.table.set(
                column_filters=rules,
                filter_text=self.search.get("text"),
                filter_mode="any" if self.mode.get("index") else "all",
            )
            self.refresh_charts()
        except (ValueError, TypeError) as error:
            self.application.notify(str(error), kind="error")

    def clear_filters(self):
        self.search.set(text="")
        self.state_picker.set(index=0)
        self.minimum.set(value=0)
        self.maximum.set(value=100)
        self.active_only.set(checked=False)
        self.date_from.set(text="")
        self.date_to.set(text="")
        self.mode.set(index=0)
        self.table.clear_filters()
        self.refresh_charts()

    def data_changed(self, *args):
        if not self._removed:
            self.refresh_charts()
            lines = self.activity.get("text").splitlines()[-39:]
            lines.append("Data updated. Use Undo/Redo to step through edits.")
            self.activity.set(text="\n".join(lines))

    def refresh_charts(self):
        if self._removed or not hasattr(self, "chart"):
            return
        proxy = self.table.qt_model
        rows = [
            [proxy.index(row, c).data() for c in range(self.model.columnCount())] for row in range(proxy.rowCount())
        ]
        self.summary.set(text=f"{len(rows)} products · {sum(row[4] for row in rows)} in stock")
        self.table_status.set(
            text=f"{len(rows)} of {self.model.rowCount()} products · Edits use the model types and validators."
        )
        kind = self.chart_picker.get("index")
        if kind == 2:
            categories = ["Ready", "In progress", "Paused"]
            series = [{"name": "Products", "values": [sum(row[3] == state for row in rows) for state in categories]}]
            chart_type, title = "pie", "Status distribution"
        else:
            sample = rows[:8]
            categories = [row[1].replace("Product ", "P") for row in sample]
            series = [
                {"name": "Stock" if kind == 0 else "Progress", "values": [row[4 if kind == 0 else 5] for row in sample]}
            ]
            chart_type, title = ("bar", "Stock · first 8") if kind == 0 else ("line", "Progress · first 8")
        self.chart.set(chart_type=chart_type, title=title, categories=categories, series=series)

    def chart_point(self, point):
        self.chart_status.set(text=f"{point['category']}: {point['value']}")

    def chart_hover(self, point):
        if point:
            self.chart_point(point)

    def show_details(self, context):
        row = context["row_data"]
        self.details.set(
            message=f"{row[1]} · ID {row[0]}\nStatus: {row[3]}\nStock: {row[4]}\nProgress: {row[5]}%\nDate: {row[8]}"
        )
        self.details.open()

    def export_csv(self, paths):
        if paths:
            try:
                self.table.export_csv(paths[0], filtered=True, visible_only=True)
                self.application.notify("View exported.", kind="success")
            except (OSError, ValueError) as error:
                self.application.notify(str(error), kind="error")

    def export_chart(self, paths):
        if paths:
            try:
                self.chart.export_png(paths[0])
                self.application.notify("Chart exported.", kind="success")
            except (OSError, ValueError) as error:
                self.application.notify(str(error), kind="error")


def create_app(settings_path=None):
    app = ui.App(title="Aurora • Professional workbench", width=1280, height=860, min_width=760, min_height=600)
    with app:
        with ui.Column(padding=24, fill_height=True):
            WorkbenchDemo(name="workbench_demo", fill_height=True)
    if settings_path is not None:
        app.use_settings(ui.Settings(settings_path))
    return app


if __name__ == "__main__":
    raise SystemExit(create_app(root / "artifacts/workbench-settings.json").run())

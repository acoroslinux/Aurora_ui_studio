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

# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Small app reusing CounterCard from another module, with lazy routes."""

from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
sys.path.insert(0, str(root / "src"))
import aurora_ui as ui
from examples.showcase import CounterCard


def create_app():
    app = ui.App(title="Aurora • Composition and routes", width=1000, height=740)
    with app:
        with ui.Column(padding=28, fill_width=True, fill_height=True):
            ui.Text("An application composed in Python", size=26, weight="bold")
            with ui.Row(fill_width=True):
                back = ui.Button("← Back", variant="secondary", on_click=lambda: router.back())
                forward = ui.Button("Forward →", variant="secondary", on_click=lambda: router.forward())
                path = ui.Text(muted=True)
            router = ui.Router(fill_height=True)
            back.bind("enabled", router, "can_back")
            forward.bind("enabled", router, "can_forward")
            path.bind("text", router, "path")

    @router.route("/")
    def home(params):
        ui.Text("Your counters", size=22, weight="bold")
        ui.Input(placeholder="This text stays when you return to the page.")
        ui.Button("Add counter", on_click=lambda: CounterCard(parent=cards, title="New counter"))
        with ui.Scroll(fill_height=True):
            cards = ui.Grid(columns=2, min_cell_width=280)
            CounterCard(parent=cards, title="Initial counter", value=3)
        ui.Button("Open detail 42", variant="secondary", on_click=lambda: router.go("/detail/42"))

    @router.route("/detail/:id")
    def detail(params):
        ui.Text(f"Detail {params['id']}", size=28, weight="bold")
        ui.Input(placeholder="Notes for this detail")
        ui.Text("This page was created only when you opened it.", muted=True)
        ui.Button("Back", on_click=router.back)
        ui.Spacer()

    return app


if __name__ == "__main__":
    raise SystemExit(create_app().run())

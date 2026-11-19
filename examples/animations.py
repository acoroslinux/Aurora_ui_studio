# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Small app using the reusable animation demo and lazy page transitions."""

from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
sys.path.insert(0, str(root / "src"))
import aurora_ui as ui
from examples.showcase import MotionDemo


def create_app():
    app = ui.App(title="Aurora • Motion", width=1000, height=800)
    with app:
        with ui.Column(padding=24, fill_width=True, fill_height=True):
            toggle = ui.Switch(text="Reduce motion", on_toggle=lambda value: app.set(reduced_motion=value))
            toggle.bind("checked", app, "reduced_motion")
            with ui.Scroll(fill_height=True):
                MotionDemo()
                with ui.Card():
                    ui.Text("Page transitions", size=21, weight="bold")
                    router = ui.Router(transition="slide", min_height=160)

    @router.route("/")
    def home(params):
        ui.Input(placeholder="Text is preserved when you return")
        ui.Button("Open second page", on_click=lambda: router.go("/next"))

    @router.route("/next")
    def next_page(params):
        ui.Text("The page entered with a transition.", size=18)
        ui.Button("Back", variant="secondary", on_click=router.back)

    return app


if __name__ == "__main__":
    raise SystemExit(create_app().run())

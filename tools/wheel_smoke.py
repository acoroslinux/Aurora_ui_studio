# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Build and close a small interface using an installed Aurora wheel."""

from importlib.metadata import version

import aurora_ui as ui


def main():
    installed = version("aurora-ui-studio")
    if installed != ui.__version__:
        raise RuntimeError(f"Distribution version {installed} does not match import version {ui.__version__}")
    app = ui.App(title="Aurora wheel smoke test", width=640, height=420)
    with app:
        with ui.Column(padding=24, gap=12):
            ui.Text("Installed wheel", size=24, weight="bold")
            ui.Input(name="smoke_input", placeholder="Qt Quick runtime")
            ui.Button("Ready")
    try:
        app.build()
        if app.native is None:
            raise RuntimeError("The Qt Quick window was not created")
    finally:
        app.dispose()
    print(f"Installed wheel {installed} built and closed a Qt Quick window")


if __name__ == "__main__":
    main()

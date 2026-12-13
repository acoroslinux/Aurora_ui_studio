# Your first application

State, click events, a live binding and light/dark appearance.

## Run this example

```bash
/usr/bin/python3 examples/recipes/hello.py
/usr/bin/python3 examples/recipes/hello.py --smoke-test
```

The commands above run from the source checkout. Installed Debian recipes are under `/usr/share/aurora-ui/examples/recipes/`.

[Download this file](../downloads/recipes/hello.py) · [Download shared runner](../downloads/recipes/_support.py) · [Download all recipes](../downloads/aurora-recipes.zip)

Keep `_support.py` beside the downloaded example. It handles the smoke/screenshot CLI and source-checkout imports. Aurora/PySide6 must be installed separately.

## Complete source

```python
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""A first application with live state, events and a theme switch."""

from _support import launch
import aurora_ui as ui


def build_app(*, smoke=False):
    """Build a greeting application."""
    app = ui.App(title="Hello, Aurora", width=820, height=540)
    with app:
        with ui.Column(padding=40, gap=20, fill_width=True, fill_height=True):
            ui.Badge("YOUR FIRST APPLICATION", tone="success")
            ui.Text("Make something beautiful.", size=30, weight="bold")
            ui.Text("Python controls the interface. Qt Quick draws it.", muted=True)
            name = ui.Input(placeholder="Your name", accessible_name="Your name")
            ui.Text().bind("text", name, "text", transform=lambda value: f"Hello, {value or 'visitor'}!")
            ui.Button("Continue", on_click=lambda: app.notify("You are ready to build.", kind="success"))
            ui.Switch(text="Light appearance", on_toggle=lambda checked: app.set(theme="light" if checked else "dark"))
            ui.Spacer()
    return app


if __name__ == "__main__":
    raise SystemExit(launch(build_app))
```

## Adapt it

Replace the example's data and callbacks with your application services. Keep Qt mutations on the main thread and handle expected storage errors. For a normal application without the recipe runner, remove its import and call `build_app().run()` from your entry point. See the [application guide](../application-guide.md).

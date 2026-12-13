# A validated contact form

Named values, required fields, a custom validator and error feedback.

## Run this example

```bash
/usr/bin/python3 examples/recipes/forms.py
/usr/bin/python3 examples/recipes/forms.py --smoke-test
```

The commands above run from the source checkout. Installed Debian recipes are under `/usr/share/aurora-ui/examples/recipes/`.

[Download this file](../downloads/recipes/forms.py) · [Download shared runner](../downloads/recipes/_support.py) · [Download all recipes](../downloads/aurora-recipes.zip)

Keep `_support.py` beside the downloaded example. It handles the smoke/screenshot CLI and source-checkout imports. Aurora/PySide6 must be installed separately.

## Complete source

```python
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Validate named fields and display a clear success or error message."""

from _support import launch
import aurora_ui as ui


def build_app(*, smoke=False):
    """Build a validated contact form; no information is written to disk."""
    app = ui.App(title="Contact form", width=760, height=620)
    with app:
        with ui.Column(padding=32, gap=18, fill_width=True, fill_height=True):
            ui.Text("Create a contact", size=28, weight="bold")
            with ui.Form(gap=12) as form:
                ui.Text("Full name")
                ui.Input(
                    name="full_name",
                    accessible_name="Full name",
                    required=True,
                    validator=lambda text: None if len(text.strip()) >= 3 else "Use at least three characters.",
                )
                ui.Text("Email address")
                ui.Input(
                    name="email", accessible_name="Email address", required=True, pattern=r"[^@\s]+@[^@\s]+\.[^@\s]+"
                )
                ui.CheckBox(name="updates", text="Receive product updates")
            summary = ui.Alert("Your information stays in this session.")

            def save():
                if form.validate():
                    summary.set(text=f"Contact ready: {form.values['full_name']}", tone="success")
                else:
                    summary.set(text="Please correct the highlighted fields.", tone="error")

            ui.Button("Validate contact", icon="check", on_click=save)
            ui.Spacer()
    return app


if __name__ == "__main__":
    raise SystemExit(launch(build_app))
```

## Adapt it

Replace the example's data and callbacks with your application services. Keep Qt mutations on the main thread and handle expected storage errors. For a normal application without the recipe runner, remove its import and call `build_app().run()` from your entry point. See the [application guide](../application-guide.md).

# Live appearance settings

Theme, density, text scaling, contrast and optional persisted layout.

## Run this example

```bash
/usr/bin/python3 examples/recipes/appearance.py
/usr/bin/python3 examples/recipes/appearance.py --smoke-test
```

The commands above run from the source checkout. Installed Debian recipes are under `/usr/share/aurora-ui/examples/recipes/`.

[Download this file](../downloads/recipes/appearance.py) · [Download shared runner](../downloads/recipes/_support.py) · [Download all recipes](../downloads/aurora-recipes.zip)

Keep `_support.py` beside the downloaded example. It handles the smoke/screenshot CLI and source-checkout imports. Aurora/PySide6 must be installed separately.

Ordinary use saves appearance/layout under the XDG configuration directory. Smoke and screenshot mode do not read/write preferences.

## Complete source

```python
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Change shared design settings and optionally persist appearance."""

from pathlib import Path
import os
from _support import launch
import aurora_ui as ui


def build_app(*, smoke=False):
    """Build live appearance controls; smoke mode never writes preferences."""
    app = ui.App(title="Appearance settings", width=840, height=620)
    with app:
        with ui.Column(padding=32, gap=18, fill_width=True, fill_height=True):
            ui.Text("A design system, in Python.", size=28, weight="bold")
            ui.Switch(
                text="Light theme",
                checked=app.get("theme") == "light",
                on_toggle=lambda enabled: app.set(theme="light" if enabled else "dark"),
            )
            ui.Switch(
                text="Compact controls",
                on_toggle=lambda enabled: app.set(density="compact" if enabled else "comfortable"),
            )
            ui.Switch(text="Higher contrast", on_toggle=lambda enabled: app.set(high_contrast=enabled))
            ui.Switch(text="Reduce motion", on_toggle=lambda enabled: app.set(reduced_motion=enabled))
            ui.Text("Text scale")
            ui.Slider(
                value=1,
                minimum=0.75,
                maximum=2,
                step=0.25,
                accessible_name="Text scale",
                on_change=lambda value: app.set(text_scale=value),
            )
            ui.Input(placeholder="A preview input", accessible_name="Preview input")
            ui.Button("Preview notification", on_click=lambda: app.notify("Appearance updated.", kind="success"))
            ui.Spacer()
    if not smoke:
        config = Path(os.environ.get("XDG_CONFIG_HOME", str(Path.home() / ".config")))
        app.use_settings(ui.Settings(config / "aurora-recipes" / "appearance.json"))
    return app


if __name__ == "__main__":
    raise SystemExit(launch(build_app))
```

## Adapt it

Replace the example's data and callbacks with your application services. Keep Qt mutations on the main thread and handle expected storage errors. For a normal application without the recipe runner, remove its import and call `build_app().run()` from your entry point. See the [application guide](../application-guide.md).

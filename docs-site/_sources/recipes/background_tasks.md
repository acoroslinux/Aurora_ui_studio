# Responsive background work

Worker execution with busy state and success/error delivery.

## Run this example

```bash
/usr/bin/python3 examples/recipes/background_tasks.py
/usr/bin/python3 examples/recipes/background_tasks.py --smoke-test
```

The commands above run from the source checkout. Installed Debian recipes are under `/usr/share/aurora-ui/examples/recipes/`.

[Download this file](../downloads/recipes/background_tasks.py) · [Download shared runner](../downloads/recipes/_support.py) · [Download all recipes](../downloads/aurora-recipes.zip)

Keep `_support.py` beside the downloaded example. It handles the smoke/screenshot CLI and source-checkout imports. Aurora/PySide6 must be installed separately.

## Complete source

```python
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Keep an interface responsive while a background task processes data."""

from _support import launch
import aurora_ui as ui


def build_app(*, smoke=False):
    """Build a worker-task example with success and failure delivery."""
    app = ui.App(title="Background tasks", width=800, height=540)
    with app:
        with ui.Column(padding=36, gap=20, fill_width=True, fill_height=True):
            ui.Text("Work without freezing.", size=28, weight="bold")
            status = ui.Text("Ready to calculate a report.", muted=True)
            busy = ui.Busy(running=False)
            button = ui.Button("Calculate report")
            ui.Spacer()

    def finish(message):
        busy.set(running=False)
        button.set(enabled=True)
        status.set(text=message)

    def calculate():
        # Materialized Python data only: no access to controls from this worker.
        return sum(number * number for number in range(200_000))

    def start():
        busy.set(running=True)
        button.set(enabled=False)
        status.set(text="Calculating…")
        app.run_task(
            calculate,
            on_success=lambda total: finish(f"Report total: {total:,}"),
            on_error=lambda error: finish(f"Report failed: {error}"),
        )

    button.on("click", start)
    return app


if __name__ == "__main__":
    raise SystemExit(launch(build_app))
```

## Adapt it

Replace the example's data and callbacks with your application services. Keep Qt mutations on the main thread and handle expected storage errors. For a normal application without the recipe runner, remove its import and call `build_app().run()` from your entry point. See the [application guide](../application-guide.md).

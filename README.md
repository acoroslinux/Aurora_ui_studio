# Aurora UI Studio for Qt Quick · 1.1.0

Aurora UI Studio for Qt Quick is a Python toolkit for modern desktop interfaces. Build with Python components and callbacks, or register trusted QML components for specialized visuals. It is independent of Tkinter, and its built-in interface, examples and documentation are in English. Version 1.1.0 adds registered custom QML components, cursor-based paging and richer tree columns, alongside accessibility improvements.

## Run on Debian

With the PySide6 modules installed through Synaptic/apt:

```bash
/usr/bin/python3 examples/showcase.py
```

The showcase has six pages: overview, components, settings, resources, composition, and data. Try the menus, `Ctrl+N`, editable/sortable tables, form validation and dialogs. **Composition** demonstrates reusable cards and routes with preserved state. **Open document workspace** demonstrates dynamic tabs, renaming, reordering and confirmation before discarding changes when closing a tab, window or the application, including hidden windows.

**Data** shows a Qt-backed table, a tree and an inspector sharing the same data. **Open paged data** loads a simulated 20,000-record dataset in the background, with pause/retry and source-side search. **Settings** saves/restores appearance and layout in `artifacts/showcase-settings.json`; running the example directly restores preferences at startup and saves on close. **Resources** includes animations, a collapsible panel and shortcuts to other demonstrations. Reduced motion is available in Settings.

`Ctrl+K` searches commands by name, description and category. **View → Context menus…** demonstrates right-click menus and shared actions. **View → Customize columns…** demonstrates column order, visibility and CSV export. Demo records and forms stay in memory; export writes only to the destination you choose.

Required Python packages are `python3-pyside6.qtcore`, `python3-pyside6.qtgui`, `python3-pyside6.qtqml`, `python3-pyside6.qtquick` and `python3-pyside6.qtquickcontrols2`. QML Controls, Layouts, Window, WorkerScript, Templates and Dialogs must also be available. These packages are installed on the validation host.

For a virtual environment with Python 3.10 or later:

```bash
uv sync --extra dev
uv run python examples/showcase.py
```

Alternatively:

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev]'
python examples/showcase.py
```

A normal virtual environment does not see Python packages installed by apt. Install `python3-venv` on Debian if the `venv` module is unavailable.

## Install from PyPI

The published package is named `aurora-ui-studio`; the Python import remains `aurora_ui`:

```bash
python -m pip install aurora-ui-studio
```

Then import `aurora_ui` in your application. On Linux, run it from a graphical desktop session with Qt Quick support.

## Example

```python
import aurora_ui as ui

app = ui.App(title="My application", theme="dark")
with app:
    with ui.Column(padding=32, gap=16, fill_width=True, fill_height=True):
        ui.Text("Welcome", size=28, weight="bold")
        name = ui.Input(placeholder="Your name")
        message = ui.Text().bind(
            "text", name, "text", transform=lambda text: f"Hello, {text or 'visitor'}!"
        )
        ui.Button("Continue", on_click=lambda: app.notify("Ready!", kind="success"))
        ui.Spacer()
app.run()
```

You can also specify a parent explicitly: `ui.Button("Save", parent=layout, on_click=save)`.

## Professional workbench

```bash
/usr/bin/python3 examples/workbench.py
```

Try checkboxes, selectors, images, progress bars and buttons inside tables; column filters and date ranges; line, bar and pie charts with PNG export; detachable panels; and edit history with `Ctrl+Z`/`Ctrl+Shift+Z`. Open the same demonstration through **View → Professional workbench…** in the showcase. Charts follow the filtered records, and panels preserve their controls when moved or detached.

The [professional features guide](docs/professional.md) describes these APIs and their limits. Generate a Debian installer with `/usr/bin/python3 tools/build_deb.py`; see the [distribution guide](docs/distribution.md).

## Components and features

| Area | API |
| --- | --- |
| Windows | `App`, `Window`, title, dimensions, font, theme and configurable palette |
| Layout | `DockArea`, `DockPanel`, `Collapsible`, `Column`, `Row`, `Grid`, `Card`, `Scroll`, `Split`, `Spacer`, `Separator` |
| Navigation | `ContextMenu`, `ContextArea`, `MenuButton`, `CommandPalette`, `Router`, `Tabs`, `Page`, `ListBox`, `MenuBar`, `Menu`, `Action`, `MenuSeparator` |
| Content and status | `Icon`, `IconButton`, `ToolBar`, `Text`, `Image`, `Badge`, `Alert`, `Busy`, `Progress` |
| Forms | `Form`, `Input`, `TextArea`, `Button`, `CheckBox`, `Switch`, `Select`, `RadioGroup`, `Slider`, `SpinBox` |
| Data | `Cell`, column filters, `Table`, `TableModel`/`DataTable`, `PagedTableModel`/`PageRequest`/`PageResult`, `TreeModel`/`Tree` |
| Dialogs | `Dialog`, `FileDialog`, `FolderDialog`, `ColorDialog` |
| Composition | `View`, `.add()`, `.remove()`, `.clear()`, `.replace()`, incremental mounting |
| Integration | `.get()`, `.set()`, `.on()`, `.bind()`, `.unbind()`, `.native` |
| Preferences | `Settings`, `App.save_state()`, `App.restore_state()`, `App.use_settings()` |
| Animation | `Tween`, `Sequence`, `Parallel`, pause, resume, cancellation and reduced motion |
| Charts | `Chart`: line, bar and pie charts, point events and PNG export |
| History | `UndoStack`, model edits, shared undo/redo actions and custom commands |
| Distribution | Debian package with the library, examples and application-menu entry |
| Closing | `CloseRequest`, close guards, deferred decisions and coordinated exit |
| Services | `App.notify()`, `App.run_task()`, `App.call_soon()` |

Light and dark themes include rounded controls, focus indicators and transitions. `Grid(min_cell_width=320)` adapts its column count; `Split` provides draggable dividers. Qt dialogs are used by default for English labels and consistent styling. `native=True` opts into system dialogs, whose language is controlled by the platform. Qt's default locale is set to English when an application is built. User-supplied text and saved data are not translated.

## Documentation

Start with the [documentation overview](docs/index.md), [installation tutorial](docs/getting-started.md) and [runnable recipes](docs/examples.md). The [practical API guide](docs/api.md) and feature guides cover the full toolkit; the [application guide](docs/application-guide.md) explains how to structure an independent project. See [design and accessibility](docs/design-accessibility.md), [tasks and error handling](docs/tasks-errors.md), [troubleshooting](docs/troubleshooting.md) and [compatibility](docs/compatibility.md) for production considerations.

Build the offline HTML portal with responsive navigation, local search, light/dark themes, code copying and a generated reference for all 70 public exports:

```bash
python -m pip install -r requirements-docs.txt
/usr/bin/python3 tools/build_docs.py
/usr/bin/python3 tools/check_docs.py
```

Open `dist/docs/index.html`, visit the [online documentation](https://acoroslinux.github.io/Aurora_ui_studio/), or extract `dist/aurora-ui-docs-1.1.0.zip`. Debian packages include the same portal at `/usr/share/doc/aurora-ui-studio/html/index.html`. No server or internet access is needed to read the local copy. See the [documentation build guide](docs/documentation.md) for complete instructions.

Nine complete programs in `examples/recipes/` cover greeting/state, validation, editable tables, background work, reusable views/routes, appearance, charts/export and paged loading. Each supports `--smoke-test` and `--screenshot`. The inventory application remains source-only and is excluded from Debian/wheel packages.

## Verification and previews

```bash
/usr/bin/python3 -m pytest -q
/usr/bin/python3 tools/render_preview.py
/usr/bin/python3 tools/render_preview.py --width 900 --height 640 --output artifacts/v014-compact
/usr/bin/python3 tools/render_workbench.py
```

With uv: `uv run pytest -q`. Previews use software rendering and do not need a monitor. Compiler-only checks also run without Qt: `python3 -m unittest discover -s tests -p test_compiler.py`.

Full UI validation uses Python 3.13 and Qt/PySide6 6.8.2 on Debian 13. The functional suite covers incremental composition, navigation, commands, menus, dialogs, coordinated closing, preferences, tasks, paging, typed/virtualized tables, filters, history, charts and docks. Disposable container checks also passed a real `.deb` upgrade from 0.15.0 to 1.0.0, reinstall, launch and purge.

Previews cover the showcase and workbench in light/dark themes, filtered charts and floating panels. Physical drag gestures and window-manager decorations still require verification in a graphical session.

## Current limits

`Table` uses an in-memory list with equal-width columns. Use `DataTable` for Qt models and row/column virtualization. `TableModel` stores all records in memory; `PagedTableModel` loads batches and retains accepted pages until `reload()`. Applications supply database/API integration.

Dynamic composition is supported in layouts and `Tabs`; declare the main application structure and menus before building the window. `Router` supports lazy factories and caching. General reparenting, multi-column trees, keyframe/path animations, and restoring maximized/fullscreen modes are not implemented. Docking uses five regions rather than arbitrary nested/tabbed dock layouts. Preferences require stable names. Bindings are one-way and must avoid cycles. `dispose()` permanently ends an `App` instance.

Native dialog integration depends on the platform. Accessibility has authored checks but no conformance certification. The PyPI wheel smoke test passed on Debian 12, Ubuntu 24.04, Arch, Fedora 45, openSUSE Tumbleweed and Void glibc; these checks create/close a headless Qt Quick window and do not provide full desktop validation. FreeBSD 15.1 and OpenBSD 8.0 passed equivalent smoke tests using native PySide6 packages. Windows and macOS are not currently in the validation plan.

## Author and license

Copyright (C) 2026 **Manuel Rosa** <manuelsilvarosa@gmail.com>. Aurora UI is licensed under **GPL-3.0-only**; see [LICENSE](LICENSE) and [COPYRIGHT](COPYRIGHT). Third-party dependencies retain their own licenses. See the [production readiness and validated scope](docs/production-readiness.md).

# Settings, layout, toolbars and icons

Available since experimental version 0.5. Examples use `import aurora_ui as ui`.

## Settings

```python
settings = ui.Settings("config/preferences.json", defaults={"language": "en"})
settings.set("language", "en-US")
settings.update({"recent_files": ["project.csv"], "notifications": True})
settings.save()
print(settings.get("language"))
settings.remove("recent_files").save()
```

Values must be JSON-compatible strings, finite numbers, booleans, lists, dictionaries or `None`, with string top-level keys. Construction reads an existing file but does not create a missing one. `.set()`/`.update()` change memory; `.save()` writes; `.reload()` reads again. Inputs and returned values are copied defensively.

Saving writes a temporary file in the same directory and atomically replaces the destination. Failure preserves the old file and removes the temporary file where possible. A per-instance lock protects threaded operations; concurrent instances/processes are not merged, so the last save wins.

Invalid JSON, unknown versions and nonfinite values raise `SettingsError`. Failed reload preserves in-memory values. Filesystem failures propagate as `OSError`; the application decides how to display them. Invalid source files are not automatically repaired or overwritten.

## Connect settings to App

```python
settings = ui.Settings("config/preferences.json")
app = ui.App(title="My application", settings=settings)
# Alternatively, after constructing the tree:
app.use_settings(settings, key="workspace", autosave=True)
```

`use_settings()` restores a saved layout when present. `autosave=True` saves when the main window closes, before secondary windows close. Saving failures reach `callbackFailed`/`sys.excepthook` but do not prevent exit.

```python
app.use_settings(settings, autosave=False, restore=False)
```

This changes saving behavior without immediately restoring. `dispose()` releases resources; it does not replace closing or explicit saving when you manage the event loop yourself.

## Save and restore manually

```python
app.save_state(settings)     # Requires a built interface
settings.reload()            # Read external disk changes again
app.restore_state(settings)  # True if a snapshot existed, otherwise False
```

Without an argument, these methods use the attached `Settings`. `key` supports separate snapshots. `save_state()` returns the saved snapshot. `restore_state()` works before or after `build()`; geometry is applied when native objects exist.

Snapshots include:

- Theme, accent, font and palette overrides, including reduced motion.
- Position/size of the main window and named secondary windows.
- Named `Split` panel dimensions.
- Named `DataTable` widths; since 0.12, column order and visibility too. See [columns](columns.md).
- Since 0.13, named `DockArea`/panel regions, dimensions and visibility, including floating windows. See [professional features](professional.md).

Model data, fields, passwords, selections, Router pages, open documents and navigation history are not persisted. Save additional preferences explicitly with `Settings.set()`.

## Stable names

```python
with ui.Split(name="workspace", fill_width=True, fill_height=True):
    with ui.Column(name="sidebar", width=230):
        ui.Text("Navigation")
    with ui.Column(name="content", fill_width=True):
        ui.DataTable(name="products", model=products, fill_height=True)

with ui.Window(name="inspector", title="Inspector"):
    with ui.Column(fill_width=True, fill_height=True):
        ui.DataTable(name="products", model=products, fill_height=True)
```

Window names are unique; `main` is reserved for the primary window. Named layout/table components are unique per type and host window. Tables in different windows can share a name.

Splitter children match by name, or position/type when unnamed. Structural/orientation changes skip incompatible splitter sizes. Different table headers skip that table's saved layout. Pre-0.12 snapshots restore original column order with all columns visible. Unknown/removed elements are ignored; unnamed secondary windows do not persist their layout.

Restoring does not open managed secondary windows. A dynamically created named window can recover geometry later. Geometry is constrained to an available screen; placement, activation and decoration depend on the window manager. Maximized/fullscreen modes, monitor selection and prior open/closed state are not restored. Floating dock visibility is a separate panel-layout preference and may reopen those windows when the host is visible.

Snapshots are fully validated before appearance or dimensions change; invalid values raise `SettingsError`. Preferences are not executable interface descriptions. The 0.14 English translation preserves identifiers and schema. Existing snapshots are not rewritten; tables whose translated headers differ safely skip incompatible layouts.

## Toolbars

```python
with ui.ToolBar(fill_width=True):
    ui.Button("Save", icon="save", on_click=save)
    ui.IconButton("refresh", label="Reload", on_click=reload)
    ui.Spacer(fill_height=False)
    ui.IconButton("window", label="Open inspector", on_click=inspector.open)
```

`ToolBar` is a horizontal layout with its own background, padding and spacing. It supports normal layout properties and dynamic children. Place it inside the main layout, rather than as a second main content root.

There is no automatic command overflow menu. Adapt composition/spacing or use icon-only buttons where appropriate.

## Icons

```python
ui.Icon("folder", size=24)
ui.Icon("check", color="#167b59", size=28)
ui.Button("Search", icon="search", icon_size=18)
ui.IconButton("save", label="Save changes", on_click=save)
print(ui.available_icons())
```

Included names are `back`, `briefcase`, `check`, `close`, `code`, `file`, `folder`, `forward`, `gamepad`, `globe`, `image`, `minus`, `package`, `play`, `plus`, `refresh`, `save`, `search`, `settings`, `window`, and `wrench`.

These original stroke drawings use Qt Quick Canvas, without an icon font or additional SVG plugin. Colors follow the theme and button variant/state. `Icon.color` overrides the color. Names refer to the included set rather than system icons.

`IconButton` requires a `label`, used for tooltip and accessibility name without visible text. It retains normal Button events, variants and checkable state. `Button.padding` controls horizontal padding.

## Showcase

Run `/usr/bin/python3 examples/showcase.py`. In **Settings**, use Save/Restore and the autosave switch. Direct execution uses `artifacts/showcase-settings.json`, relative to the working directory. The Data page has CSV export, clear-filter and inspector commands.

`create_app()` does not load preferences by default, keeping tests/previews reproducible. `create_app(settings_path=...)` enables persistence. Records and projects stay in session memory.

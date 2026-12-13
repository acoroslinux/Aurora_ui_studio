# Command palette and shared actions

Available since experimental version 0.7. Examples use `import aurora_ui as ui`.

## Search existing actions

```python
with app:
    with ui.MenuBar():
        with ui.Menu("File"):
            save = ui.Action("Save project", shortcut="Ctrl+S", category="Projects",
                description="Save changes to disk", keywords=["write", "persistence"], on_trigger=save_project)
    palette = ui.CommandPalette(title="What would you like to do?")
    with ui.Column(fill_height=True):
        ui.Button("Search commands", on_click=palette.open)
```

Ctrl+K opens the default palette. Automatic discovery collects Action instances in its host App/Window, excluding other windows. A palette is a direct host child and must be declared before building. Its modal popup follows the application theme, fits within the host and restores the previous focus when closed.

Metadata is optional: `description`, `category` and string-list `keywords` add searchable context. Menu labels are reused, with mnemonic markers removed for display. Shortcuts are shown without registering duplicate bindings in result rows.

## Explicit collections

```python
palette = ui.CommandPalette(parent=app, actions=[open_action, save_action])
palette.set_actions([save_action, other_action])
```

Explicit collections can be replaced at runtime and may include detached actions (`parent=None`). Such actions execute Python callbacks but do not create a native standalone shortcut by themselves. Duplicates, removed actions, another App's actions and wrong-thread objects are rejected before replacement.

Automatic discovery is scoped to the host. Reopening refreshes it; explicit collections remain explicit. Action/ancestor state changes update text, availability and check state live. Hidden actions are excluded; disabled actions remain visible and are skipped by keyboard selection.

## Search and navigation

Search is Unicode-normalized and case/accent-insensitive. All whitespace-separated tokens must match combined label, description, category, shortcut or keywords. Exact/prefix title matches rank first; ties retain source order. Search operates over the in-memory action collection while ListView virtualizes result controls.

```python
palette.open()
palette.search("save project")
palette.move(1)
palette.activate(palette.get("index"))
palette.close()
```

Arrow keys and Tab/Shift+Tab move between available results, wrapping around. Enter runs the selected action; Escape or clicking outside closes. Empty/no-enabled results use `index=-1`. `move()` accepts only `-1` or `1`. Invalid/unavailable activation returns `False`.

`results` returns a defensive copy of text, description, category, shortcut, enabled, checkable and checked metadata. The palette's query/index/opened state is available through `.get()` and normal state properties.

## Shared execution

```python
action.trigger()
action.set(enabled=False)
action.set(checkable=True, checked=True)
```

Mounted actions execute through their original QQuickAction, preserving native toggle/trigger order. Detached actions use the same Python semantics. Checkable actions toggle once. Action availability includes relevant ancestors.

Palette execution is deferred until closing and focus restoration finish, allowing the selected action to open a dialog cleanly. Availability, App identity and lifetime are rechecked before delivery. Disposal/removal suppresses stale callbacks. Application callback failures use normal error handling.

## Example and limits

```bash
/usr/bin/python3 examples/commands.py
/usr/bin/python3 examples/showcase.py
```

The dedicated example shares commands between menus, shortcuts and the palette. In the showcase, use Ctrl+K or the search button. Search “navigation”, “theme”, “documents” or “professional workbench”.

Avoid duplicate shortcuts within a host. The palette does not provide a remote search service, command arguments or automatic fuzzy matching beyond normalized token search. Large collections should be measured on target hardware. Action metadata is application-provided content and is not automatically translated.

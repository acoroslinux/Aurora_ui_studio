# Context menus and menu buttons

Available since experimental version 0.11. Examples use `import aurora_ui as ui`.

## An area with actions

```python
app = ui.App(title="Context actions")

def execute():
    context = menu.context
    identifier = context.data["id"] if context else None
    app.notify(f"Run item {identifier}")

with app:
    action = ui.Action("Run", shortcut="Ctrl+E", on_trigger=execute)
    option = ui.Action("Favorite", checkable=True)
    menu = ui.ContextMenu(actions=[action, None, option])
    with ui.Column(padding=24, fill_height=True):
        with ui.ContextArea(menu=menu, context_data={"id": 42},
                            accessible_name="Card actions", fill_height=True):
            ui.Text("Right-click this area", size=22)
            ui.Input(placeholder="Text and focus are preserved")
        ui.MenuButton("Actions ▾", menu=menu, context_data={"id": 42})
app.run()
```

ContextArea is a Column-like layout supporting normal spacing/padding. Right-click opens the menu. Menu or Shift+F10 works when it or a descendant has focus. Nested areas route the request to the nearest relevant area.

MenuButton reuses Button and opens near its lower edge, initially selecting an available action for keyboard use. Escape/click-outside closes; Qt handles arrows and Enter.

## Shared actions

```python
menu = ui.ContextMenu(parent=app, actions=[open_action, rename_action, None, favorite_action])
palette = ui.CommandPalette(parent=app, actions=[open_action, rename_action, favorite_action])
```

Collections accept Action instances, with `None` as separator. Text, enabled/visible state, check state and displayed shortcuts are shared with original actions. Shortcuts are informational in the popup and are not registered a second time. Hidden actions are removed; disabled actions are displayed but skipped. Leading/trailing/consecutive separators are normalized. An empty menu does not open.

ContextMenu is a direct App/Window child declared before building. Sources must share its host window. Actions must share the App/thread or be detached with `parent=None`. Detached actions work in the popup but do not install their own native shortcut/menu item.

## Opening context

`menu.context` is a `MenuContext`:

| Field | Meaning |
| --- | --- |
| `source` | Source component, or `None` for coordinate-only popup |
| `data` | Copied JSON source data or explicit popup data |
| `x`, `y` | Requested point in the host menu layer's logical coordinates |
| `keyboard` | Whether opening requested keyboard selection |

Context exists while open and during selected-action delivery. It is cleared after cancelling or finishing the chosen callback. Later execution of a shared action does not reuse an old popup target.

```python
def rename():
    context = menu.context
    identifier = context.data["id"] if context else selected_id
    open_rename_dialog(identifier)
```

Capture values before returning if a later dialog/task needs them. Context is a snapshot rather than an editable source. `context_data` accepts finite JSON, typically an ID. Updating source data closes the popup and invalidates the previous selection.

## Dynamic preparation

```python
def prepare(context):
    record = records[context.data["id"]]
    rename_action.set(enabled=not record["locked"])
    favorite_action.set(checked=record["favorite"])

menu.on("open", prepare)
menu.set_actions([open_action, None, rename_action, favorite_action])
```

`on_open` receives the new context before display. It can update actions/collections or cancel with `menu.close()`. Exceptions cancel opening and reach normal callback error handling.

`set_actions()` validates before replacing. It rejects duplicates, removed objects and wrong-App/thread actions. Runtime changes preserve selection by action identity when possible. `on_close` has no arguments and runs once for a menu that opened, before selected-action execution; context is still available then.

## Programmatic opening

```python
menu.open_for(area, 20, 30)
menu.open_for(area, 20, 30, keyboard=True)
menu.popup(120, 80, data={"id": 42})
menu.close()
```

`open_for()` maps local source coordinates into the host menu layer, respecting visual transforms. `popup()` uses layer coordinates without a source. Points must be finite; final placement is constrained to fit. Accepted openings return `True`; unavailable/empty/cancelled openings return `False`. Unbuilt or wrong-window sources produce explicit errors.

Read `get("opened")`. `entries` returns copied displayed metadata, including separators. `activate(index)` chooses an available entry, primarily for integration/testing.

## Focus and lifecycle

Selection closes the popup and queues the original action for the next UI tick. Delivery is cancelled if the source is removed/unavailable, its data or the collection changes, or the menu reopens first. Action availability is rechecked. Hiding/closing the host or disposing the App suppresses stale delivery.

Opening another context menu closes the previous one in that window. Opening its command palette also closes the popup. Sources can be added dynamically while the menu remains a declared host child. Internal QQmlContext lifetime is separate from public MenuContext data.

## Example and limits

```bash
/usr/bin/python3 examples/context_menus.py
/usr/bin/python3 examples/showcase.py
```

Use **View → Context menus…**, Ctrl+K or Resources. Cards share actions with the Item menu and action button. A protected card disables rename/removal; duplication creates an editable card.

ContextMenu does not yet support nested submenus or automatic cell/node hit identification in DataTable/Tree. Supply context_data or target the application's current selection. Normal menu bars retain their declared structure. A full screen-reader audit remains pending; provide descriptive accessible names.

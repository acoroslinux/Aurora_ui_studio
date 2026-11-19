# Dynamic composition, reusable components and navigation

Available since experimental version 0.3. Examples use `import aurora_ui as ui`.

## Add and remove at runtime

Layouts accept new components after `app.build()`/`run()` using the same construction API:

```python
with layout:
    with ui.Card() as card:
        ui.Text("New card")
        ui.Button("Remove this card", on_click=card.remove)

field = ui.Input(parent=layout, placeholder="Created at runtime")
app.flush()
field.native.forceActiveFocus()
field.remove()
layout.clear()
```

The Python tree updates immediately. Qt mounts the new fragment on the next UI tick, after the current callback. Existing native controls, values and focus are preserved. Call `app.flush()` if you need immediate native access.

Removal disconnects callbacks/bindings, detaches content and schedules native cleanup after the callback. `.native` becomes `None` immediately. Removed components cannot be re-added; create new instances. `.get()` still exposes their last Python state.

Dynamic layouts include `Column`, `Row`, `Grid`, `Card`, `Scroll`, `Page`, `Form`, `View`, `Router`, Dialog content and Split panels. Main App structure and menus are declared before building. [Tabs](tabs.md) supports dynamic pages since 0.9. [Dock panels](professional.md) support visual relocation within their workspace.

## Insert and replace

```python
# parent=None creates a detached component even inside a with block.
new_field = ui.Input(parent=None, placeholder="First field")
layout.add(new_field, index=0)
replacement = old_label.replace(ui.Text(parent=None, text="Replacement"))
```

`add()` requires an unattached, unbuilt, nonremoved component and rejects cycles. `replace()` inserts at the old position and removes the previous instance. `Tabs.move_page()` reorders within a tab group. General reparenting of arbitrary mounted components is not supported.

All tree mutations belong on the main thread; use `call_soon()` from workers. Do not edit `children` or `owner` directly. Removing a binding source disconnects it while preserving the target's last value. Fragment-compilation errors remove the failed fragment and propagate through `flush()`; automatic mounting forwards errors through application error handling.

## Reusable components

Subclass `View`, declare `defaults`/`events` and implement `compose()`. It runs once with the View as implicit parent.

```python
class CounterCard(ui.View):
    defaults = {"title": "Counter", "value": 0}
    events = ("change",)

    def compose(self):
        with ui.Card():
            ui.Text(weight="bold").bind("text", self, "title")
            ui.Text(size=30).bind("text", self, "value", transform=str)
            ui.Button("Add", on_click=lambda: self.emit_event("change", self.get("value") + 1))

counter = CounterCard(parent=layout, title="Visits", value=10,
                      on_change=lambda value: print("New value:", value))
counter.set(title="Clicks", value=20)
```

`View` is a column layout. Inherited defaults such as padding/gap remain available when subclasses define their own defaults. State must be JSON-compatible. Copying `self.get("title")` into a child supplies only an initial value; `.bind()` keeps it live. Store child references on your subclass for custom methods.

`emit_event()` invokes declared Python events. Standard events retain automatic state updates: `change` → `value`, `select` → `index`, `toggle` → `checked`, `input` → `text`. Custom events pass their payload without automatic state mutation.

Do not call `compose()` manually or process Qt events while constructing a component. Use background tasks for long work. The showcase's `CounterCard` is reused by `examples/navigation.py`.

## Lazy routes

```python
router = ui.Router(parent=layout, initial="/", fill_height=True)

@router.route("/")
def home(params):
    ui.Text("Home", size=26, weight="bold")
    ui.Input(placeholder="This text stays when you return")
    ui.Button("Open project 42", on_click=lambda: router.go("/projects/42"))

@router.route("/projects/:id")
def project(params):
    ui.Text(f"Project {params['id']}", size=26)
    ui.Input(placeholder="Project notes")
    ui.Button("Back", on_click=router.back)
```

Factories receive a parameter dictionary. Router supplies an implicit page layout; build controls inside the function without needing to return a component. The initial route opens during preparation, and other factories run on their first visit.

Routes can be registered after building. For a dynamic Router, register them before the callback ends or `flush()` runs. `initial=None` starts without a page; navigate explicitly.

```python
router.go("/projects/42", section="summary")
# params == {"id": "42", "section": "summary"}
```

Paths start with `/`; query strings, fragments, redirects and network URLs are not interpreted. Static routes take priority; otherwise registration order breaks ties between equally parameterized patterns. Unknown routes raise `KeyError`. Extra parameters must be JSON-compatible and cannot conflict with captured path values.

## History and caching

```python
router.back()
router.forward()
router.go("/projects/7", replace=True)
back_button.bind("enabled", router, "can_back")
path_label.bind("text", router, "path")
```

`path`/`params` describe the active page; change them through navigation methods. `current` exposes its layout. `history` returns a copy. `can_back`/`can_forward` support bindings. `on_navigate` receives `path` and `params` after successful navigation.

By default, each path/parameter combination keeps its page and controls cached. Revisiting the current combination does not add history. Navigating after going back discards the forward branch.

```python
@router.route("/temporary", cache=False)
def temporary(params):
    ui.Input(placeholder="Starts empty on each new visit")
```

Uncached pages are removed on leaving and rebuilt on return. `clear_cache()` releases inactive cached pages; history remains and can recreate them. State is session-only. Cache has no automatic limit; clear it or disable it where appropriate.

Factory/compiler failures preserve the previous page/history. Do not navigate or open nested event loops inside factories. Manage Router contents through navigation and cache APIs, not direct child mutation.

## Examples

```bash
/usr/bin/python3 examples/showcase.py
/usr/bin/python3 examples/navigation.py
```

Add/remove counters, write in fields, navigate away and return to check state preservation.

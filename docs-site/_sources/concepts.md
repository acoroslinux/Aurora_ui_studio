# Core concepts

Aurora keeps a Python component tree and compiles its visual representation to Qt Quick. Component state stays live after the window has been built.

## Ownership and visual structure

Use one `App` with exactly one main visual content root. Menus, actions, dialogs and managed secondary windows can be additional direct children of the application. A container's `with` block supplies the parent automatically; `parent=container` makes it explicit.

```python
app = ui.App(title="Workspace")
with app:
    with ui.Column(fill_width=True, fill_height=True) as content:
        ui.Text("Dashboard")
ui.Button("Reload", parent=content, on_click=reload_data)
```

Here `ui` means `import aurora_ui as ui`; `reload_data` is an application callback. Use `parent=None` when constructing a detached component inside another component's `with` block. Ordinary mounted components cannot be freely reparented. Dock panels provide their own supported relocation operations.

## State is explicit

```python
field = ui.Input(parent=content, text="Initial value")
print(field.get("text"))
field.set(text="Updated", enabled=True)
```

`.set()` validates the supplied change before applying it. Unknown properties and invalid values raise exceptions. State values must be finite JSON-compatible data; Python callables belong in callbacks or designated constructor arguments, not arbitrary state.

`.get()` returns defensive copies of mutable values. Editing a returned list or dictionary will not update the UI. Replace the value through `.set()` or a model's mutation methods. Use the [reference](reference.md) to find supported properties and defaults rather than guessing Qt property names.

## Events and live bindings

```python
button.on("click", save)
field.on("input", lambda text: print(text))
label.bind("text", field, "text", transform=str.upper)
label.unbind("text")
```

Constructor callbacks use `on_click=save`; `.on("click", save)` registers or replaces one later. State changes caused by user input occur before its callback. Programmatic `.set()` changes state without simulating user events.

Bindings are one-way. They apply immediately and then follow the source. `.set()` does not remove an existing binding; `.unbind()` stops it while keeping the last value. Keep transforms valid for every expected source value and avoid cycles. Removing a source disconnects its bindings.

## Logical dimensions and layouts

Dimensions use Qt logical pixels, with device scaling handled by Qt. Layouts determine the actual control dimensions from preferences and available space.

| Property | Purpose |
| --- | --- |
| `width`, `height` | Preferred dimensions |
| `min_width`, `min_height` | Lower bounds |
| `max_width`, `max_height` | Upper bounds |
| `fill_width`, `fill_height` | Grow into available space |
| `stretch` | Relative growth where supported by the layout |
| `visible`, `enabled` | Visibility and interaction |
| `tooltip` | Pointer help text |
| `name` | Stable application/persistence identifier |
| `accessible_name`, `accessible_description` | Assistive-technology labels |
| `tab_focus` | Whether supported interactive controls join keyboard traversal |

Use `Row`/`Column` for simple arrangements, `Grid` for adaptive cards, `Scroll` for content larger than the window and `Split` for user-resizable panels. Enable fill flags on the main root and on content intended to grow. A `Spacer` consumes available space; it is not a fixed margin.

## Component state and model data

Use component state for UI presentation. Use `TableModel` or a custom Qt model for structured records. Use a database or application service for durable business data. Layout `Settings` do not automatically save form values or table records.

`TableModel` and paged model rows are not child components. Mutate them using the model APIs, which perform validation and emit the Qt notifications the view needs.

## Dynamic composition

Layouts support incremental additions after building. The Python tree updates immediately; native fragments mount on the next UI tick. Call `app.flush()` only when you need native access immediately.

```python
new_label = ui.Text(parent=content, text="Added later")
app.flush()
new_label.remove()
```

Removal releases resources and disconnects callbacks/bindings. Removed objects cannot be reattached. Use [View and Router](composition.md) for reusable parts and navigation, and [Tabs](tabs.md) for changing document workspaces.

## Threads and lifecycle

Construct and mutate components/models on the UI thread. Run blocking work using `app.run_task()` and apply results in its success/error callbacks. For another worker thread, schedule an update with `app.call_soon()`.

`build()` creates Qt objects without starting the main event loop. `.native` is available after successful mounting. `run()` owns the ordinary event-loop/disposal cycle. For an externally managed Qt event loop, call `dispose()` explicitly on the UI thread. Disposal is permanent; create a new App rather than rebuilding a disposed instance.

Callback exceptions reach `sys.excepthook` and `callbackFailed`. Applications should handle expected errors close to the operation and present a useful recovery action. See [tasks and failures](tasks-errors.md).

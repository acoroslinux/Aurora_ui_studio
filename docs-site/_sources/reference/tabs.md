# Tabs

Manage Page children with selection, dynamic addition, reordering and close requests.

**Import:** `from aurora_ui import Tabs`  
**Feature guide:** [Read the guide](../tabs.md)

## Constructor

```text
Tabs(**properties)
```

| Parameter | Notes |
| --- | --- |
| `properties` | Supported state keys and on_event callbacks; see the default-state/events tables. |

## Usage example

Examples use `import aurora_ui as ui`. Names such as `app`, `layout`, `model` and workflow callbacks are supplied by your application; see the complete runnable recipes for a full program.

```python
with ui.Tabs(parent=layout, fill_height=True) as tabs:
    with ui.Page(title="Overview"):
        ui.Text("Overview content")
    with ui.Page(title="Notes", closable=True):
        ui.TextArea(fill_height=True)

tabs.add_page("Another page")
```

State properties and callbacks are accepted as keyword arguments. Unknown keys are rejected. Common layout/accessibility properties are described in [core concepts](../concepts.md#logical-dimensions-and-layouts).

Inherits `.get()`, `.set()`, `.on()`, `.bind()`, `.unbind()`, `.focus()`, tree operations and `.native` from [Component](component.md).

## Default state

Defaults below include inherited component state. Values are read from the current implementation when this documentation is built.

| Property | Default | Notes |
| --- | --- | --- |
| `close_shortcut` | `"Ctrl+W"` | Qt key sequence for closing the focused group's current tab. |
| `index` | `0` | Zero-based selection index; -1 means no selection where supported. |
| `offset_x` | `0.0` | Visual horizontal translation; it does not change layout allocation. |
| `offset_y` | `0.0` | Visual vertical translation; it does not change layout allocation. |
| `opacity` | `1.0` | Visual alpha between 0 and 1. |
| `rotation` | `0.0` | Visual rotation in degrees; it does not rearrange siblings. |
| `scale` | `1.0` | Nonnegative visual scale; it does not change layout allocation. |

## Events

Use the constructor callback below or register later with `.on("event", callback)`. Callback state updates precede delivery; ordinary `.set()` does not simulate user interaction.

| Callback | Payload |
| --- | --- |
| `on_close_request` | A CloseRequest for App/Window; a Page for Tabs. The application decides how to proceed. |
| `on_select` | Selected zero-based index, or -1 for no selection where supported. |

## Methods

### add

```text
add(self, child, *, index=None)
```

Adopt an unattached component; live layouts mount it on the next UI tick.

### add_page

```text
add_page(self, title='Page', *, index=None, select=True, **properties)
```

See the linked feature guide for this operation's contract.

### move_page

```text
move_page(self, page, index)
```

See the linked feature guide for this operation's contract.

### request_close

```text
request_close(self, index)
```

See the linked feature guide for this operation's contract.

### select_page

```text
select_page(self, index)
```

See the linked feature guide for this operation's contract.

### set

```text
set(self, **properties)
```

Validate the supplied state changes before applying them together. Return this component; do not simulate user callbacks or remove existing bindings.

### step

```text
step(self, direction)
```

See the linked feature guide for this operation's contract.


## Readable properties

Read these as Python attributes rather than through `.get()`. Component state keys in the earlier table still use `.get("key")`.

| Attribute | Notes |
| --- | --- |
| `current` | See the feature guide for this attribute's semantics. |
| `currentUid` | Qt-observable property. |
| `pages` | Qt-observable property. |

## Qt signals

Connect through `instance.signal_name.connect(callback)`. Signals provide Qt observation and differ from the constructor's on_event callbacks. Most components inherit `stateChanged`, `motionChanged` and `callbackFailed`.

| Signal | Declaration |
| --- | --- |
| `callbackFailed` | `callbackFailed(QString)` |
| `currentChanged` | `currentChanged()` |
| `motionChanged` | `motionChanged()` |
| `pagesChanged` | `pagesChanged()` |
| `stateChanged` | `stateChanged()` |

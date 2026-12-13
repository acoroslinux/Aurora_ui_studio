# ListBox

Select a zero-based item from a scrollable string list.

**Import:** `from aurora_ui import ListBox`  
**Feature guide:** [Read the guide](../api.md)

## Constructor

```text
ListBox(parent=<implicit parent>, **properties)
```

| Parameter | Notes |
| --- | --- |
| `parent` | Owning component/QObject. Component construction can use the enclosing with context; parent=None explicitly detaches. |
| `properties` | Supported state keys and on_event callbacks; see the default-state/events tables. |

## Usage example

Examples use `import aurora_ui as ui`. Names such as `app`, `layout`, `model` and workflow callbacks are supplied by your application; see the complete runnable recipes for a full program.

```python
ui.ListBox(parent=layout, items=["Projects", "People", "Settings"],
           on_select=lambda index: navigate_to_section(index))
```

State properties and callbacks are accepted as keyword arguments. Unknown keys are rejected. Common layout/accessibility properties are described in [core concepts](../concepts.md#logical-dimensions-and-layouts).

Inherits `.get()`, `.set()`, `.on()`, `.bind()`, `.unbind()`, `.focus()`, tree operations and `.native` from [Component](component.md).

## Default state

Defaults below include inherited component state. Values are read from the current implementation when this documentation is built.

| Property | Default | Notes |
| --- | --- | --- |
| `height` | `220` | Preferred height in Qt logical pixels. |
| `index` | `-1` | Zero-based selection index; -1 means no selection where supported. |
| `items` | `[]` | Ordered list of string choices. |
| `offset_x` | `0.0` | Visual horizontal translation; it does not change layout allocation. |
| `offset_y` | `0.0` | Visual vertical translation; it does not change layout allocation. |
| `opacity` | `1.0` | Visual alpha between 0 and 1. |
| `rotation` | `0.0` | Visual rotation in degrees; it does not rearrange siblings. |
| `scale` | `1.0` | Nonnegative visual scale; it does not change layout allocation. |

## Events

Use the constructor callback below or register later with `.on("event", callback)`. Callback state updates precede delivery; ordinary `.set()` does not simulate user interaction.

| Callback | Payload |
| --- | --- |
| `on_select` | Selected zero-based index, or -1 for no selection where supported. |

## Qt signals

Connect through `instance.signal_name.connect(callback)`. Signals provide Qt observation and differ from the constructor's on_event callbacks. Most components inherit `stateChanged`, `motionChanged` and `callbackFailed`.

| Signal | Declaration |
| --- | --- |
| `callbackFailed` | `callbackFailed(QString)` |
| `motionChanged` | `motionChanged()` |
| `stateChanged` | `stateChanged()` |

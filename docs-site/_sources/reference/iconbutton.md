# IconButton

Provide a compact icon action with an accessible text label.

**Import:** `from aurora_ui import IconButton`  
**Feature guide:** [Read the guide](../settings-toolbars.md)

## Constructor

```text
IconButton(icon, *, label, **kwargs)
```

| Parameter | Notes |
| --- | --- |
| `icon` | Built-in icon name; an empty string disables the icon where supported. |
| `label` | Required nonempty accessible/tooltip label for an icon-only button. |
| `kwargs` | Supported state keys and on_event callbacks; see the default-state/events tables. |

## Usage example

Examples use `import aurora_ui as ui`. Names such as `app`, `layout`, `model` and workflow callbacks are supplied by your application; see the complete runnable recipes for a full program.

```python
ui.IconButton("refresh", parent=layout, label="Reload records", on_click=reload_records)
```

State properties and callbacks are accepted as keyword arguments. Unknown keys are rejected. Common layout/accessibility properties are described in [core concepts](../concepts.md#logical-dimensions-and-layouts).

Inherits `.get()`, `.set()`, `.on()`, `.bind()`, `.unbind()`, `.focus()`, tree operations and `.native` from [Component](component.md).

## Default state

Defaults below include inherited component state. Values are read from the current implementation when this documentation is built.

| Property | Default | Notes |
| --- | --- | --- |
| `checkable` | `false` | Allow the control/action to toggle checked state. |
| `checked` | `false` | Current boolean state. |
| `fill_width` | `false` | Grow horizontally into available layout space. |
| `icon` | `""` | Built-in icon name; an empty string disables the icon where supported. |
| `icon_size` | `20` | Preferred icon size in logical pixels. |
| `offset_x` | `0.0` | Visual horizontal translation; it does not change layout allocation. |
| `offset_y` | `0.0` | Visual vertical translation; it does not change layout allocation. |
| `opacity` | `1.0` | Visual alpha between 0 and 1. |
| `padding` | `10` | Inner padding in logical pixels. |
| `rotation` | `0.0` | Visual rotation in degrees; it does not rearrange siblings. |
| `scale` | `1.0` | Nonnegative visual scale; it does not change layout allocation. |
| `text` | `""` | Displayed or editable text. |
| `variant` | `"ghost"` | primary, secondary, danger or ghost. |
| `width` | `44` | Preferred width in Qt logical pixels. |

## Events

Use the constructor callback below or register later with `.on("event", callback)`. Callback state updates precede delivery; ordinary `.set()` does not simulate user interaction.

| Callback | Payload |
| --- | --- |
| `on_click` | No arguments. The user activated the button. |
| `on_toggle` | Boolean checked state, already applied before the callback. |

## Qt signals

Connect through `instance.signal_name.connect(callback)`. Signals provide Qt observation and differ from the constructor's on_event callbacks. Most components inherit `stateChanged`, `motionChanged` and `callbackFailed`.

| Signal | Declaration |
| --- | --- |
| `callbackFailed` | `callbackFailed(QString)` |
| `motionChanged` | `motionChanged()` |
| `stateChanged` | `stateChanged()` |

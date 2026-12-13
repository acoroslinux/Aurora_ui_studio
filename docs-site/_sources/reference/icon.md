# Icon

Draw one of Aurora's built-in stroke icons without an external icon font.

**Import:** `from aurora_ui import Icon`  
**Feature guide:** [Read the guide](../settings-toolbars.md)

## Constructor

```text
Icon(icon='plus', **kwargs)
```

| Parameter | Notes |
| --- | --- |
| `icon` | Built-in icon name; an empty string disables the icon where supported. |
| `kwargs` | Supported state keys and on_event callbacks; see the default-state/events tables. |

## Usage example

Examples use `import aurora_ui as ui`. Names such as `app`, `layout`, `model` and workflow callbacks are supplied by your application; see the complete runnable recipes for a full program.

```python
ui.Icon(parent=layout, icon="folder", size=24)
```

State properties and callbacks are accepted as keyword arguments. Unknown keys are rejected. Common layout/accessibility properties are described in [core concepts](../concepts.md#logical-dimensions-and-layouts).

Inherits `.get()`, `.set()`, `.on()`, `.bind()`, `.unbind()`, `.focus()`, tree operations and `.native` from [Component](component.md).

## Default state

Defaults below include inherited component state. Values are read from the current implementation when this documentation is built.

| Property | Default | Notes |
| --- | --- | --- |
| `color` | `""` | Explicit Qt color, or an empty value for automatic theme styling where supported. |
| `fill_width` | `false` | Grow horizontally into available layout space. |
| `icon` | `"plus"` | Built-in icon name; an empty string disables the icon where supported. |
| `offset_x` | `0.0` | Visual horizontal translation; it does not change layout allocation. |
| `offset_y` | `0.0` | Visual vertical translation; it does not change layout allocation. |
| `opacity` | `1.0` | Visual alpha between 0 and 1. |
| `rotation` | `0.0` | Visual rotation in degrees; it does not rearrange siblings. |
| `scale` | `1.0` | Nonnegative visual scale; it does not change layout allocation. |
| `size` | `20` | Preferred text or icon size, depending on the component. |

## Qt signals

Connect through `instance.signal_name.connect(callback)`. Signals provide Qt observation and differ from the constructor's on_event callbacks. Most components inherit `stateChanged`, `motionChanged` and `callbackFailed`.

| Signal | Declaration |
| --- | --- |
| `callbackFailed` | `callbackFailed(QString)` |
| `motionChanged` | `motionChanged()` |
| `stateChanged` | `stateChanged()` |

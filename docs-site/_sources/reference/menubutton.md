# MenuButton

Open a shared context menu from a standard button.

**Import:** `from aurora_ui import MenuButton`  
**Feature guide:** [Read the guide](../context-menus.md)

## Constructor

```text
MenuButton(text='Actions ▾', *, menu, **properties)
```

| Parameter | Notes |
| --- | --- |
| `text` | Displayed or editable text. |
| `menu` | Shared ContextMenu opened by this source component. |
| `properties` | Supported state keys and on_event callbacks; see the default-state/events tables. |

## Usage example

Examples use `import aurora_ui as ui`. Names such as `app`, `layout`, `model` and workflow callbacks are supplied by your application; see the complete runnable recipes for a full program.

```python
ui.MenuButton("Record actions", parent=layout, menu=context_menu)
```

State properties and callbacks are accepted as keyword arguments. Unknown keys are rejected. Common layout/accessibility properties are described in [core concepts](../concepts.md#logical-dimensions-and-layouts).

Inherits `.get()`, `.set()`, `.on()`, `.bind()`, `.unbind()`, `.focus()`, tree operations and `.native` from [Component](component.md).

## Default state

Defaults below include inherited component state. Values are read from the current implementation when this documentation is built.

| Property | Default | Notes |
| --- | --- | --- |
| `checkable` | `false` | Allow the control/action to toggle checked state. |
| `checked` | `false` | Current boolean state. |
| `context_data` | `null` | JSON-compatible context payload copied when opening a context menu. |
| `icon` | `""` | Built-in icon name; an empty string disables the icon where supported. |
| `icon_size` | `20` | Preferred icon size in logical pixels. |
| `offset_x` | `0.0` | Visual horizontal translation; it does not change layout allocation. |
| `offset_y` | `0.0` | Visual vertical translation; it does not change layout allocation. |
| `opacity` | `1.0` | Visual alpha between 0 and 1. |
| `padding` | `18` | Inner padding in logical pixels. |
| `rotation` | `0.0` | Visual rotation in degrees; it does not rearrange siblings. |
| `scale` | `1.0` | Nonnegative visual scale; it does not change layout allocation. |
| `text` | `""` | Displayed or editable text. |
| `variant` | `"secondary"` | primary, secondary, danger or ghost. |

## Events

Use the constructor callback below or register later with `.on("event", callback)`. Callback state updates precede delivery; ordinary `.set()` does not simulate user interaction.

| Callback | Payload |
| --- | --- |
| `on_click` | No arguments. The user activated the button. |
| `on_toggle` | Boolean checked state, already applied before the callback. |

## Qt integration and renderer hooks

These Aurora-defined members support Qt model protocols, QML delivery or lower-level integration. Prefer the high-level operations above for ordinary application code. Their presence does not mean a native interaction should be simulated by calling them.

| Member | Notes |
| --- | --- |
| `dispatch(self, event, value)` | See the linked feature guide for this operation's contract. |

## Qt signals

Connect through `instance.signal_name.connect(callback)`. Signals provide Qt observation and differ from the constructor's on_event callbacks. Most components inherit `stateChanged`, `motionChanged` and `callbackFailed`.

| Signal | Declaration |
| --- | --- |
| `callbackFailed` | `callbackFailed(QString)` |
| `motionChanged` | `motionChanged()` |
| `stateChanged` | `stateChanged()` |

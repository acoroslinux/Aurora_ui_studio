# Action

Share a callback, shortcut and enabled/checkable state between command surfaces.

**Import:** `from aurora_ui import Action`  
**Feature guide:** [Read the guide](../commands.md)

## Constructor

```text
Action(text='', **kwargs)
```

| Parameter | Notes |
| --- | --- |
| `text` | Displayed or editable text. |
| `kwargs` | Supported state keys and on_event callbacks; see the default-state/events tables. |

## Usage example

Examples use `import aurora_ui as ui`. Names such as `app`, `layout`, `model` and workflow callbacks are supplied by your application; see the complete runnable recipes for a full program.

```python
save_action = ui.Action("Save", parent=app, shortcut="Ctrl+S",
                        description="Save the current document", on_trigger=save_document)
save_action.set(enabled=False)
```

State properties and callbacks are accepted as keyword arguments. Unknown keys are rejected. Common layout/accessibility properties are described in [core concepts](../concepts.md#logical-dimensions-and-layouts).

Inherits `.get()`, `.set()`, `.on()`, `.bind()`, `.unbind()`, `.focus()`, tree operations and `.native` from [Component](component.md).

## Default state

Defaults below include inherited component state. Values are read from the current implementation when this documentation is built.

| Property | Default | Notes |
| --- | --- | --- |
| `category` | `""` | Grouping/search label for shared commands. |
| `checkable` | `false` | Allow the control/action to toggle checked state. |
| `checked` | `false` | Current boolean state. |
| `description` | `""` | Searchable command description. |
| `keywords` | `[]` | Additional searchable command terms, as strings. |
| `offset_x` | `0.0` | Visual horizontal translation; it does not change layout allocation. |
| `offset_y` | `0.0` | Visual vertical translation; it does not change layout allocation. |
| `opacity` | `1.0` | Visual alpha between 0 and 1. |
| `rotation` | `0.0` | Visual rotation in degrees; it does not rearrange siblings. |
| `scale` | `1.0` | Nonnegative visual scale; it does not change layout allocation. |
| `shortcut` | `""` | Qt key sequence; avoid duplicate shortcuts in a host. |
| `text` | `""` | Displayed or editable text. |

## Events

Use the constructor callback below or register later with `.on("event", callback)`. Callback state updates precede delivery; ordinary `.set()` does not simulate user interaction.

| Callback | Payload |
| --- | --- |
| `on_toggle` | Boolean checked state, already applied before the callback. |
| `on_trigger` | No arguments. The shared action was invoked. |

## Methods

### trigger

```text
trigger(self)
```

Execute the same action used by menus and shortcuts, once.


## Readable properties

Read these as Python attributes rather than through `.get()`. Component state keys in the earlier table still use `.get("key")`.

| Attribute | Notes |
| --- | --- |
| `available` | See the feature guide for this attribute's semantics. |

## Qt signals

Connect through `instance.signal_name.connect(callback)`. Signals provide Qt observation and differ from the constructor's on_event callbacks. Most components inherit `stateChanged`, `motionChanged` and `callbackFailed`.

| Signal | Declaration |
| --- | --- |
| `callbackFailed` | `callbackFailed(QString)` |
| `motionChanged` | `motionChanged()` |
| `stateChanged` | `stateChanged()` |

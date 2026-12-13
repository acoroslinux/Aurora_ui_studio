# Input

Edit one line of text with optional password mode, validation and submit callbacks.

**Import:** `from aurora_ui import Input`  
**Feature guide:** [Read the guide](../api.md)

## Constructor

```text
Input(*, validator=None, **kwargs)
```

| Parameter | Notes |
| --- | --- |
| `validator` | Text validation callback returning an error message or None. |
| `kwargs` | Supported state keys and on_event callbacks; see the default-state/events tables. |

## Usage example

Examples use `import aurora_ui as ui`. Names such as `app`, `layout`, `model` and workflow callbacks are supplied by your application; see the complete runnable recipes for a full program.

```python
ui.Input(parent=layout, placeholder="Search", accessible_name="Search records",
         on_submit=lambda text: search_records(text))
```

State properties and callbacks are accepted as keyword arguments. Unknown keys are rejected. Common layout/accessibility properties are described in [core concepts](../concepts.md#logical-dimensions-and-layouts).

Inherits `.get()`, `.set()`, `.on()`, `.bind()`, `.unbind()`, `.focus()`, tree operations and `.native` from [Component](component.md).

## Default state

Defaults below include inherited component state. Values are read from the current implementation when this documentation is built.

| Property | Default | Notes |
| --- | --- | --- |
| `clearable` | `false` | Show an optional clear action for nonempty editable text; clearing emits one input event and preserves focus. |
| `error` | `""` | Current validation error message, also exposed to accessibility. |
| `icon` | `""` | Built-in icon name; an empty string disables the icon where supported. |
| `offset_x` | `0.0` | Visual horizontal translation; it does not change layout allocation. |
| `offset_y` | `0.0` | Visual vertical translation; it does not change layout allocation. |
| `opacity` | `1.0` | Visual alpha between 0 and 1. |
| `password` | `false` | Mask the editable input text. |
| `pattern` | `""` | Full-match regular expression used by input validation. |
| `placeholder` | `""` | Hint displayed when editable text is empty. |
| `read_only` | `false` | Display text without allowing user edits. |
| `required` | `false` | Reject empty/whitespace-only text during validation. |
| `rotation` | `0.0` | Visual rotation in degrees; it does not rearrange siblings. |
| `scale` | `1.0` | Nonnegative visual scale; it does not change layout allocation. |
| `text` | `""` | Displayed or editable text. |

## Events

Use the constructor callback below or register later with `.on("event", callback)`. Callback state updates precede delivery; ordinary `.set()` does not simulate user interaction.

| Callback | Payload |
| --- | --- |
| `on_input` | Current text, already applied before the callback. |
| `on_submit` | Current input text when Enter is pressed. |

## Methods

### set

```text
set(self, **properties)
```

Validate the supplied state changes before applying them together. Return this component; do not simulate user callbacks or remove existing bindings.

### validate

```text
validate(self)
```

Validate all applicable input text. Return success and update error feedback; Form values/errors contain named fields only.


## Qt signals

Connect through `instance.signal_name.connect(callback)`. Signals provide Qt observation and differ from the constructor's on_event callbacks. Most components inherit `stateChanged`, `motionChanged` and `callbackFailed`.

| Signal | Declaration |
| --- | --- |
| `callbackFailed` | `callbackFailed(QString)` |
| `motionChanged` | `motionChanged()` |
| `stateChanged` | `stateChanged()` |

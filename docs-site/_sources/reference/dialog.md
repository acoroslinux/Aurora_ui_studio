# Dialog

Open a themed modal confirmation or custom-content dialog attached to the host.

**Import:** `from aurora_ui import Dialog`  
**Feature guide:** [Read the guide](../api.md)

## Constructor

```text
Dialog(parent=<implicit parent>, **properties)
```

| Parameter | Notes |
| --- | --- |
| `parent` | Owning component/QObject. Component construction can use the enclosing with context; parent=None explicitly detaches. |
| `properties` | Supported state keys and on_event callbacks; see the default-state/events tables. |

## Usage example

Examples use `import aurora_ui as ui`. Names such as `app`, `layout`, `model` and workflow callbacks are supplied by your application; see the complete runnable recipes for a full program.

```python
dialog = ui.Dialog(parent=app, title="Confirm", message="Continue?",
                   accept_text="Continue", on_accept=continue_workflow)
dialog.open()
```

State properties and callbacks are accepted as keyword arguments. Unknown keys are rejected. Common layout/accessibility properties are described in [core concepts](../concepts.md#logical-dimensions-and-layouts).

Inherits `.get()`, `.set()`, `.on()`, `.bind()`, `.unbind()`, `.focus()`, tree operations and `.native` from [Component](component.md).

## Default state

Defaults below include inherited component state. Values are read from the current implementation when this documentation is built.

| Property | Default | Notes |
| --- | --- | --- |
| `accept_text` | `"Confirm"` | Standard accept-button label; empty text hides the button. |
| `cancel_text` | `"Cancel"` | Standard cancel-button label; empty text hides the button. |
| `gap` | `12` | Spacing between children in logical pixels. |
| `message` | `""` | Dialog message text. |
| `modal` | `true` | Block interaction with the owning window while open. |
| `offset_x` | `0.0` | Visual horizontal translation; it does not change layout allocation. |
| `offset_y` | `0.0` | Visual vertical translation; it does not change layout allocation. |
| `opacity` | `1.0` | Visual alpha between 0 and 1. |
| `opened` | `false` | Whether the window/dialog is open. |
| `padding` | `0` | Inner padding in logical pixels. |
| `rotation` | `0.0` | Visual rotation in degrees; it does not rearrange siblings. |
| `scale` | `1.0` | Nonnegative visual scale; it does not change layout allocation. |
| `title` | `""` | Window, page, panel or chart title. |
| `width` | `460` | Preferred width in Qt logical pixels. |

## Events

Use the constructor callback below or register later with `.on("event", callback)`. Callback state updates precede delivery; ordinary `.set()` does not simulate user interaction.

| Callback | Payload |
| --- | --- |
| `on_accept` | No arguments for Dialog; file paths, folder path or color for picker dialogs. |
| `on_close` | No arguments. The host/dialog/panel closed through its documented interaction path. |
| `on_reject` | No arguments. The dialog was rejected. |

## Methods

### close

```text
close(self)
```

See the linked feature guide for this operation's contract.

### open

```text
open(self)
```

See the linked feature guide for this operation's contract.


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

# ColorDialog

Choose a color using a Qt dialog or optional system-native integration.

**Import:** `from aurora_ui import ColorDialog`  
**Feature guide:** [Read the guide](../api.md)

## Constructor

```text
ColorDialog(parent=<implicit parent>, **properties)
```

| Parameter | Notes |
| --- | --- |
| `parent` | Owning component/QObject. Component construction can use the enclosing with context; parent=None explicitly detaches. |
| `properties` | Supported state keys and on_event callbacks; see the default-state/events tables. |

## Usage example

Examples use `import aurora_ui as ui`. Names such as `app`, `layout`, `model` and workflow callbacks are supplied by your application; see the complete runnable recipes for a full program.

```python
picker = ui.ColorDialog(parent=app, color="#8b7cf8",
                        on_accept=lambda color: app.set(accent=color))
picker.open()
```

State properties and callbacks are accepted as keyword arguments. Unknown keys are rejected. Common layout/accessibility properties are described in [core concepts](../concepts.md#logical-dimensions-and-layouts).

Inherits `.get()`, `.set()`, `.on()`, `.bind()`, `.unbind()`, `.focus()`, tree operations and `.native` from [Component](component.md).

## Default state

Defaults below include inherited component state. Values are read from the current implementation when this documentation is built.

| Property | Default | Notes |
| --- | --- | --- |
| `color` | `"#8b7cf8"` | Explicit Qt color, or an empty value for automatic theme styling where supported. |
| `filters` | `["All files (*)"]` | Picker name filters, for example ['Images (*.png)']. |
| `folder` | `""` | Initial/chosen local directory path for a picker. |
| `mode` | `"open"` | File picker mode: open, open_many or save. |
| `native` | `false` | Opt into system-native picker behavior and platform-controlled language. |
| `offset_x` | `0.0` | Visual horizontal translation; it does not change layout allocation. |
| `offset_y` | `0.0` | Visual vertical translation; it does not change layout allocation. |
| `opacity` | `1.0` | Visual alpha between 0 and 1. |
| `opened` | `false` | Whether the window/dialog is open. |
| `rotation` | `0.0` | Visual rotation in degrees; it does not rearrange siblings. |
| `scale` | `1.0` | Nonnegative visual scale; it does not change layout allocation. |
| `selected_files` | `[]` | Picker results as local path strings. |
| `title` | `"Choose color"` | Window, page, panel or chart title. |

## Events

Use the constructor callback below or register later with `.on("event", callback)`. Callback state updates precede delivery; ordinary `.set()` does not simulate user interaction.

| Callback | Payload |
| --- | --- |
| `on_accept` | No arguments for Dialog; file paths, folder path or color for picker dialogs. |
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
| `folderUrl(self)` | See the linked feature guide for this operation's contract. |

## Qt signals

Connect through `instance.signal_name.connect(callback)`. Signals provide Qt observation and differ from the constructor's on_event callbacks. Most components inherit `stateChanged`, `motionChanged` and `callbackFailed`.

| Signal | Declaration |
| --- | --- |
| `callbackFailed` | `callbackFailed(QString)` |
| `motionChanged` | `motionChanged()` |
| `stateChanged` | `stateChanged()` |

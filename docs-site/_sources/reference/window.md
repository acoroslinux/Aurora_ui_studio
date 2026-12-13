# Window

Manage a secondary application window with preserved content, geometry and close guards.

**Import:** `from aurora_ui import Window`  
**Feature guide:** [Read the guide](../data-windows.md)

## Constructor

```text
Window(parent=<implicit parent>, **properties)
```

| Parameter | Notes |
| --- | --- |
| `parent` | Owning component/QObject. Component construction can use the enclosing with context; parent=None explicitly detaches. |
| `properties` | Supported state keys and on_event callbacks; see the default-state/events tables. |

## Usage example

Examples use `import aurora_ui as ui`. Names such as `app`, `layout`, `model` and workflow callbacks are supplied by your application; see the complete runnable recipes for a full program.

```python
window = ui.Window(parent=app, name="inspector", title="Inspector")
with window:
    with ui.Column(fill_width=True, fill_height=True):
        ui.Text("Details")
window.open()
```

State properties and callbacks are accepted as keyword arguments. Unknown keys are rejected. Common layout/accessibility properties are described in [core concepts](../concepts.md#logical-dimensions-and-layouts).

Inherits `.get()`, `.set()`, `.on()`, `.bind()`, `.unbind()`, `.focus()`, tree operations and `.native` from [Component](component.md).

## Default state

Defaults below include inherited component state. Values are read from the current implementation when this documentation is built.

| Property | Default | Notes |
| --- | --- | --- |
| `close_pending` | `false` | Library-managed closing status; setting it does not accept a request. |
| `height` | `520` | Preferred height in Qt logical pixels. |
| `min_height` | `260` | Minimum height requested from the layout. |
| `min_width` | `360` | Minimum width requested from the layout. |
| `offset_x` | `0.0` | Visual horizontal translation; it does not change layout allocation. |
| `offset_y` | `0.0` | Visual vertical translation; it does not change layout allocation. |
| `opacity` | `1.0` | Visual alpha between 0 and 1. |
| `opened` | `false` | Whether the window/dialog is open. |
| `rotation` | `0.0` | Visual rotation in degrees; it does not rearrange siblings. |
| `scale` | `1.0` | Nonnegative visual scale; it does not change layout allocation. |
| `title` | `"Aurora"` | Window, page, panel or chart title. |
| `width` | `740` | Preferred width in Qt logical pixels. |

## Events

Use the constructor callback below or register later with `.on("event", callback)`. Callback state updates precede delivery; ordinary `.set()` does not simulate user interaction.

| Callback | Payload |
| --- | --- |
| `on_close` | No arguments. The host/dialog/panel closed through its documented interaction path. |
| `on_close_request` | A CloseRequest for App/Window; a Page for Tabs. The application decides how to proceed. |

## Methods

### build

```text
build(self)
```

See the linked feature guide for this operation's contract.

### cancel_close

```text
cancel_close(self)
```

See the linked feature guide for this operation's contract.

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

### remove

```text
remove(self)
```

Remove this subtree; native resources are released after the callback returns.


## Qt integration and renderer hooks

These Aurora-defined members support Qt model protocols, QML delivery or lower-level integration. Prefer the high-level operations above for ordinary application code. Their presence does not mean a native interaction should be simulated by calling them.

| Member | Notes |
| --- | --- |
| `requestClose(self)` | See the linked feature guide for this operation's contract. |
| `windowClosed(self)` | See the linked feature guide for this operation's contract. |

## Qt signals

Connect through `instance.signal_name.connect(callback)`. Signals provide Qt observation and differ from the constructor's on_event callbacks. Most components inherit `stateChanged`, `motionChanged` and `callbackFailed`.

| Signal | Declaration |
| --- | --- |
| `callbackFailed` | `callbackFailed(QString)` |
| `motionChanged` | `motionChanged()` |
| `stateChanged` | `stateChanged()` |

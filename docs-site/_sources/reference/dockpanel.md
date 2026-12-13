# DockPanel

Move, detach, hide and reopen workspace content while preserving its native controls.

**Import:** `from aurora_ui import DockPanel`  
**Feature guide:** [Read the guide](../professional.md)

## Constructor

```text
DockPanel(parent=<implicit parent>, **properties)
```

| Parameter | Notes |
| --- | --- |
| `parent` | Owning component/QObject. Component construction can use the enclosing with context; parent=None explicitly detaches. |
| `properties` | Supported state keys and on_event callbacks; see the default-state/events tables. |

## Usage example

Examples use `import aurora_ui as ui`. Names such as `app`, `layout`, `model` and workflow callbacks are supplied by your application; see the complete runnable recipes for a full program.

```python
with ui.DockPanel(parent=workspace, name="inspector", title="Inspector", area="right") as panel:
    ui.Input(placeholder="Notes", accessible_name="Inspector notes")
panel.detach()
panel.dock("left")
```

State properties and callbacks are accepted as keyword arguments. Unknown keys are rejected. Common layout/accessibility properties are described in [core concepts](../concepts.md#logical-dimensions-and-layouts).

Inherits `.get()`, `.set()`, `.on()`, `.bind()`, `.unbind()`, `.focus()`, tree operations and `.native` from [Component](component.md).

## Default state

Defaults below include inherited component state. Values are read from the current implementation when this documentation is built.

| Property | Default | Notes |
| --- | --- | --- |
| `area` | `"left"` | left, center, right, top or bottom dock region. |
| `dock_height` | `180` | Preferred height for a docked panel region. |
| `dock_width` | `230` | Preferred width for a docked panel region. |
| `fill_height` | `true` | Grow vertically into available layout space. |
| `float_x` | `80` | Preferred floating-window X coordinate; placement depends on the platform. |
| `float_y` | `80` | Preferred floating-window Y coordinate; placement depends on the platform. |
| `floating` | `false` | Whether a dock panel's content is detached into a floating window. |
| `floating_height` | `420` | Preferred detached panel window height. |
| `floating_width` | `520` | Preferred detached panel window width. |
| `gap` | `10` | Spacing between children in logical pixels. |
| `offset_x` | `0.0` | Visual horizontal translation; it does not change layout allocation. |
| `offset_y` | `0.0` | Visual vertical translation; it does not change layout allocation. |
| `opacity` | `1.0` | Visual alpha between 0 and 1. |
| `opened` | `true` | Whether the window/dialog is open. |
| `padding` | `12` | Inner padding in logical pixels. |
| `rotation` | `0.0` | Visual rotation in degrees; it does not rearrange siblings. |
| `scale` | `1.0` | Nonnegative visual scale; it does not change layout allocation. |
| `title` | `"Panel"` | Window, page, panel or chart title. |

## Events

Use the constructor callback below or register later with `.on("event", callback)`. Callback state updates precede delivery; ordinary `.set()` does not simulate user interaction.

| Callback | Payload |
| --- | --- |
| `on_close` | No arguments. The host/dialog/panel closed through its documented interaction path. |
| `on_dock` | The destination dock region. |
| `on_float` | None when a panel detaches. |

## Methods

### close

```text
close(self)
```

See the linked feature guide for this operation's contract.

### detach

```text
detach(self)
```

See the linked feature guide for this operation's contract.

### dock

```text
dock(self, area='center')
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
| `dropAt(self, x, y)` | See the linked feature guide for this operation's contract. |

## Qt signals

Connect through `instance.signal_name.connect(callback)`. Signals provide Qt observation and differ from the constructor's on_event callbacks. Most components inherit `stateChanged`, `motionChanged` and `callbackFailed`.

| Signal | Declaration |
| --- | --- |
| `callbackFailed` | `callbackFailed(QString)` |
| `motionChanged` | `motionChanged()` |
| `stateChanged` | `stateChanged()` |

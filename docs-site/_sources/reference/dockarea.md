# DockArea

Arrange DockPanel children in five resizable regions and restore named panel layouts.

**Import:** `from aurora_ui import DockArea`  
**Feature guide:** [Read the guide](../professional.md)

## Constructor

```text
DockArea(parent=<implicit parent>, **properties)
```

| Parameter | Notes |
| --- | --- |
| `parent` | Owning component/QObject. Component construction can use the enclosing with context; parent=None explicitly detaches. |
| `properties` | Supported state keys and on_event callbacks; see the default-state/events tables. |

## Usage example

Examples use `import aurora_ui as ui`. Names such as `app`, `layout`, `model` and workflow callbacks are supplied by your application; see the complete runnable recipes for a full program.

```python
with ui.DockArea(parent=layout, name="workspace", fill_height=True):
    with ui.DockPanel(name="tools", title="Tools", area="left"):
        ui.Text("Tool options")
    with ui.DockPanel(name="editor", title="Editor", area="center"):
        ui.TextArea(fill_height=True)
```

State properties and callbacks are accepted as keyword arguments. Unknown keys are rejected. Common layout/accessibility properties are described in [core concepts](../concepts.md#logical-dimensions-and-layouts).

Inherits `.get()`, `.set()`, `.on()`, `.bind()`, `.unbind()`, `.focus()`, tree operations and `.native` from [Component](component.md).

## Default state

Defaults below include inherited component state. Values are read from the current implementation when this documentation is built.

| Property | Default | Notes |
| --- | --- | --- |
| `fill_height` | `true` | Grow vertically into available layout space. |
| `gap` | `8` | Spacing between children in logical pixels. |
| `offset_x` | `0.0` | Visual horizontal translation; it does not change layout allocation. |
| `offset_y` | `0.0` | Visual vertical translation; it does not change layout allocation. |
| `opacity` | `1.0` | Visual alpha between 0 and 1. |
| `rotation` | `0.0` | Visual rotation in degrees; it does not rearrange siblings. |
| `scale` | `1.0` | Nonnegative visual scale; it does not change layout allocation. |

## Methods

### add

```text
add(self, child, *, index=None)
```

Adopt an unattached component; live layouts mount it on the next UI tick.

### restore_layout

```text
restore_layout(self, layout)
```

See the linked feature guide for this operation's contract.

### save_layout

```text
save_layout(self)
```

See the linked feature guide for this operation's contract.


## Qt signals

Connect through `instance.signal_name.connect(callback)`. Signals provide Qt observation and differ from the constructor's on_event callbacks. Most components inherit `stateChanged`, `motionChanged` and `callbackFailed`.

| Signal | Declaration |
| --- | --- |
| `callbackFailed` | `callbackFailed(QString)` |
| `motionChanged` | `motionChanged()` |
| `stateChanged` | `stateChanged()` |

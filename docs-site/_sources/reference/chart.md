# Chart

Draw line, bar or pie series with point callbacks, keyboard inspection and PNG export.

**Import:** `from aurora_ui import Chart`  
**Feature guide:** [Read the guide](../professional.md)

## Constructor

```text
Chart(parent=<implicit parent>, **properties)
```

| Parameter | Notes |
| --- | --- |
| `parent` | Owning component/QObject. Component construction can use the enclosing with context; parent=None explicitly detaches. |
| `properties` | Supported state keys and on_event callbacks; see the default-state/events tables. |

## Usage example

Examples use `import aurora_ui as ui`. Names such as `app`, `layout`, `model` and workflow callbacks are supplied by your application; see the complete runnable recipes for a full program.

```python
chart = ui.Chart(parent=layout, chart_type="bar", title="Tasks",
                 categories=["Mon", "Tue", "Wed"],
                 series=[{"name": "Completed", "values": [12, 18, 15]}],
                 on_point=lambda point: print(point["category"], point["value"]))
```

State properties and callbacks are accepted as keyword arguments. Unknown keys are rejected. Common layout/accessibility properties are described in [core concepts](../concepts.md#logical-dimensions-and-layouts).

Inherits `.get()`, `.set()`, `.on()`, `.bind()`, `.unbind()`, `.focus()`, tree operations and `.native` from [Component](component.md).

## Default state

Defaults below include inherited component state. Values are read from the current implementation when this documentation is built.

| Property | Default | Notes |
| --- | --- | --- |
| `categories` | `[]` | Category labels matching series length. |
| `chart_type` | `"line"` | line, bar or pie. |
| `height` | `280` | Preferred height in Qt logical pixels. |
| `offset_x` | `0.0` | Visual horizontal translation; it does not change layout allocation. |
| `offset_y` | `0.0` | Visual vertical translation; it does not change layout allocation. |
| `opacity` | `1.0` | Visual alpha between 0 and 1. |
| `point_index` | `-1` | Keyboard-inspected chart point index; -1 means none. |
| `point_series` | `0` | Keyboard-inspected chart series index. |
| `rotation` | `0.0` | Visual rotation in degrees; it does not rearrange siblings. |
| `scale` | `1.0` | Nonnegative visual scale; it does not change layout allocation. |
| `series` | `[]` | Named numeric series; see the chart contract. |
| `show_legend` | `true` | Display chart series/category legend when space permits. |
| `title` | `""` | Window, page, panel or chart title. |

## Events

Use the constructor callback below or register later with `.on("event", callback)`. Callback state updates precede delivery; ordinary `.set()` does not simulate user interaction.

| Callback | Payload |
| --- | --- |
| `on_hover` | Point dictionary, or None on leaving the chart. |
| `on_point` | Point dictionary containing series, index, name, category and value. |

## Methods

### describe

```text
describe(self)
```

See the linked feature guide for this operation's contract.

### export_png

```text
export_png(self, path, *, width=1000, height=560, theme=None)
```

See the linked feature guide for this operation's contract.

### point

```text
point(self, series, index)
```

Return a chart point context containing series, index, name, category and value.


## Qt integration and renderer hooks

These Aurora-defined members support Qt model protocols, QML delivery or lower-level integration. Prefer the high-level operations above for ordinary application code. Their presence does not mean a native interaction should be simulated by calling them.

| Member | Notes |
| --- | --- |
| `activatePoint(self, series, index)` | See the linked feature guide for this operation's contract. |
| `activateSelectedPoint(self)` | See the linked feature guide for this operation's contract. |
| `movePoint(self, step)` | See the linked feature guide for this operation's contract. |

## Qt signals

Connect through `instance.signal_name.connect(callback)`. Signals provide Qt observation and differ from the constructor's on_event callbacks. Most components inherit `stateChanged`, `motionChanged` and `callbackFailed`.

| Signal | Declaration |
| --- | --- |
| `callbackFailed` | `callbackFailed(QString)` |
| `motionChanged` | `motionChanged()` |
| `stateChanged` | `stateChanged()` |

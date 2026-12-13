# Table

Display/edit a simple in-memory list of equal-width columns with source-row indices.

**Import:** `from aurora_ui import Table`  
**Feature guide:** [Read the guide](../data-windows.md)

## Constructor

```text
Table(parent=<implicit parent>, **properties)
```

| Parameter | Notes |
| --- | --- |
| `parent` | Owning component/QObject. Component construction can use the enclosing with context; parent=None explicitly detaches. |
| `properties` | Supported state keys and on_event callbacks; see the default-state/events tables. |

## Usage example

Examples use `import aurora_ui as ui`. Names such as `app`, `layout`, `model` and workflow callbacks are supplied by your application; see the complete runnable recipes for a full program.

```python
ui.Table(parent=layout, columns=["Name", "Count"],
         rows=[["Alpha", 3], ["Beta", 7]], editable=True)
```

State properties and callbacks are accepted as keyword arguments. Unknown keys are rejected. Common layout/accessibility properties are described in [core concepts](../concepts.md#logical-dimensions-and-layouts).

Inherits `.get()`, `.set()`, `.on()`, `.bind()`, `.unbind()`, `.focus()`, tree operations and `.native` from [Component](component.md).

## Default state

Defaults below include inherited component state. Values are read from the current implementation when this documentation is built.

| Property | Default | Notes |
| --- | --- | --- |
| `columns` | `[]` | Grid column count, or Table column labels depending on the component. |
| `descending` | `false` | Reverse the selected sort order. |
| `editable` | `false` | Permit model-approved user edits. |
| `filter_text` | `""` | Case-insensitive search over the current local data/view. |
| `height` | `260` | Preferred height in Qt logical pixels. |
| `index` | `-1` | Zero-based selection index; -1 means no selection where supported. |
| `offset_x` | `0.0` | Visual horizontal translation; it does not change layout allocation. |
| `offset_y` | `0.0` | Visual vertical translation; it does not change layout allocation. |
| `opacity` | `1.0` | Visual alpha between 0 and 1. |
| `rotation` | `0.0` | Visual rotation in degrees; it does not rearrange siblings. |
| `rows` | `[]` | Source rows; use model mutation methods for Qt-backed models. |
| `scale` | `1.0` | Nonnegative visual scale; it does not change layout allocation. |
| `sort_column` | `-1` | Logical source column to sort; -1 means unsorted. |
| `sortable` | `true` | Allow interactive header sorting; programmatic sorting remains available. |

## Events

Use the constructor callback below or register later with `.on("event", callback)`. Callback state updates precede delivery; ordinary `.set()` does not simulate user interaction.

| Callback | Payload |
| --- | --- |
| `on_edit` | Dictionary containing accepted source row, column and value. |
| `on_select` | Selected zero-based index, or -1 for no selection where supported. |

## Methods

### edit

```text
edit(self, row, column, value)
```

Request a source-coordinate cell edit. DataTable requires editable=True and returns whether the model accepted it.

### export_csv

```text
export_csv(self, path, *, filtered=False)
```

Write headers and rows as UTF-8 CSV; filtered=True exports the current view.

### filter

```text
filter(self, text)
```

Apply case-insensitive local text filtering. Paged sources are filtered over loaded records only.

### load_csv

```text
load_csv(self, path)
```

Load a CSV with a header; cells are strings. Invalid data leaves state intact.

### set

```text
set(self, **properties)
```

Validate the supplied state changes before applying them together. Return this component; do not simulate user callbacks or remove existing bindings.

### sort

```text
sort(self, column, *, descending=False)
```

Sort by original source-column index. The source data order/record coordinates remain independent of visual order.


## Readable properties

Read these as Python attributes rather than through `.get()`. Component state keys in the earlier table still use `.get("key")`.

| Attribute | Notes |
| --- | --- |
| `view` | Qt-observable property. |

## Qt integration and renderer hooks

These Aurora-defined members support Qt model protocols, QML delivery or lower-level integration. Prefer the high-level operations above for ordinary application code. Their presence does not mean a native interaction should be simulated by calling them.

| Member | Notes |
| --- | --- |
| `sortColumn(self, column)` | See the linked feature guide for this operation's contract. |

## Qt signals

Connect through `instance.signal_name.connect(callback)`. Signals provide Qt observation and differ from the constructor's on_event callbacks. Most components inherit `stateChanged`, `motionChanged` and `callbackFailed`.

| Signal | Declaration |
| --- | --- |
| `callbackFailed` | `callbackFailed(QString)` |
| `motionChanged` | `motionChanged()` |
| `stateChanged` | `stateChanged()` |
| `viewChanged` | `viewChanged()` |

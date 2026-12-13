# DataTable

Display a Qt source model with virtualized cells, filtering, sorting and logical column layout.

**Import:** `from aurora_ui import DataTable`  
**Feature guide:** [Read the guide](../data-windows.md)

## Constructor

```text
DataTable(*, model, **properties)
```

| Parameter | Notes |
| --- | --- |
| `model` | A compatible Qt source model; retain it for the view's lifetime. |
| `properties` | Supported state keys and on_event callbacks; see the default-state/events tables. |

## Usage example

Examples use `import aurora_ui as ui`. Names such as `app`, `layout`, `model` and workflow callbacks are supplied by your application; see the complete runnable recipes for a full program.

```python
table = ui.DataTable(parent=layout, model=model, editable=True, fill_height=True)
table.sort(1, descending=True)
table.filter("keyboard")
```

State properties and callbacks are accepted as keyword arguments. Unknown keys are rejected. Common layout/accessibility properties are described in [core concepts](../concepts.md#logical-dimensions-and-layouts).

Inherits `.get()`, `.set()`, `.on()`, `.bind()`, `.unbind()`, `.focus()`, tree operations and `.native` from [Component](component.md).

## Default state

Defaults below include inherited component state. Values are read from the current implementation when this documentation is built.

| Property | Default | Notes |
| --- | --- | --- |
| `column_cells` | `[]` | One Cell configuration per source column, or [] for text defaults. |
| `column_filters` | `[]` | Validated conditions using logical source-column indices. |
| `column_order` | `[]` | Complete logical-column permutation; [] means original order. |
| `column_widths` | `[]` | Preferred widths indexed by original model column. |
| `descending` | `false` | Reverse the selected sort order. |
| `editable` | `false` | Permit model-approved user edits. |
| `error` | `""` | Current validation error message, also exposed to accessibility. |
| `filter_mode` | `"all"` | Combine column conditions with all or any. |
| `filter_text` | `""` | Case-insensitive search over the current local data/view. |
| `height` | `340` | Preferred height in Qt logical pixels. |
| `hidden_columns` | `[]` | Logical source-column indices excluded from display. |
| `index` | `-1` | Zero-based selection index; -1 means no selection where supported. |
| `movable_columns` | `true` | Allow native header reordering. |
| `multiple` | `false` | Enable multiple source-row selection. |
| `offset_x` | `0.0` | Visual horizontal translation; it does not change layout allocation. |
| `offset_y` | `0.0` | Visual vertical translation; it does not change layout allocation. |
| `opacity` | `1.0` | Visual alpha between 0 and 1. |
| `rotation` | `0.0` | Visual rotation in degrees; it does not rearrange siblings. |
| `scale` | `1.0` | Nonnegative visual scale; it does not change layout allocation. |
| `selected_rows` | `[]` | Selected source-model row positions. |
| `sort_column` | `-1` | Logical source column to sort; -1 means unsorted. |

## Events

Use the constructor callback below or register later with `.on("event", callback)`. Callback state updates precede delivery; ordinary `.set()` does not simulate user interaction.

| Callback | Payload |
| --- | --- |
| `on_cell_action` | Dictionary with source row, column, value and row_data. |
| `on_column_move` | Dictionary containing complete order and visible_columns after a native move. |
| `on_edit` | Dictionary containing accepted source row, column and value. |
| `on_select` | Selected zero-based index, or -1 for no selection where supported. |
| `on_selection` | Selected source-row indices for DataTable; see the model guide. |

## Methods

### activate_cell

```text
activate_cell(self, row, column)
```

See the linked feature guide for this operation's contract.

### clear_filters

```text
clear_filters(self)
```

Clear column conditions and global local-search text.

### column_width

```text
column_width(self, column)
```

See the linked feature guide for this operation's contract.

### edit

```text
edit(self, row, column, value)
```

Request a source-coordinate cell edit. DataTable requires editable=True and returns whether the model accepted it.

### export_csv

```text
export_csv(self, path, *, filtered=False, visible_only=False)
```

See the linked feature guide for this operation's contract.

### fetch_more

```text
fetch_more(self)
```

See the linked feature guide for this operation's contract.

### filter

```text
filter(self, text)
```

Apply case-insensitive local text filtering. Paged sources are filtered over loaded records only.

### hide_column

```text
hide_column(self, column)
```

See the linked feature guide for this operation's contract.

### load_more

```text
load_more(self)
```

Request/resume the next page when possible. Return its Future or None if a request is current or data is complete.

### move_column

```text
move_column(self, column, position)
```

See the linked feature guide for this operation's contract.

### resize_column

```text
resize_column(self, column, width)
```

See the linked feature guide for this operation's contract.

### select_rows

```text
select_rows(self, rows)
```

Select visible source-row indices; multiple selection requires multiple=True.

### set

```text
set(self, **properties)
```

Validate the supplied state changes before applying them together. Return this component; do not simulate user callbacks or remove existing bindings.

### set_column_cell

```text
set_column_cell(self, column, config)
```

See the linked feature guide for this operation's contract.

### set_filters

```text
set_filters(self, rules, *, mode='all')
```

Validate and replace column conditions using original model indices and all/any combination.

### show_column

```text
show_column(self, column)
```

See the linked feature guide for this operation's contract.

### sort

```text
sort(self, column, *, descending=False)
```

Sort by original source-column index. The source data order/record coordinates remain independent of visual order.


## Readable properties

Read these as Python attributes rather than through `.get()`. Component state keys in the earlier table still use `.get("key")`.

| Attribute | Notes |
| --- | --- |
| `column_order` | See the feature guide for this attribute's semantics. |
| `load_status` | Qt-observable property. |
| `qt_model` | Qt-observable property. |
| `qt_selection` | Qt-observable property. |
| `visible_columns` | See the feature guide for this attribute's semantics. |

## Qt integration and renderer hooks

These Aurora-defined members support Qt model protocols, QML delivery or lower-level integration. Prefer the high-level operations above for ordinary application code. Their presence does not mean a native interaction should be simulated by calling them.

| Member | Notes |
| --- | --- |
| `activateCell(self, row, column)` | See the linked feature guide for this operation's contract. |
| `applyColumnLayout(self)` | See the linked feature guide for this operation's contract. |
| `canEdit(self, row, column)` | See the linked feature guide for this operation's contract. |
| `cellImageSource(self, value)` | See the linked feature guide for this operation's contract. |
| `columnLabel(self, column)` | See the linked feature guide for this operation's contract. |
| `editProxy(self, row, column, value)` | See the linked feature guide for this operation's contract. |
| `nativeColumnMoved(self, logical, visual)` | See the linked feature guide for this operation's contract. |
| `sortColumn(self, column)` | See the linked feature guide for this operation's contract. |
| `visualToLogical(self, visual)` | See the linked feature guide for this operation's contract. |

## Qt signals

Connect through `instance.signal_name.connect(callback)`. Signals provide Qt observation and differ from the constructor's on_event callbacks. Most components inherit `stateChanged`, `motionChanged` and `callbackFailed`.

| Signal | Declaration |
| --- | --- |
| `callbackFailed` | `callbackFailed(QString)` |
| `columnLayoutChanged` | `columnLayoutChanged()` |
| `loadStatusChanged` | `loadStatusChanged()` |
| `motionChanged` | `motionChanged()` |
| `stateChanged` | `stateChanged()` |

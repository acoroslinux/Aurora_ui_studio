# TableModel

Store typed scalar rows in a Qt model with validation, incremental changes and optional undo.

**Import:** `from aurora_ui import TableModel`  
**Feature guide:** [Read the guide](../data-windows.md)

## Constructor

```text
TableModel(columns, rows=(), *, types=None, validators=None, undo_stack=None, parent=None)
```

| Parameter | Notes |
| --- | --- |
| `columns` | Column labels; a complete row has one scalar per label. |
| `rows` | Initial materialized rows; validation completes before mutation. |
| `types` | One conversion type per column: str, int, float, bool or None. |
| `validators` | Mapping from logical column index to a callback returning an error message or None. |
| `undo_stack` | Optional UndoStack recording validated TableModel edits. |
| `parent` | Owning component/QObject. Component construction can use the enclosing with context; parent=None explicitly detaches. |

## Usage example

Examples use `import aurora_ui as ui`. Names such as `app`, `layout`, `model` and workflow callbacks are supplied by your application; see the complete runnable recipes for a full program.

```python
model = ui.TableModel(["Name", "Stock"], [["Keyboard", 12]],
                      types=[str, int], parent=app,
                      validators={1: lambda value: "Negative stock" if value < 0 else None})
model.append_rows([["Monitor", 4]])
```


## Methods

### append_rows

```text
append_rows(self, rows)
```

Validate and append complete rows with Qt notifications. PagedTableModel rejects direct mutation.

### export_csv

```text
export_csv(self, path)
```

See the linked feature guide for this operation's contract.

### load_csv

```text
load_csv(self, path)
```

See the linked feature guide for this operation's contract.

### remove_rows

```text
remove_rows(self, row, count=1)
```

Remove a contiguous source-row range and clear positional edit history. PagedTableModel rejects direct mutation.

### row

```text
row(self, index)
```

Return a defensive copy of one source row; preserve a separate business ID when identity must survive reloads.

### set_rows

```text
set_rows(self, rows)
```

Validate all replacement rows before changing the source model and clear positional edit history.


## Readable properties

Read these as Python attributes rather than through `.get()`. Component state keys in the earlier table still use `.get("key")`.

| Attribute | Notes |
| --- | --- |
| `rows` | See the feature guide for this attribute's semantics. |

## Qt integration and renderer hooks

These Aurora-defined members support Qt model protocols, QML delivery or lower-level integration. Prefer the high-level operations above for ordinary application code. Their presence does not mean a native interaction should be simulated by calling them.

| Member | Notes |
| --- | --- |
| `columnCount(self, parent=QModelIndex())` | See the linked feature guide for this operation's contract. |
| `data(self, index, role=<ItemDataRole.DisplayRole: 0>)` | See the linked feature guide for this operation's contract. |
| `flags(self, index)` | See the linked feature guide for this operation's contract. |
| `headerData(self, section, orientation, role=<ItemDataRole.DisplayRole: 0>)` | See the linked feature guide for this operation's contract. |
| `roleNames(self)` | See the linked feature guide for this operation's contract. |
| `rowCount(self, parent=QModelIndex())` | See the linked feature guide for this operation's contract. |
| `setData(self, index, value, role=<ItemDataRole.EditRole: 2>)` | See the linked feature guide for this operation's contract. |

## Qt signals

Connect through `instance.signal_name.connect(callback)`. Signals provide Qt observation and differ from the constructor's on_event callbacks. Most components inherit `stateChanged`, `motionChanged` and `callbackFailed`.

| Signal | Declaration |
| --- | --- |
| `edited` | `edited(int,int,PyObject)` |
| `validationFailed` | `validationFailed(QString)` |

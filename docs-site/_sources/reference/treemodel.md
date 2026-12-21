# TreeModel

Store and mutate a single-column hierarchy of ID/text/children nodes using Qt notifications.

**Import:** `from aurora_ui import TreeModel`  
**Feature guide:** [Read the guide](../data-windows.md)

## Constructor

```text
TreeModel(nodes=(), *, columns=None, types=None, validators=None, parent=None)
```

| Parameter | Notes |
| --- | --- |
| `nodes` | Tree dictionaries containing stable id, text and optional children/data fields. |
| `columns` | Column labels; a complete row has one scalar per label. |
| `types` | One conversion type per column: str, int, float, bool or None. |
| `validators` | Mapping from logical column index to a callback returning an error message or None. |
| `parent` | Owning component/QObject. Component construction can use the enclosing with context; parent=None explicitly detaches. |

## Usage example

Examples use `import aurora_ui as ui`. Names such as `app`, `layout`, `model` and workflow callbacks are supplied by your application; see the complete runnable recipes for a full program.

```python
model = ui.TreeModel([{"id": "root", "text": "Projects"}], parent=app)
model.append({"id": "p42", "text": "Project 42"}, parent_id="root")
model.rename("p42", "Desktop toolkit")
```


## Methods

### append

```text
append(self, node, *, parent_id=None)
```

See the linked feature guide for this operation's contract.

### index_for_id

```text
index_for_id(self, key)
```

See the linked feature guide for this operation's contract.

### node

```text
node(self, key)
```

See the linked feature guide for this operation's contract.

### remove

```text
remove(self, key)
```

See the linked feature guide for this operation's contract.

### rename

```text
rename(self, key, text)
```

See the linked feature guide for this operation's contract.

### set_nodes

```text
set_nodes(self, nodes)
```

See the linked feature guide for this operation's contract.


## Readable properties

Read these as Python attributes rather than through `.get()`. Component state keys in the earlier table still use `.get("key")`.

| Attribute | Notes |
| --- | --- |
| `columns` | See the feature guide for this attribute's semantics. |
| `types` | See the feature guide for this attribute's semantics. |

## Qt integration and renderer hooks

These Aurora-defined members support Qt model protocols, QML delivery or lower-level integration. Prefer the high-level operations above for ordinary application code. Their presence does not mean a native interaction should be simulated by calling them.

| Member | Notes |
| --- | --- |
| `columnCount(self, parent=QModelIndex())` | See the linked feature guide for this operation's contract. |
| `data(self, index, role=<ItemDataRole.DisplayRole: 0>)` | See the linked feature guide for this operation's contract. |
| `flags(self, index)` | See the linked feature guide for this operation's contract. |
| `headerData(self, section, orientation, role=<ItemDataRole.DisplayRole: 0>)` | See the linked feature guide for this operation's contract. |
| `index(self, row, column=0, parent=QModelIndex())` | See the linked feature guide for this operation's contract. |
| `parent(self, index)` | See the linked feature guide for this operation's contract. |
| `roleNames(self)` | See the linked feature guide for this operation's contract. |
| `rowCount(self, parent=QModelIndex())` | See the linked feature guide for this operation's contract. |
| `setData(self, index, value, role=<ItemDataRole.EditRole: 2>)` | See the linked feature guide for this operation's contract. |

## Qt signals

Connect through `instance.signal_name.connect(callback)`. Signals provide Qt observation and differ from the constructor's on_event callbacks. Most components inherit `stateChanged`, `motionChanged` and `callbackFailed`.

| Signal | Declaration |
| --- | --- |
| `validationFailed` | `validationFailed(QString)` |

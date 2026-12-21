# PagedTableModel

Load read-only source batches in workers using an application-supplied provider.

**Import:** `from aurora_ui import PagedTableModel`  
**Feature guide:** [Read the guide](../paging.md)

## Constructor

```text
PagedTableModel(columns, loader, *, app, page_size=100, query=None, total=None, auto_fetch=True, max_pages=None, types=None, validators=None)
```

| Parameter | Notes |
| --- | --- |
| `columns` | Column labels; a complete row has one scalar per label. |
| `loader` | Callable receiving a PageRequest on a worker and returning rows or PageResult. |
| `app` | Owning App used to execute and deliver background page requests. |
| `page_size` | Requested batch size from 1 to 10,000. |
| `query` | Finite JSON query parameters copied before passing them to a provider. |
| `total` | Known full-query count, or None when unknown. |
| `auto_fetch` | Whether views may trigger automatic page loading. |
| `max_pages` | See the linked feature guide and constructor signature. |
| `types` | One conversion type per column: str, int, float, bool or None. |
| `validators` | Mapping from logical column index to a callback returning an error message or None. |

## Usage example

Examples use `import aurora_ui as ui`. Names such as `app`, `layout`, `model` and workflow callbacks are supplied by your application; see the complete runnable recipes for a full program.

```python
def load_page(request):
    rows, total = repository.page(request.offset, request.limit, request.query)
    return ui.PageResult(rows, total=total)

model = ui.PagedTableModel(["ID", "Name"], load_page, app=app, page_size=100)
ui.DataTable(parent=layout, model=model, fill_height=True)
```


## Methods

### append_rows

```text
append_rows(self, rows)
```

Validate and append complete rows with Qt notifications. PagedTableModel rejects direct mutation.

### cancel

```text
cancel(self)
```

Cancel or invalidate the pending operation according to the type's lifecycle; running worker effects are not forcibly interrupted.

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

### load_more

```text
load_more(self)
```

Request/resume the next page when possible. Return its Future or None if a request is current or data is complete.

### reload

```text
reload(self, *, query=None, total=None)
```

Reload the type's source: paged models invalidate pending delivery and restart the query; Settings rereads its file atomically.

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
| `query` | See the feature guide for this attribute's semantics. |
| `rows` | See the feature guide for this attribute's semantics. |
| `status` | Qt-observable property. |

## Qt integration and renderer hooks

These Aurora-defined members support Qt model protocols, QML delivery or lower-level integration. Prefer the high-level operations above for ordinary application code. Their presence does not mean a native interaction should be simulated by calling them.

| Member | Notes |
| --- | --- |
| `canFetchMore(self, parent=QModelIndex())` | See the linked feature guide for this operation's contract. |
| `columnCount(self, parent=QModelIndex())` | See the linked feature guide for this operation's contract. |
| `data(self, index, role=<ItemDataRole.DisplayRole: 0>)` | See the linked feature guide for this operation's contract. |
| `fetchMore(self, parent=QModelIndex())` | See the linked feature guide for this operation's contract. |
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
| `loadFailed` | `loadFailed(QString)` |
| `pageLoaded` | `pageLoaded(int,int)` |
| `statusChanged` | `statusChanged()` |
| `validationFailed` | `validationFailed(QString)` |

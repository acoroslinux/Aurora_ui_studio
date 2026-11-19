# Paged tables and background loading

Available since experimental version 0.8. Examples use `import aurora_ui as ui`.

## A data provider

```python
app = ui.App(title="Catalog")

def load_page(request):
    # Runs on a worker thread.
    start = request.offset
    end = min(10_000, start + request.limit)
    return ui.PageResult([[i, f"Product {i}"] for i in range(start, end)], total=10_000)

model = ui.PagedTableModel(
    ["ID", "Product"], load_page, app=app, page_size=100, types=[int, str],
)
with app:
    with ui.Column(padding=24, fill_height=True):
        ui.DataTable(model=model, fill_height=True)
app.run()
```

`PagedTableModel` is a read-only Qt model receiving batches. `DataTable` requests the first page when visible and more near the end of loaded rows. Delegates remain virtualized. Accepted pages append with incremental notifications, preserving earlier row indices.

Providers can query a database, file or API. Return materialized Python data; do not access Qt controls/models in the worker. `App.run_task()` runs the work, and results are validated/applied on the UI thread.

## Requests and results

| `PageRequest` field | Meaning |
| --- | --- |
| `offset` | Zero-based number of rows already accepted for this query |
| `limit` | Maximum rows to return |
| `query` | Independent copy of JSON query parameters |

Source ordering must remain stable between pages. The provider defines query semantics; the model does not interpret them.

Return a list/tuple of rows or `PageResult(rows, total=None, has_more=None)`:

- Each row has one cell per column; types and validators follow `TableModel`.
- `total` is the whole query's count, or `None` if unknown.
- `has_more` can explicitly indicate further pages.
- With known total, loading ends when that total is reached.
- Without either field, a short page ends loading; a full page permits another request. An exact multiple may require a final empty page.
- Empty pages cannot advertise more results. Total and `has_more` must be consistent.

Invalid pages are rejected atomically. Previous rows remain, an error is published and explicit retry is required.

## Configuration and status

`PagedTableModel(columns, loader, *, app, page_size=100, query=None, total=None, auto_fetch=True, types=None, validators=None)` belongs to its App. Page size ranges from 1 to 10,000; total is `None` or a nonnegative integer below `2**31`.

`model.status` returns a fresh dictionary:

| Key | Value |
| --- | --- |
| `paged` | `True` |
| `loading` | A current request is awaiting delivery |
| `paused` | Loading was paused with `cancel()` |
| `loaded` | In-memory row count |
| `total` | Known total or `None` |
| `has_more` | Further pages may exist |
| `error` | Last error message or empty text |
| `auto_fetch` | Whether views may request automatically |

Qt signals are `statusChanged()`, `pageLoaded(offset, count)` and `loadFailed(message)`.

```python
model.statusChanged.connect(lambda: print(model.status))
```

`DataTable.load_status` exposes this state. The table supplies count, loading/error messages and **Load more**, **Resume** or **Try again** controls.

## Load, pause and retry

```python
future = model.load_more()
model.cancel()
model.load_more()  # Resume or retry
```

`load_more()` returns the accepted request's Future, or `None` when one is already current or loading is complete. Only one logical request is current per model. Count/offset advance after valid results only.

`cancel()` invalidates pending delivery and pauses automatic loading while retaining rows. Running work finishes by itself and its obsolete result is ignored. Resuming uses the same offset. Failures also suspend automatic requests, preventing retry loops.

With `auto_fetch=False`, explicit calls and the table button still work. Qt `canFetchMore()`/`fetchMore()` are implemented for other views.

## Source-side search and ordering

```python
model.reload(query={"search": "keyboard", "order": "name_desc"})
```

`reload()` validates parameters, invalidates the previous request, clears data/selection and starts from the first page. Omitting query retains current parameters. Total becomes unknown unless supplied; `total=0` completes without invoking the provider.

Queries are copied before crossing threads; obsolete responses are ignored. Use finite JSON values. `model.query` returns a copy.

The provider must apply global search/order **before** selecting a page. DataTable header sorting and column/global filters affect loaded rows only. A local filter may trigger additional automatic requests to fill the viewport. Pass global criteria through `reload(query=...)`.

## Sharing and lifecycle

Multiple tables share loading/data while keeping independent local proxies and selections. Removing a view does not delete the model. App disposal suppresses late results and releases Qt objects; running workers are not forcibly interrupted.

This model does not write back to the source. `setData()` rejects edits; append/remove/set rows and CSV import are unsupported. Use `TableModel` for editable local data, or update the external source in application code and reload.

`rows`, `row()` and CSV export include loaded records only, without implicitly downloading the full query. Accepted pages stay in memory until reload; there is no eviction cache or cursor-based pagination.

## Try it

```bash
/usr/bin/python3 examples/paging.py
/usr/bin/python3 examples/showcase.py
```

Open **Open paged data** from Data, Resources or `Ctrl+K`. The example simulates 20,000 records, source search, ID ordering, pause and a recoverable failure.

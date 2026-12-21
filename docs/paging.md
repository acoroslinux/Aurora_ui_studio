# Paged tables and background loading

Examples use `import aurora_ui as ui`.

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

`PagedTableModel` is a read-only Qt model receiving batches. `DataTable` requests the first page when visible and more near the end of loaded rows. Delegates remain virtualized. Accepted pages append with incremental notifications, preserving earlier row indices while those rows remain retained.

Providers can query a database, file or API. Return materialized Python data; do not access Qt controls/models in the worker. `App.run_task()` runs the work, and results are validated/applied on the UI thread.

## Requests and results

| `PageRequest` field | Meaning |
| --- | --- |
| `offset` | Zero-based number of rows already accepted for this query |
| `limit` | Maximum rows to return |
| `query` | Independent copy of JSON query parameters |
| `cursor` | Provider cursor for this page, or `None` for the first page |

Source ordering must remain stable between pages. The provider defines query semantics; the model does not interpret them.

Return a list/tuple of rows or `PageResult(rows, total=None, has_more=None, next_cursor=None)`:

- Each row has one cell per column; types and validators follow `TableModel`.
- `total` is the whole query's count, or `None` if unknown.
- `has_more` can explicitly indicate further pages.
- With known total, loading ends when that total is reached.
- Without either field, a short page ends loading; a full page permits another request. An exact multiple may require a final empty page.
- Empty pages cannot advertise more results. Total and `has_more` must be consistent.
- `next_cursor` is a finite JSON value supplied by the provider for the next request. Supplying it enables cursor paging; the next `PageRequest.cursor` contains that value.
- In cursor mode, `has_more` defaults to whether `next_cursor` is present. A page with more results must provide a new cursor, and repeated cursors are rejected to prevent loops. The terminal page omits `next_cursor`.
- Cursor values are opaque to Aurora and copied as JSON data. Keep the provider's ordering stable and bind each cursor to the active query; `reload()` clears the cursor chain.

Invalid pages are rejected atomically. Previous rows remain, an error is published and explicit retry is required.

## Configuration and status

`PagedTableModel(columns, loader, *, app, page_size=100, query=None, total=None, auto_fetch=True, max_pages=None, types=None, validators=None)` belongs to its App. Page size ranges from 1 to 10,000; total is `None` or a nonnegative integer below `2**31`. `max_pages` is `None` (retain all accepted rows) or an integer from 1 to 10,000.

`model.status` returns a fresh dictionary:

| Key | Value |
| --- | --- |
| `paged` | `True` |
| `loading` | A current request is awaiting delivery |
| `paused` | Loading was paused with `cancel()` |
| `loaded` | Total rows accepted for the current query, including rows later evicted |
| `retained` | Rows currently available in the model |
| `total` | Known total or `None` |
| `has_more` | Further pages may exist |
| `cursor_paged` | The provider has selected cursor pagination |
| `error` | Last error message or empty text |
| `auto_fetch` | Whether views may request automatically |
| `max_pages` | Retained page limit, or `None` when unbounded |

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

`rows`, `row()` and CSV export include only retained records, without implicitly downloading the full query. By default, accepted pages stay in memory until reload. Set `max_pages` to bound memory use; when the limit is reached, the oldest rows are removed as new pages arrive. In that mode, model row indices and selections refer only to the retained window and can shift as old pages are evicted. `PageRequest.offset`, `status["loaded"]`, and `pageLoaded` continue to count all rows accepted for the current query, so offset and cursor providers continue from the source position instead of re-fetching evicted rows.

```python
model = ui.PagedTableModel(
    ["ID", "Name"], load_page, app=app, page_size=200, max_pages=5,
)
```

This example retains at most 1,000 rows while the provider can continue through a larger result set. `reload()` clears both the retained window and the accepted-row count.

## Cursor-based providers

Use a cursor when the data source exposes a continuation token or when large, changing datasets make offset scans inefficient. Aurora passes the token back without interpreting it:

```python
def load_products(request):
    response = api.list_products(
        limit=request.limit,
        after=request.cursor,
        search=request.query.get("search", ""),
    )
    return ui.PageResult(
        rows=[[item.id, item.name] for item in response.items],
        next_cursor=response.next_cursor,
    )
```

For the final response, return `next_cursor=None`. You may also set `has_more` explicitly; when it is `True`, a non-`None`, non-repeating `next_cursor` is required. `offset` remains available as the count of accepted rows for progress signals and logging. Use `reload(query=...)` to restart a cursor chain after changing search or ordering.

## Try it

```bash
/usr/bin/python3 examples/paging.py
/usr/bin/python3 examples/showcase.py
```

Open **Open paged data** from Data, Resources or `Ctrl+K`. The example simulates 20,000 records, source search, ID ordering, pause and a recoverable failure.

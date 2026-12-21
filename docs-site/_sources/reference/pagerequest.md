# PageRequest

Describe a provider request using offset, limit and a defensive JSON query copy.

**Import:** `from aurora_ui import PageRequest`  
**Feature guide:** [Read the guide](../paging.md)

## Constructor

```text
PageRequest(offset: int, limit: int, query: dict, cursor: object = None) -> None
```

| Parameter | Notes |
| --- | --- |
| `offset` | Zero-based accepted-row offset for a page request. |
| `limit` | Maximum number of retained history entries; must be a positive integer. |
| `query` | Finite JSON query parameters copied before passing them to a provider. |
| `cursor` | See the linked feature guide and constructor signature. |

## Usage example

Examples use `import aurora_ui as ui`. Names such as `app`, `layout`, `model` and workflow callbacks are supplied by your application; see the complete runnable recipes for a full program.

```python
def load_page(request):
    return repository.page(offset=request.offset, limit=request.limit,
                           query=request.query)
```


## Fields

`offset`: accepted source-row count; `limit`: maximum requested batch size; `query`: copied JSON query parameters. Requests are provider input; do not mutate UI from the worker.

# PageResult

Return materialized rows with optional total count and explicit has_more information.

**Import:** `from aurora_ui import PageResult`  
**Feature guide:** [Read the guide](../paging.md)

## Constructor

```text
PageResult(rows: list | tuple, total: int | None = None, has_more: bool | None = None, next_cursor: object = None) -> None
```

| Parameter | Notes |
| --- | --- |
| `rows` | Initial materialized rows; validation completes before mutation. |
| `total` | Known full-query count, or None when unknown. |
| `has_more` | Explicit continuation flag, or None to infer from total/batch size. |
| `next_cursor` | See the linked feature guide and constructor signature. |

## Usage example

Examples use `import aurora_ui as ui`. Names such as `app`, `layout`, `model` and workflow callbacks are supplied by your application; see the complete runnable recipes for a full program.

```python
return_value = ui.PageResult([[1, "Alpha"], [2, "Beta"]], total=2, has_more=False)
```


## Fields

`rows`: materialized row sequences; `total`: full-query count or None; `has_more`: explicit continuation flag or None. Empty pages cannot advertise more data. See the paging guide for consistency rules.

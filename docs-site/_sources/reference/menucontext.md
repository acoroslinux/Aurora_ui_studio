# MenuContext

Carry the source component and captured data for a context-menu invocation.

**Import:** `from aurora_ui import MenuContext`  
**Feature guide:** [Read the guide](../context-menus.md)

## Constructor

```text
MenuContext(source: aurora_ui.core.Component | None, data: object, x: float, y: float, keyboard: bool) -> None
```

| Parameter | Notes |
| --- | --- |
| `source` | Qt-supported image URL; file URI recommended for local images. |
| `data` | See the linked feature guide and constructor signature. |
| `x` | See the linked feature guide and constructor signature. |
| `y` | See the linked feature guide and constructor signature. |
| `keyboard` | See the linked feature guide and constructor signature. |

## Usage example

Examples use `import aurora_ui as ui`. Names such as `app`, `layout`, `model` and workflow callbacks are supplied by your application; see the complete runnable recipes for a full program.

```python
# ContextMenu.context describes the invocation source and captured data.
context = context_menu.context
if context is not None:
    print(context.source, context.data)
```


# Parallel

Play several animation plans concurrently.

**Import:** `from aurora_ui import Parallel`  
**Feature guide:** [Read the guide](../motion.md)

## Constructor

```text
Parallel(*steps)
```

| Parameter | Notes |
| --- | --- |
| `steps` | Animation plans composed sequentially or in parallel. |

## Usage example

Examples use `import aurora_ui as ui`. Names such as `app`, `layout`, `model` and workflow callbacks are supplied by your application; see the complete runnable recipes for a full program.

```python
handle = ui.Parallel(ui.Tween(left, opacity=1.0),
                     ui.Tween(right, offset_x=0)).play()
```


## Methods

### play

```text
play(self, *, on_finished=None)
```

See the linked feature guide for this operation's contract.


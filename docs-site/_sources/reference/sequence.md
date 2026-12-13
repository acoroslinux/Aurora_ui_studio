# Sequence

Play several animation plans one after another.

**Import:** `from aurora_ui import Sequence`  
**Feature guide:** [Read the guide](../motion.md)

## Constructor

```text
Sequence(*steps)
```

| Parameter | Notes |
| --- | --- |
| `steps` | Animation plans composed sequentially or in parallel. |

## Usage example

Examples use `import aurora_ui as ui`. Names such as `app`, `layout`, `model` and workflow callbacks are supplied by your application; see the complete runnable recipes for a full program.

```python
plan = ui.Sequence(ui.Tween(card, duration=150, opacity=0.4),
                   ui.Tween(card, duration=150, opacity=1.0))
handle = plan.play()
```


## Methods

### play

```text
play(self, *, on_finished=None)
```

See the linked feature guide for this operation's contract.


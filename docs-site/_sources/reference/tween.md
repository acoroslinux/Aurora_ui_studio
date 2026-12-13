# Tween

Describe an animation of numeric/color component properties with duration and easing.

**Import:** `from aurora_ui import Tween`  
**Feature guide:** [Read the guide](../motion.md)

## Constructor

```text
Tween(component, *, duration=250, easing='out_cubic', **targets)
```

| Parameter | Notes |
| --- | --- |
| `component` | Mounted component whose animatable properties the plan targets. |
| `duration` | Nonnegative animation time in milliseconds. |
| `easing` | Supported easing name; see the motion guide. |
| `targets` | Property-name/numeric-target pairs for the tween. |

## Usage example

Examples use `import aurora_ui as ui`. Names such as `app`, `layout`, `model` and workflow callbacks are supplied by your application; see the complete runnable recipes for a full program.

```python
plan = ui.Tween(card, duration=250, opacity=1.0, offset_y=0)
handle = plan.play()
```


## Methods

### play

```text
play(self, *, on_finished=None)
```

See the linked feature guide for this operation's contract.


## Readable properties

Read these as Python attributes rather than through `.get()`. Component state keys in the earlier table still use `.get("key")`.

| Attribute | Notes |
| --- | --- |
| `targets` | See the feature guide for this attribute's semantics. |

# Animation

Control a running animation handle through pause, resume, cancellation and status.

**Import:** `from aurora_ui import Animation`  
**Feature guide:** [Read the guide](../motion.md)

## Constructor

```text
Animation(plan, *, on_finished=None)
```

| Parameter | Notes |
| --- | --- |
| `plan` | Tween, Sequence or Parallel animation plan. |
| `on_finished` | Optional zero-argument completion callback. |

## Usage example

Examples use `import aurora_ui as ui`. Names such as `app`, `layout`, `model` and workflow callbacks are supplied by your application; see the complete runnable recipes for a full program.

```python
handle = ui.Tween(card, duration=800, opacity=1.0).play()
handle.pause()
handle.resume()
handle.cancel()
```


## Methods

### cancel

```text
cancel(self)
```

Cancel or invalidate the pending operation according to the type's lifecycle; running worker effects are not forcibly interrupted.

### finish

```text
finish(self)
```

See the linked feature guide for this operation's contract.

### pause

```text
pause(self)
```

See the linked feature guide for this operation's contract.

### resume

```text
resume(self)
```

See the linked feature guide for this operation's contract.

### seek

```text
seek(self, milliseconds)
```

See the linked feature guide for this operation's contract.


## Readable properties

Read these as Python attributes rather than through `.get()`. Component state keys in the earlier table still use `.get("key")`.

| Attribute | Notes |
| --- | --- |
| `current_time` | See the feature guide for this attribute's semantics. |
| `running` | See the feature guide for this attribute's semantics. |
| `status` | See the feature guide for this attribute's semantics. |

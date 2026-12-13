# UndoStack

Record bounded atomic redo/undo commands and create synchronized menu actions.

**Import:** `from aurora_ui import UndoStack`  
**Feature guide:** [Read the guide](../professional.md)

## Constructor

```text
UndoStack(*, limit=100, parent=None)
```

| Parameter | Notes |
| --- | --- |
| `limit` | Maximum number of retained history entries; must be a positive integer. |
| `parent` | Owning component/QObject. Component construction can use the enclosing with context; parent=None explicitly detaches. |

## Usage example

Examples use `import aurora_ui as ui`. Names such as `app`, `layout`, `model` and workflow callbacks are supplied by your application; see the complete runnable recipes for a full program.

```python
history = ui.UndoStack(limit=100, parent=app)
before = title.get("text")
history.execute("Rename", redo=lambda: title.set(text="New title"),
                undo=lambda: title.set(text=before))
history.undo()
```


## Methods

### clear

```text
clear(self)
```

Remove child components, or reset the owning collection according to its feature guide. Removed visuals cannot be reattached.

### create_actions

```text
create_actions(self, parent)
```

See the linked feature guide for this operation's contract.

### execute

```text
execute(self, text, redo, undo)
```

See the linked feature guide for this operation's contract.

### mark_clean

```text
mark_clean(self)
```

Mark the current history cursor as saved without performing any storage operation.

### redo

```text
redo(self)
```

Execute the next atomic command and move history only after successful completion.

### undo

```text
undo(self)
```

Execute the previous atomic command and move history only after successful completion.


## Readable properties

Read these as Python attributes rather than through `.get()`. Component state keys in the earlier table still use `.get("key")`.

| Attribute | Notes |
| --- | --- |
| `can_redo` | See the feature guide for this attribute's semantics. |
| `can_undo` | See the feature guide for this attribute's semantics. |
| `is_clean` | See the feature guide for this attribute's semantics. |
| `redo_text` | See the feature guide for this attribute's semantics. |
| `state` | Qt-observable property. |
| `undo_text` | See the feature guide for this attribute's semantics. |

## Qt signals

Connect through `instance.signal_name.connect(callback)`. Signals provide Qt observation and differ from the constructor's on_event callbacks. Most components inherit `stateChanged`, `motionChanged` and `callbackFailed`.

| Signal | Declaration |
| --- | --- |
| `stateChanged` | `stateChanged()` |

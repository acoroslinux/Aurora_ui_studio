# CommandPalette

Search and execute registered actions by title, category, keywords and description.

**Import:** `from aurora_ui import CommandPalette`  
**Feature guide:** [Read the guide](../commands.md)

## Constructor

```text
CommandPalette(*, actions=None, parent=<implicit parent>, **properties)
```

| Parameter | Notes |
| --- | --- |
| `actions` | Shared Action collection; ContextMenu accepts None separators. See command/context-menu ownership rules. |
| `parent` | Owning component/QObject. Component construction can use the enclosing with context; parent=None explicitly detaches. |
| `properties` | Supported state keys and on_event callbacks; see the default-state/events tables. |

## Usage example

Examples use `import aurora_ui as ui`. Names such as `app`, `layout`, `model` and workflow callbacks are supplied by your application; see the complete runnable recipes for a full program.

```python
palette = ui.CommandPalette(parent=app)
# With no explicit collection, the palette discovers host-window actions.
palette.open()
```

State properties and callbacks are accepted as keyword arguments. Unknown keys are rejected. Common layout/accessibility properties are described in [core concepts](../concepts.md#logical-dimensions-and-layouts).

Inherits `.get()`, `.set()`, `.on()`, `.bind()`, `.unbind()`, `.focus()`, tree operations and `.native` from [Component](component.md).

## Default state

Defaults below include inherited component state. Values are read from the current implementation when this documentation is built.

| Property | Default | Notes |
| --- | --- | --- |
| `index` | `-1` | Zero-based selection index; -1 means no selection where supported. |
| `offset_x` | `0.0` | Visual horizontal translation; it does not change layout allocation. |
| `offset_y` | `0.0` | Visual vertical translation; it does not change layout allocation. |
| `opacity` | `1.0` | Visual alpha between 0 and 1. |
| `opened` | `false` | Whether the window/dialog is open. |
| `placeholder` | `"Search commands…"` | Hint displayed when editable text is empty. |
| `query` | `""` | Command-palette search text; paged provider queries use their separate constructor/reload API. |
| `rotation` | `0.0` | Visual rotation in degrees; it does not rearrange siblings. |
| `scale` | `1.0` | Nonnegative visual scale; it does not change layout allocation. |
| `shortcut` | `"Ctrl+K"` | Qt key sequence; avoid duplicate shortcuts in a host. |
| `title` | `"Commands"` | Window, page, panel or chart title. |
| `width` | `620` | Preferred width in Qt logical pixels. |

## Methods

### activate

```text
activate(self, index)
```

See the linked feature guide for this operation's contract.

### close

```text
close(self)
```

See the linked feature guide for this operation's contract.

### move

```text
move(self, step)
```

See the linked feature guide for this operation's contract.

### open

```text
open(self)
```

See the linked feature guide for this operation's contract.

### search

```text
search(self, text)
```

See the linked feature guide for this operation's contract.

### set

```text
set(self, **properties)
```

Validate the supplied state changes before applying them together. Return this component; do not simulate user callbacks or remove existing bindings.

### set_actions

```text
set_actions(self, actions)
```

Replace the explicit collection; Actions may also be detached.


## Readable properties

Read these as Python attributes rather than through `.get()`. Component state keys in the earlier table still use `.get("key")`.

| Attribute | Notes |
| --- | --- |
| `results` | Qt-observable property. |

## Qt signals

Connect through `instance.signal_name.connect(callback)`. Signals provide Qt observation and differ from the constructor's on_event callbacks. Most components inherit `stateChanged`, `motionChanged` and `callbackFailed`.

| Signal | Declaration |
| --- | --- |
| `callbackFailed` | `callbackFailed(QString)` |
| `motionChanged` | `motionChanged()` |
| `resultsChanged` | `resultsChanged()` |
| `stateChanged` | `stateChanged()` |

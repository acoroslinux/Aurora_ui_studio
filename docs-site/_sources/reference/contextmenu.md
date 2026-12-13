# ContextMenu

Present a shared action collection against a source snapshot and optional prepared data.

**Import:** `from aurora_ui import ContextMenu`  
**Feature guide:** [Read the guide](../context-menus.md)

## Constructor

```text
ContextMenu(*, actions=(), parent=<implicit parent>, **properties)
```

| Parameter | Notes |
| --- | --- |
| `actions` | Shared Action collection; ContextMenu accepts None separators. See command/context-menu ownership rules. |
| `parent` | Owning component/QObject. Component construction can use the enclosing with context; parent=None explicitly detaches. |
| `properties` | Supported state keys and on_event callbacks; see the default-state/events tables. |

## Usage example

Examples use `import aurora_ui as ui`. Names such as `app`, `layout`, `model` and workflow callbacks are supplied by your application; see the complete runnable recipes for a full program.

```python
copy_action = ui.Action("Copy", parent=app, on_trigger=copy_selection)
menu = ui.ContextMenu(parent=app, actions=[copy_action])
ui.MenuButton("Actions", parent=layout, menu=menu)
```

State properties and callbacks are accepted as keyword arguments. Unknown keys are rejected. Common layout/accessibility properties are described in [core concepts](../concepts.md#logical-dimensions-and-layouts).

Inherits `.get()`, `.set()`, `.on()`, `.bind()`, `.unbind()`, `.focus()`, tree operations and `.native` from [Component](component.md).

## Default state

Defaults below include inherited component state. Values are read from the current implementation when this documentation is built.

| Property | Default | Notes |
| --- | --- | --- |
| `offset_x` | `0.0` | Visual horizontal translation; it does not change layout allocation. |
| `offset_y` | `0.0` | Visual vertical translation; it does not change layout allocation. |
| `opacity` | `1.0` | Visual alpha between 0 and 1. |
| `opened` | `false` | Whether the window/dialog is open. |
| `rotation` | `0.0` | Visual rotation in degrees; it does not rearrange siblings. |
| `scale` | `1.0` | Nonnegative visual scale; it does not change layout allocation. |
| `width` | `280` | Preferred width in Qt logical pixels. |

## Events

Use the constructor callback below or register later with `.on("event", callback)`. Callback state updates precede delivery; ordinary `.set()` does not simulate user interaction.

| Callback | Payload |
| --- | --- |
| `on_close` | No arguments. The host/dialog/panel closed through its documented interaction path. |
| `on_open` | MenuContext used to prepare actions/data before opening; see the context-menu guide. |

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

### open_for

```text
open_for(self, source, x=0, y=0, *, keyboard=False)
```

See the linked feature guide for this operation's contract.

### popup

```text
popup(self, x=0, y=0, *, data=None, keyboard=False)
```

See the linked feature guide for this operation's contract.

### set_actions

```text
set_actions(self, actions)
```

See the linked feature guide for this operation's contract.


## Readable properties

Read these as Python attributes rather than through `.get()`. Component state keys in the earlier table still use `.get("key")`.

| Attribute | Notes |
| --- | --- |
| `context` | See the feature guide for this attribute's semantics. |
| `entries` | Qt-observable property. |

## Qt integration and renderer hooks

These Aurora-defined members support Qt model protocols, QML delivery or lower-level integration. Prefer the high-level operations above for ordinary application code. Their presence does not mean a native interaction should be simulated by calling them.

| Member | Notes |
| --- | --- |
| `popupClosed(self)` | See the linked feature guide for this operation's contract. |

## Qt signals

Connect through `instance.signal_name.connect(callback)`. Signals provide Qt observation and differ from the constructor's on_event callbacks. Most components inherit `stateChanged`, `motionChanged` and `callbackFailed`.

| Signal | Declaration |
| --- | --- |
| `callbackFailed` | `callbackFailed(QString)` |
| `entriesChanged` | `entriesChanged()` |
| `motionChanged` | `motionChanged()` |
| `stateChanged` | `stateChanged()` |

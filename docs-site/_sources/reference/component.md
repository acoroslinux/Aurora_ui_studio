# Component

Base class for live component state, callbacks, bindings and tree ownership.

**Import:** `from aurora_ui import Component`  
**Feature guide:** [Read the guide](../concepts.md)

## Constructor

```text
Component(parent=<implicit parent>, **properties)
```

| Parameter | Notes |
| --- | --- |
| `parent` | Owning component/QObject. Component construction can use the enclosing with context; parent=None explicitly detaches. |
| `properties` | Supported state keys and on_event callbacks; see the default-state/events tables. |

## Usage example

Examples use `import aurora_ui as ui`. Names such as `app`, `layout`, `model` and workflow callbacks are supplied by your application; see the complete runnable recipes for a full program.

```python
label = ui.Text(parent=layout, text="Ready")
label.set(text="Updated")
print(label.get("text"))
```

State properties and callbacks are accepted as keyword arguments. Unknown keys are rejected. Common layout/accessibility properties are described in [core concepts](../concepts.md#logical-dimensions-and-layouts).

## Default state

Defaults below include inherited component state. Values are read from the current implementation when this documentation is built.

| Property | Default | Notes |
| --- | --- | --- |
| `offset_x` | `0.0` | Visual horizontal translation; it does not change layout allocation. |
| `offset_y` | `0.0` | Visual vertical translation; it does not change layout allocation. |
| `opacity` | `1.0` | Visual alpha between 0 and 1. |
| `rotation` | `0.0` | Visual rotation in degrees; it does not rearrange siblings. |
| `scale` | `1.0` | Nonnegative visual scale; it does not change layout allocation. |

## Methods

### add

```text
add(self, child, *, index=None)
```

Adopt an unattached component; live layouts mount it on the next UI tick.

### animate

```text
animate(self, *, duration=250, easing='out_cubic', on_finished=None, **targets)
```

See the linked feature guide for this operation's contract.

### bind

```text
bind(self, name, source, source_property, *, transform=None)
```

One-way live binding from another component's property.

### clear

```text
clear(self)
```

Remove child components, or reset the owning collection according to its feature guide. Removed visuals cannot be reattached.

### emit_event

```text
emit_event(self, event, value=None)
```

See the linked feature guide for this operation's contract.

### focus

```text
focus(self)
```

Focus a mounted, enabled visual control; return whether it received focus.

### get

```text
get(self, name, default=None)
```

Read a state key, returning a defensive copy of mutable values. Use the optional default for absent common properties.

### on

```text
on(self, event, callback)
```

Set/replace an event handler, including after the UI has been built.

### remove

```text
remove(self)
```

Remove this subtree; native resources are released after the callback returns.

### replace

```text
replace(self, replacement)
```

Insert an unattached replacement at this component's position and permanently remove the previous subtree.

### set

```text
set(self, **properties)
```

Validate the supplied state changes before applying them together. Return this component; do not simulate user callbacks or remove existing bindings.

### stop_animations

```text
stop_animations(self, *, finish=False)
```

See the linked feature guide for this operation's contract.

### unbind

```text
unbind(self, name)
```

Remove a property binding while preserving its most recent value.


## Readable properties

Read these as Python attributes rather than through `.get()`. Component state keys in the earlier table still use `.get("key")`.

| Attribute | Notes |
| --- | --- |
| `application` | See the feature guide for this attribute's semantics. |
| `motionActive` | Qt-observable property. |
| `native` | See the feature guide for this attribute's semantics. |
| `state` | Qt-observable property. |

## Qt integration and renderer hooks

These Aurora-defined members support Qt model protocols, QML delivery or lower-level integration. Prefer the high-level operations above for ordinary application code. Their presence does not mean a native interaction should be simulated by calling them.

| Member | Notes |
| --- | --- |
| `dispatch(self, event, value)` | See the linked feature guide for this operation's contract. |
| `iconPaths(self, name)` | See the linked feature guide for this operation's contract. |
| `layoutSize(self, value, vertical)` | See the linked feature guide for this operation's contract. |
| `queueGeometry(self)` | See the linked feature guide for this operation's contract. |
| `walk(self)` | See the linked feature guide for this operation's contract. |

## Qt signals

Connect through `instance.signal_name.connect(callback)`. Signals provide Qt observation and differ from the constructor's on_event callbacks. Most components inherit `stateChanged`, `motionChanged` and `callbackFailed`.

| Signal | Declaration |
| --- | --- |
| `callbackFailed` | `callbackFailed(QString)` |
| `motionChanged` | `motionChanged()` |
| `stateChanged` | `stateChanged()` |

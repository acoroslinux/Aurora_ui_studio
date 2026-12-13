# Router

Navigate between lazy Python page factories with route parameters, history and optional caching.

**Import:** `from aurora_ui import Router`  
**Feature guide:** [Read the guide](../composition.md)

## Constructor

```text
Router(*, initial='/', **properties)
```

| Parameter | Notes |
| --- | --- |
| `initial` | Initial Router path, or None to start without an active route. |
| `properties` | Supported state keys and on_event callbacks; see the default-state/events tables. |

## Usage example

Examples use `import aurora_ui as ui`. Names such as `app`, `layout`, `model` and workflow callbacks are supplied by your application; see the complete runnable recipes for a full program.

```python
router = ui.Router(parent=layout, initial="/")

@router.route("/")
def home(params):
    ui.Text("Home")
    ui.Button("Details", on_click=lambda: router.go("/details/42"))

@router.route("/details/:id")
def details(params):
    ui.Text(f"Record {params['id']}")
```

State properties and callbacks are accepted as keyword arguments. Unknown keys are rejected. Common layout/accessibility properties are described in [core concepts](../concepts.md#logical-dimensions-and-layouts).

Inherits `.get()`, `.set()`, `.on()`, `.bind()`, `.unbind()`, `.focus()`, tree operations and `.native` from [Component](component.md).

## Default state

Defaults below include inherited component state. Values are read from the current implementation when this documentation is built.

| Property | Default | Notes |
| --- | --- | --- |
| `can_back` | `false` | Router-managed status indicating available backward history. |
| `can_forward` | `false` | Router-managed status indicating available forward history. |
| `gap` | `12` | Spacing between children in logical pixels. |
| `offset_x` | `0.0` | Visual horizontal translation; it does not change layout allocation. |
| `offset_y` | `0.0` | Visual vertical translation; it does not change layout allocation. |
| `opacity` | `1.0` | Visual alpha between 0 and 1. |
| `padding` | `0` | Inner padding in logical pixels. |
| `params` | `{}` | Router-managed JSON parameters for the active route. |
| `path` | `""` | Router-managed active route path, or the component's documented path value. |
| `rotation` | `0.0` | Visual rotation in degrees; it does not rearrange siblings. |
| `scale` | `1.0` | Nonnegative visual scale; it does not change layout allocation. |
| `transition` | `"none"` | Router transition mode; see the motion guide for supported options. |
| `transition_duration` | `180` | Router transition time in milliseconds. |

## Events

Use the constructor callback below or register later with `.on("event", callback)`. Callback state updates precede delivery; ordinary `.set()` does not simulate user interaction.

| Callback | Payload |
| --- | --- |
| `on_navigate` | Dictionary containing path and params after successful navigation. |

## Methods

### back

```text
back(self)
```

Navigate backward through Router history when available.

### clear_cache

```text
clear_cache(self)
```

Release inactive cached views; history remains and can recreate them.

### forward

```text
forward(self)
```

Navigate forward through Router history when available.

### go

```text
go(self, path, *, replace=False, **params)
```

Resolve a Router path/parameters, activate its page and update navigation history after successful construction.

### route

```text
route(self, path, *, cache=True)
```

Register a lazy page factory; use as a decorator and receive a copied parameter dictionary.


## Readable properties

Read these as Python attributes rather than through `.get()`. Component state keys in the earlier table still use `.get("key")`.

| Attribute | Notes |
| --- | --- |
| `current` | See the feature guide for this attribute's semantics. |
| `history` | See the feature guide for this attribute's semantics. |

## Qt signals

Connect through `instance.signal_name.connect(callback)`. Signals provide Qt observation and differ from the constructor's on_event callbacks. Most components inherit `stateChanged`, `motionChanged` and `callbackFailed`.

| Signal | Declaration |
| --- | --- |
| `callbackFailed` | `callbackFailed(QString)` |
| `motionChanged` | `motionChanged()` |
| `stateChanged` | `stateChanged()` |

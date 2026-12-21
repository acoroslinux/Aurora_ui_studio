# Tree

Display and select a hierarchy backed by TreeModel, with stable node IDs.

**Import:** `from aurora_ui import Tree`  
**Feature guide:** [Read the guide](../data-windows.md)

## Constructor

```text
Tree(*, nodes=None, model=None, columns=None, types=None, validators=None, **properties)
```

| Parameter | Notes |
| --- | --- |
| `nodes` | Tree dictionaries containing stable id, text and optional children/data fields. |
| `model` | A compatible Qt source model; retain it for the view's lifetime. |
| `columns` | Column labels; a complete row has one scalar per label. |
| `types` | One conversion type per column: str, int, float, bool or None. |
| `validators` | Mapping from logical column index to a callback returning an error message or None. |
| `properties` | Supported state keys and on_event callbacks; see the default-state/events tables. |

## Usage example

Examples use `import aurora_ui as ui`. Names such as `app`, `layout`, `model` and workflow callbacks are supplied by your application; see the complete runnable recipes for a full program.

```python
model = ui.TreeModel([{"id": "root", "text": "Projects", "children": [
    {"id": "p42", "text": "Project 42"}]}], parent=app)
ui.Tree(parent=layout, model=model, on_select=lambda node: show_record(node["id"]) if node else None)
```

State properties and callbacks are accepted as keyword arguments. Unknown keys are rejected. Common layout/accessibility properties are described in [core concepts](../concepts.md#logical-dimensions-and-layouts).

Inherits `.get()`, `.set()`, `.on()`, `.bind()`, `.unbind()`, `.focus()`, tree operations and `.native` from [Component](component.md).

## Default state

Defaults below include inherited component state. Values are read from the current implementation when this documentation is built.

| Property | Default | Notes |
| --- | --- | --- |
| `editable` | `false` | Permit model-approved user edits. |
| `error` | `""` | Current validation error message, also exposed to accessibility. |
| `height` | `320` | Preferred height in Qt logical pixels. |
| `offset_x` | `0.0` | Visual horizontal translation; it does not change layout allocation. |
| `offset_y` | `0.0` | Visual vertical translation; it does not change layout allocation. |
| `opacity` | `1.0` | Visual alpha between 0 and 1. |
| `rotation` | `0.0` | Visual rotation in degrees; it does not rearrange siblings. |
| `scale` | `1.0` | Nonnegative visual scale; it does not change layout allocation. |
| `selected_id` | `""` | Selected stable tree node ID, with the documented empty/no-selection value. |

## Events

Use the constructor callback below or register later with `.on("event", callback)`. Callback state updates precede delivery; ordinary `.set()` does not simulate user interaction.

| Callback | Payload |
| --- | --- |
| `on_edit` | The renamed node dictionary containing id, text and data. |
| `on_select` | Dictionary containing id, text and data, or None for no selection. |

## Methods

### collapse

```text
collapse(self, key)
```

See the linked feature guide for this operation's contract.

### collapse_all

```text
collapse_all(self)
```

See the linked feature guide for this operation's contract.

### expand

```text
expand(self, key)
```

See the linked feature guide for this operation's contract.

### expand_all

```text
expand_all(self)
```

See the linked feature guide for this operation's contract.

### select

```text
select(self, key)
```

See the linked feature guide for this operation's contract.


## Readable properties

Read these as Python attributes rather than through `.get()`. Component state keys in the earlier table still use `.get("key")`.

| Attribute | Notes |
| --- | --- |
| `column_count` | Qt-observable property. |
| `column_names` | Qt-observable property. |
| `qt_model` | Qt-observable property. |
| `qt_selection` | Qt-observable property. |

## Qt signals

Connect through `instance.signal_name.connect(callback)`. Signals provide Qt observation and differ from the constructor's on_event callbacks. Most components inherit `stateChanged`, `motionChanged` and `callbackFailed`.

| Signal | Declaration |
| --- | --- |
| `callbackFailed` | `callbackFailed(QString)` |
| `motionChanged` | `motionChanged()` |
| `stateChanged` | `stateChanged()` |

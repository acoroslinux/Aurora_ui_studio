# Component reference

The HTML reference documents every name exported by `aurora_ui`, using the current library for constructor signatures, inherited default state, declared events and callable/property listings.

## How to read a component page

- **Constructor** shows positional and explicit keyword arguments. Most components also accept state properties and `on_event` callbacks through `**properties` or `**kwargs`.
- **Default state** lists inherited state keys and their actual default values. Common layout/accessibility keys may be accepted even when absent from the default map.
- **Events** lists accepted callbacks. Programmatic `.set()` does not simulate those user interactions.
- **Methods and properties** includes public Aurora-defined members. Lower-level Qt/rendering hooks are separated from normal application operations.

All visual components inherit the lifecycle/state operations documented under `Component`. QObject-native methods inherited directly from Qt are outside the generated Aurora member list; consult the matching PySide6 version when using `.native` or custom Qt models.

## Shared conventions

| Convention | Meaning |
| --- | --- |
| `parent` omitted | Use the enclosing component's `with` context |
| `parent=None` | Construct an unattached component |
| `.get(key)` | Read component state, with defensive copies |
| `.set(**changes)` | Validate and update state |
| `.on(event, callback)` | Set/replace a callback |
| `.bind(target_key, source, source_key, transform=...)` | One-way live binding |
| `.native` | Native Qt object after mounting |
| Indices | Zero-based; table callbacks retain source coordinates |
| Dimensions | Qt logical pixels |

## Reference categories

The HTML build expands the categories below into an individual page for every exported name. Use the [practical guide](api.md) for explanations and composed examples, and [core concepts](concepts.md) for common layout/accessibility properties.

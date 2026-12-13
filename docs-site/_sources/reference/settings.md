# Settings

Read, modify and atomically save finite JSON preferences with defensive copies.

**Import:** `from aurora_ui import Settings`  
**Feature guide:** [Read the guide](../settings-toolbars.md)

## Constructor

```text
Settings(path, *, defaults=None)
```

| Parameter | Notes |
| --- | --- |
| `path` | Preferences file path, or the route/path value documented for this type. |
| `defaults` | Initial JSON preference values merged with valid saved values. |

## Usage example

Examples use `import aurora_ui as ui`. Names such as `app`, `layout`, `model` and workflow callbacks are supplied by your application; see the complete runnable recipes for a full program.

```python
settings = ui.Settings("config/preferences.json", defaults={"updates": True})
settings.set("updates", False).save()
app.use_settings(settings)
```


## Methods

### get

```text
get(self, key, default=None)
```

Read a state key, returning a defensive copy of mutable values. Use the optional default for absent common properties.

### reload

```text
reload(self)
```

Reload the type's source: paged models invalidate pending delivery and restart the query; Settings rereads its file atomically.

### remove

```text
remove(self, key)
```

See the linked feature guide for this operation's contract.

### save

```text
save(self)
```

See the linked feature guide for this operation's contract.

### set

```text
set(self, key, value)
```

Validate the supplied state changes before applying them together. Return this component; do not simulate user callbacks or remove existing bindings.

### update

```text
update(self, values)
```

See the linked feature guide for this operation's contract.


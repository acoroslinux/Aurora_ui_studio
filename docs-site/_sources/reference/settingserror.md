# SettingsError

Report invalid preference data, incompatible snapshots or an unsupported settings format.

**Import:** `from aurora_ui import SettingsError`  
**Feature guide:** [Read the guide](../settings-toolbars.md)

## Construction

This exception/type uses the inherited Python/Qt construction contract.

## Usage example

Examples use `import aurora_ui as ui`. Names such as `app`, `layout`, `model` and workflow callbacks are supplied by your application; see the complete runnable recipes for a full program.

```python
try:
    settings = ui.Settings("config/preferences.json")
except ui.SettingsError as error:
    report_invalid_preferences(error)
```


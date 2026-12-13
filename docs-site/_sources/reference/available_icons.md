# available_icons

Return the available built-in icon names for Icon and icon-bearing buttons.

**Import:** `from aurora_ui import available_icons`  
**Feature guide:** [Read the guide](../settings-toolbars.md)

## Constructor

```text
available_icons()
```

## Usage example

Examples use `import aurora_ui as ui`. Names such as `app`, `layout`, `model` and workflow callbacks are supplied by your application; see the complete runnable recipes for a full program.

```python
print(ui.available_icons())
ui.IconButton("save", parent=layout, label="Save", on_click=save_document)
```

## Usage

```python
import aurora_ui as ui
print(ui.available_icons())
```

Available names:

`back`, `briefcase`, `check`, `close`, `code`, `file`, `folder`, `forward`, `gamepad`, `globe`, `image`, `minus`, `package`, `play`, `plus`, `refresh`, `save`, `search`, `settings`, `window`, `wrench`.

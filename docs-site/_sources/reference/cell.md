# Cell

Create JSON presentation configurations for text, checkbox, selector, progress, image or button cells.

**Import:** `from aurora_ui import Cell`  
**Feature guide:** [Read the guide](../professional.md)

## Constructor

```text
Cell()
```

## Usage example

Examples use `import aurora_ui as ui`. Names such as `app`, `layout`, `model` and workflow callbacks are supplied by your application; see the complete runnable recipes for a full program.

```python
cells = [ui.Cell.text(), ui.Cell.checkbox(), ui.Cell.select(["Draft", "Ready"])]
ui.DataTable(parent=layout, model=model, editable=True, column_cells=cells)
```


## Methods

### button

```text
button(text='Open')
```

See the linked feature guide for this operation's contract.

### checkbox

```text
checkbox()
```

See the linked feature guide for this operation's contract.

### image

```text
image()
```

See the linked feature guide for this operation's contract.

### progress

```text
progress(minimum=0, maximum=100)
```

See the linked feature guide for this operation's contract.

### select

```text
select(items)
```

See the linked feature guide for this operation's contract.

### text

```text
text()
```

See the linked feature guide for this operation's contract.


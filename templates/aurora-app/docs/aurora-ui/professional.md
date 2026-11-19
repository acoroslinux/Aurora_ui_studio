# Advanced tables, charts, docks and history

Available since experimental version **0.13**, with an English interface since 0.14. Examples use `import aurora_ui as ui`.

```bash
/usr/bin/python3 examples/workbench.py
```

The workbench combines these features and is also available through **View → Professional workbench…**, Resources and Ctrl+K. Direct execution saves layout to `artifacts/workbench-settings.json`; records, filters and history remain session-only.

## Specialized cells

`column_cells` configures each original model column. `[]` uses text everywhere; a nonempty list needs exactly one entry per column.

```python
history = ui.UndoStack(parent=app)
model = ui.TableModel(
    ["Product", "Active", "Status", "Progress", "Image", "Action"],
    [["Monitor", True, "Ready", 75, "/path/product.png", "product-42"]],
    types=[str, bool, str, int, str, str], undo_stack=history, parent=app,
)
with ui.Column(parent=app, fill_height=True):
    table = ui.DataTable(
        model=model, editable=True, fill_height=True,
        column_cells=[ui.Cell.text(), ui.Cell.checkbox(),
            ui.Cell.select(["Ready", "In progress"]), ui.Cell.progress(0, 100),
            ui.Cell.image(), ui.Cell.button("Details")],
        on_cell_action=lambda context: print(context["row_data"]),
    )
```

| Configuration | Behavior |
| --- | --- |
| `Cell.text()` or `{}` | Plain text and standard double-click/keyboard editor |
| `Cell.checkbox()` | Direct boolean editing |
| `Cell.select(items)` | Direct selection from unique string options |
| `Cell.progress(minimum=0, maximum=100)` | Display bar without a native editor |
| `Cell.image()` | Proportional local/Qt-supported URL image |
| `Cell.button(text="Open")` | Button delivering `on_cell_action` |

Configurations are JSON dictionaries, not separate Python widget classes per cell. Equivalent dictionaries can be constructed manually. `set_column_cell(column, config)` updates one logical column at runtime.

Checkbox/select editing respects `editable` and source-model flags. Changes go through TableModel conversion/validation; rejected values are restored. Options constrain selector interaction; add a source validator if the same domain must apply to every model write. Paged models remain read-only.

Button context contains source `row`, `column`, `value` and `row_data`. Sorting, filters, movement and visibility do not change these coordinates. `activate_cell(row, column)` executes the same action programmatically. Disabled tables do not interact.

Image/progress cells display source values; update them through the model or edit API. Progress is visually clamped to its range. Qt reports image-loading failures. Delegates remain virtualized and must not be treated as permanent record identities.

## Column filters

```python
table.set_filters([
    {"column": 1, "operator": "equals", "value": True},
    {"column": 3, "operator": "between", "value": [20, 80]},
], mode="all")
table.filter("monitor")
table.clear_filters()  # Clear conditions and global search
```

`column_filters` and `filter_mode` are normal state properties and can change atomically with `.set()`. Rules use original indices. `all` requires every condition; `any` requires one. Global search remains an additional condition. Empty rule lists exclude no rows in either mode.

| Operator | Value |
| --- | --- |
| `contains`, `starts_with`, `ends_with` | String |
| `equals`, `not_equals` | JSON scalar |
| `in` | Scalar list; an empty list matches nothing |
| `gt`, `gte`, `lt`, `lte` | Finite number |
| `between` | Inclusive `[minimum, maximum]` |
| `date_between` | Inclusive ISO dates such as `["2026-11-01", "2026-11-30"]` |
| `is_empty`, `not_empty` | No value required; empty means `None` or `""` |

Text comparisons ignore case unless a rule sets `case_sensitive=True`. Numeric filters require model numbers and do not coerce strings or booleans. Date filters parse ISO text cells; invalid dates do not match. Invalid rules/ranges are rejected before changing the view.

Filters follow edits and work on hidden columns. `export_csv(..., filtered=True, visible_only=True)` combines them with column layout. On paged sources, local filters affect loaded records only; global server/database criteria belong in the provider via `reload(query=...)`.

## Undo and redo

```python
history = ui.UndoStack(limit=100, parent=app)
model = ui.TableModel(["Stock"], [[12]], types=[int], undo_stack=history, parent=app)
model.setData(model.index(0, 0), 20)
history.undo()  # 12
history.redo()  # 20
with ui.MenuBar(parent=app):
    with ui.Menu("Edit") as menu:
        undo_action, redo_action = history.create_actions(menu)
```

History belongs to the model and supports multiple views. Valid value changes create entries; rejected edits and no-ops do not. Restoring stored scalars bypasses conversion/revalidation. Structural row changes through append/remove/set/import clear associated history to avoid stale positional commands; an empty append does not. A shared stack is cleared as a whole by any associated structural change.

`create_actions()` supplies live titles/availability with Ctrl+Z/Ctrl+Shift+Z. Use one pair per host to avoid duplicate shortcuts. Automatic history covers TableModel edits, rather than all typing in arbitrary application fields.

For other reversible operations:

```python
before = title.get("text")
history.execute("Rename title",
    redo=lambda: title.set(text="New title"),
    undo=lambda: title.set(text=before))
```

`execute()` runs redo before recording. Failure preserves cursor and redo branch; undo/redo move the cursor only after their callback succeeds. Callbacks must be atomic: history cannot reverse partial side effects of failing functions. Reentrant operations are rejected. Do not wrap an edit already using the same history in another execute call.

Read `can_undo`, `can_redo`, `undo_text`, `redo_text`, `is_clean` or Qt `state`; connect `stateChanged` for controls. `mark_clean()` marks without saving, and `clear()` resets everything. The limit drops oldest commands; a new edit after undo drops the forward branch. Use the UI thread and keep command targets alive.

## Charts

```python
chart = ui.Chart(parent=layout, chart_type="bar", title="Stock",
    categories=["Monitor", "Keyboard", "Mouse"],
    series=[{"name": "Available", "values": [12, 30, 24], "color": "#8b7cf8"}],
    fill_height=True, on_point=lambda point: print(point["category"], point["value"]))
chart.set(chart_type="line")
chart.export_png("stock.png", width=1000, height=560)
```

Types are line/bar/pie. Series require `values` and optionally `name`/`color`; lengths match one another and supplied categories. Values are finite numbers with magnitude up to `1e100`. Lines/bars accept negatives; pie uses one nonnegative series. No points or zero pie total displays **No data**.

Lines/bars include axes/grid; legend is optional through `show_legend=False`. Series colors and the App theme are reflected in the drawing. Pie categories get distinct automatic colors. Labels are reduced when space is limited; very long legends are clipped to available space.

`on_point` handles clicks; `on_hover` receives the hovered point or `None` on exit. Payload fields are `series`, `index`, `name`, `category`, `value`. `point(series, index)` queries the same context. Applications decide how to display details/tooltips or selections.

Qt Quick/QPainter drawing requires no Qt Charts module. PNG export uses the same renderer, accepts `theme="dark"`/`"light"` and dimensions from 64 to 8192, and does not create parent directories. Applications connect model updates to `series`, as the workbench does. Axes are categorical; zoom, panning, logarithmic scales and vector export are not implemented.

## Dock panels

```python
with ui.DockArea(parent=layout, name="workspace", fill_height=True) as workspace:
    with ui.DockPanel(name="tools", title="Tools", area="left", dock_width=250):
        ui.Input(placeholder="Search tools…")
    with ui.DockPanel(name="editor", title="Editor", area="center") as editor:
        ui.TextArea(text="Content stays when detached", fill_height=True)
editor.detach()
editor.dock("right")
editor.close()  # Hide, preserving content
editor.open()
snapshot = workspace.save_layout()
workspace.restore_layout(snapshot)
```

DockArea accepts DockPanel children only. Regions are `left`, `center`, `right`, `top`, `bottom`; multiple panels in one region stack vertically. Dividers resize regions. `dock_width`/`dock_height` are preferred dimensions; floating dimensions/position use `floating_width`, `floating_height`, `float_x`, `float_y`.

The title bar supports region selection, detach/dock and hiding. Dragging an internal title to an edge/center chooses a region; dropping outside detaches. Drag the internal floating title back into the workspace to dock; outer decoration moves the window through the window manager. List/button alternatives remain available.

Detaching changes the content's **visual** parent while preserving Python components, native controls, fields and models. Closing a floating window docks it; the internal × hides it. Host closing hides floating panels. Protect unsaved changes with host App/Window guards; panels are not independent close-coordinator participants.

`on_dock` receives the region, `on_float` receives `None`, and `on_close` has no arguments. Programmatic `.set()`/restore do not simulate interaction events. `remove()` permanently removes a panel.

Layout snapshots include named panels, regions, dimensions and visibility. Names must be unique in each workspace. Restore validates the entire layout and ignores unknown names. Named workspaces/host windows integrate with App persistence. Older snapshots without docks remain valid. Restoring floating panel visibility may reopen those windows when the host becomes visible.

This is a five-region workspace without arbitrary nested splits, tabbed dock groups or cross-host transfer. Window positioning depends on the platform, particularly Wayland. Tests cover drop coordinates/native operations; physical dragging and window decorations require graphical-session validation.

## Debian distribution

See [distribution](distribution.md) for building/installing the package with the library, examples, icon and application-menu entry.

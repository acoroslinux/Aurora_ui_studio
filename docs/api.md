# Practical API reference

## Construction and state

Create an `App` with exactly one main content component. A `MenuBar`, actions and dialogs may be siblings directly inside `App`. Declare the main structure before `build()`/`run()`; layouts then support incremental additions, removal and replacement. See [composition and navigation](composition.md).

```python
with app:
    with ui.Column(padding=24, fill_width=True, fill_height=True):
        field = ui.Input(text="Hello", name="message")
        label = ui.Text().bind("text", field, "text", transform=str.upper)
        button = ui.Button("Run")
        button.on("click", lambda: app.notify(field.get("text")))
```

- `.get("text")` returns a defensive copy.
- `.set(text="New text", enabled=True)` validates and applies properties together.
- `.on("click", callback)` sets/replaces a handler, including after building.
- `.bind("text", source, "text", transform=function)` creates a one-way live binding.
- `.unbind("text")` removes the binding and preserves the last value.
- `.native` exposes the Qt object after building; direct use follows the relevant Qt API.

Mutating a returned list does not update the interface. Use `.set()`. Bindings must have valid transformations and avoid cycles. Calling `.set()` does not remove a binding; use `.unbind()` to take permanent control of a property.

## Layouts

Visual components accept `width`, `height`, minimum/maximum dimensions, `fill_width`, `fill_height`, `stretch`, `visible`, `enabled`, `tooltip` and `accessible_name`. Dimensions are preferences in Qt logical units; layouts determine actual sizes.

`Column`, `Row`, `Grid`, `Card`, `Scroll`, `Page` and `Form` support `gap` and `padding`. `Grid` adds `columns` and `min_cell_width`; `Card` adds `radius`. Explicitly enable window filling on the main content.

```python
with ui.Scroll(fill_height=True):
    with ui.Grid(columns=3, min_cell_width=280, gap=16):
        for title in ["One", "Two", "Three"]:
            with ui.Card():
                ui.Text(title, size=20, weight="bold")
```

`columns` is the maximum; `min_cell_width=0` keeps a fixed count. Place vertically growing content in `Scroll` and use `min_height` for usable table/panel dimensions.

```python
with ui.Split(orientation="horizontal", fill_width=True, fill_height=True):
    with ui.Card(width=240, min_width=160):
        ui.ListBox(items=["Projects", "People", "Settings"])
    with ui.Column(fill_width=True):
        ui.Text("Main panel")
```

`Split` also accepts `orientation="vertical"`. Child sizes are initial preferences; users can drag dividers. `Tabs` accepts only `Page` children, including dynamic pages. Tab/list indices start at zero; `-1` means no selection. See [tabs](tabs.md) for identity, reordering and close requests.

## Text, images and feedback

`Text` supports `text`, `size`, `weight` (`normal`, `medium`, `bold`), `color`, `muted` and `wrap`. `TextArea` also supports `wrap` (default `True`) to control multiline line wrapping. Text is plain, without HTML/QML interpretation. For local images, use `Image(source=Path("photo.png").resolve().as_uri())`; remote images need network access.

`Badge` and `Alert` add `tone="info" | "success" | "warning" | "error"`. `Busy(running=True)` shows an animated indicator. `Progress` supports `value`, `minimum`, `maximum` and `indeterminate`.

```python
ui.Badge("Available", tone="success")
ui.Alert("Complete the required fields.", tone="warning")
app.notify("Changes saved.", kind="success", duration=3500)
```

Notifications are in-app. `duration=0` keeps one until dismissed; `app.dismissNotification()` closes it. A new notification replaces the previous one and resets its timer.

## Events

| Component | Callback | Argument |
| --- | --- | --- |
| `Button` | `on_click` | None |
| Checkable `Button`/`Action` | `on_toggle` | Boolean |
| `Action` | `on_trigger` | None |
| `Input`, `TextArea` | `on_input` | Text |
| `Input` | `on_submit` | Text when Enter is pressed |
| `CheckBox`, `Switch` | `on_toggle` | Boolean |
| `Tabs` | `on_close_request` | `Page`; the application decides when to remove it |
| `Select`, `RadioGroup`, `Tabs`, `ListBox` | `on_select` | Zero-based index |
| `Slider`, `SpinBox` | `on_change` | Value |
| `Table` | `on_select` | Source-row index |
| `Table` | `on_edit` | Dictionary with `row`, `column`, `value` |
| `App`, `Window` | `on_close_request` | `CloseRequest` to accept, reject or defer |
| `Dialog` | `on_accept`, `on_reject`, `on_close` | None |
| `FileDialog` | `on_accept` | List of local paths |
| `FolderDialog` | `on_accept` | Local path |
| `ColorDialog` | `on_accept` | Color, such as `#8b7cf8` |
| Pickers | `on_reject` | None |

Input events update state before calling handlers. `.set()` is programmatic and does not simulate user interaction. Callback exceptions are forwarded to `sys.excepthook` and the component's `callbackFailed` signal.

`Button.variant` accepts `primary`, `secondary`, `danger` and `ghost`. `checkable=True` toggles `checked`.

## Forms

```python
with ui.Form() as form:
    ui.Input(name="name", required=True, placeholder="Name",
             validator=lambda text: None if len(text) >= 3 else "Name is too short")
    ui.Input(name="email", required=True, pattern=r"[^@]+@[^@]+\.[^@]+")
    ui.CheckBox(name="updates", text="Receive updates")

if form.validate():
    print(form.values)
else:
    print(form.errors)
```

`Input` and `TextArea` support `required`, `pattern`, `error` and a Python `validator`. It receives text and returns `None`/empty text to accept, or an error message to reject. Border, accessibility description and tooltip reflect the error; editing clears the previous error. Use an `Alert` to display a summary if needed.

`Form.validate()` checks every descendant input, including unnamed ones. `values` and `errors` include named fields only; duplicate names are rejected. Selectors return indices, and checkboxes/switches return booleans. Forms do not save automatically or impose validation on other control types.

## Input icons and clearing

```python
search = ui.Input(icon="search", clearable=True, placeholder="Search projects",
                  accessible_name="Search projects", on_input=filter_projects)
notes = ui.TextArea(clearable=True, accessible_name="Notes")
```

`icon` is a built-in icon name or an empty string. `clearable=False` preserves the ordinary field by default. When enabled, the clear action appears only for nonempty editable text. It keeps focus in the field and delivers one `on_input("")` callback. Later Python `.set(text=...)` updates continue to work. Read-only fields hide the action; programmatic `.set()` still does not simulate input events.

`Select` uses a themed, bounded-height popup with scrolling and scaled option rows. Mouse selection, arrow keys, Enter and native type-ahead remain available. User-supplied option labels are plain text.

## Menus and shortcuts

```python
with app:
    with ui.MenuBar():
        with ui.Menu("File"):
            ui.Action("New", shortcut="Ctrl+N", on_trigger=create)
            ui.MenuSeparator()
            ui.Action("Quit", shortcut="Ctrl+Q", on_trigger=app.close)
    with ui.Column(fill_width=True, fill_height=True):
        ui.Text("Content")
```

`Menu` accepts submenus. `Action` supports `enabled`, `checkable` and `checked`. A direct `App` action creates a shortcut without a menu. Sequences use Qt notation; avoid duplicate shortcuts in a window.

## Dialogs

```python
dialog = ui.Dialog(parent=app, title="Confirm", message="Continue?",
                   accept_text="Continue", cancel_text="Cancel", on_accept=proceed)
dialog.open()
```

Dialogs follow the theme, are modal by default and close with Escape. `open()`/`close()` update `opened`. Accept/reject closes before the callback. `on_close` handles a Qt-initiated close without acceptance/rejection; programmatic `close()` does not simulate it.

Add content with `with dialog:`. For validation that prevents closing, hide the standard accept button with `accept_text=""`, add your own button, validate, and close only when valid. `cancel_text=""` hides the cancel button.

```python
picker = ui.FileDialog(parent=app, title="Select files", mode="open_many",
                       filters=["Images (*.png *.jpg)", "All files (*)"], on_accept=use_files)
folder = ui.FolderDialog(parent=app, folder=str(Path.home()), on_accept=use_folder)
color = ui.ColorDialog(parent=app, color="#8b7cf8", on_accept=lambda value: app.set(accent=value))
picker.open()
```

Modes are `open`, `open_many` and `save`. Results also update `selected_files`, `folder` or `color`. Pickers return local paths rather than `file://` URLs. Save mode chooses a destination; the callback writes the file. Since 0.14, Qt dialogs (`native=False`) are the default, keeping built-in labels in English. `native=True` opts into platform integration, which may use the operating-system language.

## Custom QML components

For visuals outside the built-in set, register trusted QML source on `App` before building and instantiate it with `QMLComponent`. Property defaults declare the accepted live Python properties. See the [custom QML component guide](custom-qml.md) for validation rules, security boundaries and a complete example.

## Qt models, trees and windows

The Qt model API includes `TableModel`, `DataTable`, `TreeModel`, `Tree` and `Window`. See [data and windows](data-windows.md) for typed validation, multiple selection, named tree columns, expansion and shared models. The simpler `Table` API remains available.

## Simple tables and CSV

```python
table = ui.Table(columns=["Name", "Quantity"], rows=[["Alpha", 10], ["Beta", 2]],
                 editable=True, on_edit=lambda cell: print(cell))
table.sort(1, descending=True)
table.filter("alpha")
table.export_csv("data.csv", filtered=True)
table.load_csv("other.csv")
```

- `rows` preserves source data and order; `view` contains filtered/sorted `source` and `cells` pairs.
- Selection and edit indices always refer to source rows.
- `sortable=False` disables header sorting; programmatic sorting still works.
- Editable cells commit text on focus loss or Enter.
- Numbers sort numerically; text is case-insensitive. Numbers precede text in ascending mixed-type data.
- Edits write text. Convert values in `on_edit` or use `TableModel` for typed data.
- Every row needs one cell per column. Replace incompatible data with `.set(columns=..., rows=..., index=-1, sort_column=-1)` in one call.

CSV is UTF-8 with a header. Export defaults to all rows; `filtered=True` uses the current view and order. Import reads string cells and resets filtering, sorting and selection. Invalid input leaves prior data unchanged; file errors propagate. `Table` virtualizes rows with `ListView` but filters/sorts a Python list; use `DataTable` for external Qt models and resizable columns.

## Settings, toolbars and icons

`Settings`, `ToolBar`, `Icon`, `IconButton`, `App.use_settings()`, `save_state()` and `restore_state()` were introduced in 0.5. See [settings and toolbars](settings-toolbars.md) for atomic saves, stable names and restore limits.

## Themes

```python
app.set(theme="light", accent="#387de8", font_family="Sans Serif")
app.configure_theme(surface="#202434", border="#41485e")
```

Tokens are `bg`, `surface`, `raised`, `field`, `border`, `text`, `muted`, `success`, `warning`, `danger`. Overrides apply in both themes; `app.set(colors={})` restores automatic tokens. Qt validates colors. Custom palettes do not automatically guarantee contrast. Building an application sets Qt's default locale to English; application-provided content is left untouched.

## Tasks and lifecycle

```python
future = app.run_task(
    calculate,
    on_success=lambda result: label.set(text=str(result)),
    on_error=lambda error: app.notify(str(error), kind="error"),
)
```

`run_task()` uses up to four workers and returns a `Future`. Tasks run outside the UI thread; callbacks run on the main thread. This keeps blocking work responsive, subject to Python's CPU-threading limitations. For your own thread, use `app.call_soon(...)`. Do not call `.set()` or wait for `future.result()` in UI callbacks.

`run()` builds, runs the event loop and disposes on exit. `close()` requests closing. With an external event loop, call `dispose()` on the main thread afterward. Disposal is permanent and idempotent: Qt objects, bindings and callbacks are released, queued tasks are cancelled and late results ignored. Running tasks finish cooperatively; they are not forcibly interrupted.

## Additional guides

- [Motion](motion.md): `Tween`, `Sequence`, `Parallel`, transforms, `Collapsible`, Router transitions and reduced motion.
- [Commands](commands.md): `CommandPalette`, action metadata, shared actions and keyboard search.
- [Paging](paging.md): `PagedTableModel`, request/result contracts, loading and cancellation.
- [Tabs](tabs.md): dynamic pages, identity, keyboard controls and deferred close requests.
- [Closing](closing.md): `CloseRequest`, `cancel_close()`, `close_pending` and coordinated exit.
- [Context menus](context-menus.md): shared collections, source snapshots, preparation and deferred delivery.

## DataTable columns · version 0.12

See [columns](columns.md) for native reordering and persistence.

| API | Behavior |
| --- | --- |
| `column_order=[]` | Complete source-column permutation; `[]` means original order |
| `hidden_columns=[]` | Unique hidden source-column indices |
| `movable_columns=True` | Header dragging when rows exist |
| `table.column_order` | Copy of the effective complete order |
| `table.visible_columns` | Visible indices in presentation order |
| `move_column(column, position)` | Move a source column to its final position, including hidden columns |
| `hide_column(column)` / `show_column(column)` | Preserve position and width |
| `column_width(column)` | Query a logical column's width, including native adjustments |
| `on_column_move(layout)` | Completed native move: `order` and `visible_columns` |
| `columnLayoutChanged` | No-argument Qt signal for layout changes |
| `export_csv(path, filtered=False, visible_only=False)` | Optionally export visible columns in presentation order |

`resize_column`, `sort`, `edit` and callbacks retain source coordinates. Exporting visible columns when none are visible raises `ValueError` before opening the file. Named tables persist order, visibility and widths.

## Professional features · version 0.13

See the [full guide](professional.md).

| API | Purpose |
| --- | --- |
| `Cell.text/checkbox/select/progress/image/button` | JSON configurations for `column_cells` |
| `set_column_cell(column, config)` | Change a logical column's presentation |
| `on_cell_action(context)` / `activate_cell(row, column)` | Button actions with source coordinates/data |
| `set_filters(rules, mode="all")` | Column conditions; `"any"` accepts alternatives |
| `clear_filters()` | Clear conditions and global search |
| `column_filters`, `filter_mode` | Equivalent state properties |
| `UndoStack(limit=100, parent=None)` | Bounded history, commands, undo/redo and clean markers |
| `TableModel(..., undo_stack=history)` | Validated edit history; structural changes clear it |
| `history.create_actions(parent)` | Live action titles/availability and shortcuts |
| `Chart(chart_type="line", series=[], categories=[])` | Line, bar or pie charts |
| `chart.export_png(path, width=1000, height=560, theme=None)` | PNG using the same drawing code |
| `Chart.on_point` / `on_hover` | Series, index, category and value context |
| `DockArea` / `DockPanel` | Five regions, resizable dividers and floating windows |
| `panel.dock(area)`, `detach()`, `open()`, `close()` | Move/detach/show/hide without rebuilding fields |
| `workspace.save_layout()` / `restore_layout(layout)` | Validated layout and named-component persistence |

`tools/build_deb.py` builds the [Debian installer](distribution.md).

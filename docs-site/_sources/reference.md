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

## Application and composition

| API | Purpose |
| --- | --- |
| [App](reference/app.md) | Own the main window, Qt Quick engine, theme, task executor and application lifecycle. |
| [Component](reference/component.md) | Base class for live component state, callbacks, bindings and tree ownership. |
| [QMLComponent](reference/qmlcomponent.md) | Instantiate a trusted QML type registered on an App with validated, live Python properties. |
| [View](reference/view.md) | Create a reusable column-like component by implementing compose(), defaults and events. |
| [Router](reference/router.md) | Navigate between lazy Python page factories with route parameters, history and optional caching. |
| [Window](reference/window.md) | Manage a secondary application window with preserved content, geometry and close guards. |
| [CloseRequest](reference/closerequest.md) | Accept, reject or defer a one-shot coordinated close decision on the UI thread. |

## Layout containers

| API | Purpose |
| --- | --- |
| [Column](reference/column.md) | Arrange child controls vertically with configurable padding and gaps. |
| [Row](reference/row.md) | Arrange child controls horizontally with configurable padding and gaps. |
| [Grid](reference/grid.md) | Arrange content in a fixed or width-adaptive number of columns. |
| [Card](reference/card.md) | Group related content on a rounded themed surface using a vertical layout. |
| [Scroll](reference/scroll.md) | Make a vertical content layout scroll when it exceeds the available viewport. |
| [Split](reference/split.md) | Provide horizontally or vertically arranged panels with user-draggable dividers. |
| [Spacer](reference/spacer.md) | Consume available layout space; default fill flags are enabled in both dimensions. |
| [Separator](reference/separator.md) | Draw a themed visual divider between related groups. |
| [Collapsible](reference/collapsible.md) | Show or hide a vertical content group with expansion state and optional animation. |

## Content and feedback

| API | Purpose |
| --- | --- |
| [Text](reference/text.md) | Display plain, optionally wrapped text with size, weight and semantic muted styling. |
| [Image](reference/image.md) | Display a local or Qt-supported URL image; use file URIs for local resources. |
| [Icon](reference/icon.md) | Draw one of Aurora's built-in stroke icons without an external icon font. |
| [Badge](reference/badge.md) | Present a short status label with info, success, warning or error tone. |
| [Alert](reference/alert.md) | Display a themed informational, success, warning or error message in the layout. |
| [Busy](reference/busy.md) | Display an animated busy indicator controlled by its running state. |
| [Progress](reference/progress.md) | Display a determinate value range or an indeterminate progress indicator. |

## Forms and controls

| API | Purpose |
| --- | --- |
| [Form](reference/form.md) | Collect named descendant field values and validate every descendant text input. |
| [Input](reference/input.md) | Edit one line of text with optional password mode, validation and submit callbacks. |
| [TextArea](reference/textarea.md) | Edit multiple lines of text with the same validation contract as Input. |
| [Button](reference/button.md) | Invoke a callback, optionally showing an icon or maintaining a checkable state. |
| [IconButton](reference/iconbutton.md) | Provide a compact icon action with an accessible text label. |
| [CheckBox](reference/checkbox.md) | Edit a boolean checked state with a visible text label. |
| [Switch](reference/switch.md) | Edit a boolean setting using a switch-style control. |
| [Select](reference/select.md) | Choose an item from a string list; state and callbacks use zero-based indices. |
| [RadioGroup](reference/radiogroup.md) | Choose one option from a visible group of labeled choices. |
| [Slider](reference/slider.md) | Adjust a numeric value over a range using a draggable control. |
| [SpinBox](reference/spinbox.md) | Adjust an integer-style value using a field and step controls. |

## Navigation and commands

| API | Purpose |
| --- | --- |
| [Tabs](reference/tabs.md) | Manage Page children with selection, dynamic addition, reordering and close requests. |
| [Page](reference/page.md) | Declare a tab's title, closability and vertically arranged page content. |
| [ListBox](reference/listbox.md) | Select a zero-based item from a scrollable string list. |
| [ToolBar](reference/toolbar.md) | Arrange application actions horizontally in a themed toolbar. |
| [MenuBar](reference/menubar.md) | Host Menu children attached to the application window. |
| [Menu](reference/menu.md) | Group actions, separators and nested submenus under a title. |
| [MenuSeparator](reference/menuseparator.md) | Separate groups of actions in a menu. |
| [Action](reference/action.md) | Share a callback, shortcut and enabled/checkable state between command surfaces. |
| [CommandPalette](reference/commandpalette.md) | Search and execute registered actions by title, category, keywords and description. |
| [ContextMenu](reference/contextmenu.md) | Present a shared action collection against a source snapshot and optional prepared data. |
| [ContextArea](reference/contextarea.md) | Add pointer and keyboard context-menu gestures to a content layout. |
| [MenuButton](reference/menubutton.md) | Open a shared context menu from a standard button. |
| [MenuContext](reference/menucontext.md) | Carry the source component and captured data for a context-menu invocation. |

## Data and workspaces

| API | Purpose |
| --- | --- |
| [Table](reference/table.md) | Display/edit a simple in-memory list of equal-width columns with source-row indices. |
| [TableModel](reference/tablemodel.md) | Store typed scalar rows in a Qt model with validation, incremental changes and optional undo. |
| [DataTable](reference/datatable.md) | Display a Qt source model with virtualized cells, filtering, sorting and logical column layout. |
| [PagedTableModel](reference/pagedtablemodel.md) | Load read-only source batches in workers using an application-supplied provider. |
| [PageRequest](reference/pagerequest.md) | Describe a provider request using offset, limit and a defensive JSON query copy. |
| [PageResult](reference/pageresult.md) | Return materialized rows with optional total count and explicit has_more information. |
| [Tree](reference/tree.md) | Display and select a hierarchy backed by TreeModel, with stable node IDs. |
| [TreeModel](reference/treemodel.md) | Store and mutate a single-column hierarchy of ID/text/children nodes using Qt notifications. |
| [Cell](reference/cell.md) | Create JSON presentation configurations for text, checkbox, selector, progress, image or button cells. |
| [Chart](reference/chart.md) | Draw line, bar or pie series with point callbacks, keyboard inspection and PNG export. |
| [DockArea](reference/dockarea.md) | Arrange DockPanel children in five resizable regions and restore named panel layouts. |
| [DockPanel](reference/dockpanel.md) | Move, detach, hide and reopen workspace content while preserving its native controls. |
| [UndoStack](reference/undostack.md) | Record bounded atomic redo/undo commands and create synchronized menu actions. |

## Dialogs, settings and motion

| API | Purpose |
| --- | --- |
| [Dialog](reference/dialog.md) | Open a themed modal confirmation or custom-content dialog attached to the host. |
| [FileDialog](reference/filedialog.md) | Choose local file paths in open, open_many or save mode; saving contents is application-owned. |
| [FolderDialog](reference/folderdialog.md) | Choose a local directory, optionally opting into the platform's native dialog. |
| [ColorDialog](reference/colordialog.md) | Choose a color using a Qt dialog or optional system-native integration. |
| [Settings](reference/settings.md) | Read, modify and atomically save finite JSON preferences with defensive copies. |
| [SettingsError](reference/settingserror.md) | Report invalid preference data, incompatible snapshots or an unsupported settings format. |
| [Tween](reference/tween.md) | Describe an animation of numeric/color component properties with duration and easing. |
| [Sequence](reference/sequence.md) | Play several animation plans one after another. |
| [Parallel](reference/parallel.md) | Play several animation plans concurrently. |
| [Animation](reference/animation.md) | Control a running animation handle through pause, resume, cancellation and status. |
| [available_icons](reference/available_icons.md) | Return the available built-in icon names for Icon and icon-bearing buttons. |

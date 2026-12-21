# Architecture and evolution

## Graphics foundation

Aurora uses Qt Quick for drawing, layouts and controls, and PySide6 for Python integration. The [official Qt Quick/Qt Widgets comparison](https://doc.qt.io/qtforpython-6/overviews/qtdoc-topics-ui.html) describes both approaches. Quick was chosen for visual flexibility.

The API is independent of Tkinter and intentionally depends on Qt. It does not promise interchangeable engines without internal implementation changes.

## From Python to the interface

1. Component stores state, children, callbacks and bindings.
2. `with` contexts or explicit parents build a Python/QObject tree.
3. `renderer.render()` generates QML referencing that state through stable internal identifiers.
4. App exposes components to QQmlApplicationEngine and loads the generated structure.
5. Controls invoke Python slots such as dispatch to deliver events.
6. `.set()` emits stateChanged and QML reevaluates state bindings.

Application values are not interpolated into executable QML. Text, titles, shortcuts, lists and other data arrive through context properties; only structure/internal expressions are compiled. `App.register_qml_component()` is the explicit trusted-source extension point: its developer-authored component body is compiled with the generated document, while registered property values still arrive through application state.

Each component publishes a QVariantMap and change signal. Changes invalidate bindings to that component's map. Simple Table publishes its view separately, avoiding delegate recreation for selection-only changes.

## Organization

| Module | Responsibility |
| --- | --- |
| `core.py` | Tree, state, callbacks, bindings, tasks, notifications and application lifetime |
| `components.py` | Public controls, forms, simple table and CSV |
| `runtime.py` | Incremental mounting/removal with isolated QML contexts |
| `composition.py` | Reusable View base |
| `navigation.py` | Lazy routes, parameters, caching and history |
| `models.py`, `data.py`, `data_renderer.py` | Qt table model, proxy, selection and TableView |
| `cells.py`, `filters.py` | Validated JSON cell configurations and column predicates |
| `paging.py` | Background providers and stale-request protection |
| `tree.py` | Hierarchical model and Tree control |
| `windows.py`, `closing.py` | Secondary scenes, deferred guards and coordinated exit |
| `settings.py`, `persistence.py` | Atomic JSON storage and appearance/layout snapshots |
| `motion.py` | Animation plans, Qt groups and lifecycle |
| `commands.py`, `command_renderer.py` | Shared actions and palette search |
| `menus.py` | Context menus, sources and context snapshots |
| `history.py` | Bounded undo/redo commands and clean markers |
| `charts.py` | Qt-painted charts, hit testing and PNG renderer |
| `docking.py`, `dock_renderer.py` | Dock regions, floating content and saved panel layout |
| `icons.py`, `renderer.py` | Canvas icon paths, themes and visual compilation |
| `examples/` | Standalone examples and showcase/workbench |
| `tools/` | Software-rendered previews and Debian package construction |
| `tests/` | Compiler, runtime, feature and distribution verification |

Source modules are under `src/aurora_ui/`.

## Ownership and threads

Components are QObject children of their owners; App belongs to the Qt application after building. Explicit ownership controls native lifetime.

`dispose()` permanently ends an instance: disconnect bindings/callbacks, stop queued work, destroy the QML engine while Python models are still alive, then release models on the UI thread. Background deliveries use weak references and generation/lifetime checks. Running work finishes by itself; threads are not forcibly interrupted.

`run()` disposes in a finally block. Integrations managing their own event loop must dispose explicitly. All model/tree/visual mutations belong on the UI thread; use call_soon or task callbacks for worker results.

## Simple tables and forms

Table separates original rows from the filtered/sorted view, which carries source-row indices. Selection/edit events retain source coordinates. Simple edits commit text; the application supplies domain conversion or uses TableModel.

Form composes existing controls. It traverses inputs for validation and gathers named values/errors; it is not a separate form-rendering engine.

## Incremental composition · 0.3

Nodes get monotonic IDs lasting for their lifetime. Additions are batched until the next tick, or mounted immediately through flush. Only the new subtree is compiled into QQmlComponent with a child QQmlContext; existing layouts receive the native root. Window/theme are shared through context properties.

Removal disconnects bindings/callbacks, detaches visuals and schedules UI deletion before models/contexts. The engine owns remaining scene/context shutdown. View composes once, merges inherited defaults and propagates later values through bindings.

Router factories create pages lazily. Cached pages are hidden rather than rebuilt. Cache keys serialize path/parameters; history stores metadata. A new page is built/compiled successfully before replacing the current one. Failure removes the attempted page while preserving previous state/history.

## Models and windows · 0.4

DataTable keeps records outside component state. QSortFilterProxyModel links the source to TableView, while QItemSelectionModel manages selection. Cell/row notifications update incrementally. TableModel converts/validates before mutation. TreeModel retains Python nodes with stable IDs, named string columns and Qt indices referencing those nodes. The first column carries hierarchy and additional columns render alongside it.

Secondary Window scenes share the engine and App palette/data references. Each scene owns its visual selection/focus/geometry. QObject ownership is explicit and separate from QWindow transient parenting. Dynamic fragments receive their host window/theme.

The engine destroys native scenes before final model cleanup. Closing preserves a secondary for reopening; removing permanently schedules its visuals before contexts/models.

## Settings and tools · 0.5

Settings stores versioned JSON. Per-instance locking protects in-memory operations; saves synchronize a same-directory temporary file before atomic replacement. Restore validates the whole snapshot and applies named, compatible elements only.

Capture reads actual native dimensions, falling back to explicit/configured values for unrealized columns. Unopened layouts do not overwrite useful splitter sizes with zero. Splitter restoration rebinds preferred dimensions. Window geometry synchronization is deferred to avoid width/height feedback.

ToolBar reuses horizontal composition. Canvas icons use fixed path data; application values do not generate executable drawing code. IconButton requires an accessible description/tooltip.

## Motion · 0.6

Tween/Sequence/Parallel are Python plans. Execution validates targets before replacing active animation, creates Qt groups and interpolates state through QVariantAnimation. Each step reads its initial value when starting. A conflicting component/property cancels the previous whole composition. Completion is queued; removal/disposal cancels groups first.

Transforms preserve layout space. Current interpolation updates Python each frame rather than running exclusively on the render thread. Collapsible uses a clipped native height transition. Router animates entry without changing cache/history. Reduced motion completes Python plans and disables built-in transitions.

## Commands · 0.7

CommandPalette observes actions and ancestors, exposing copied metadata without callbacks/QML in data. Search normalizes Unicode and uses stable token ranking. Results are visually virtualized while filtering scans the Python collection.

Automatic discovery stays within the host window. Detached explicit actions run Python without installing native shortcuts. Mounted actions execute through QQuickAction, preserving toggle/trigger ordering. Deferred execution follows popup closing/focus restoration and rechecks availability/lifetime. Signal connections are removed with replaced collections or disposal.

## Paging · 0.8

Requests carry offset, limit and a JSON query copy. Worker closures capture provider/plain data rather than the model QObject. Delivery checks weak references, native validity and request generations.

Whole pages validate on the UI thread before incremental insertion. Failure/cancellation suspends automatic requests until explicit resumption. DataTable suppresses proxy prefetch and requests near the visible viewport's end. Shared models share loading, while local proxies/selections stay independent. Pages are retained without eviction.

## Dynamic tabs · 0.9

Header metadata and page scenes are separate. Active-page identity has a stable UID and dedicated signal, preserving content/focus during index shifts. Headers use a horizontally scrolling repeater; page content stays mounted.

New page contexts include ancestor references, supporting tabs inside older fragments. Removal updates the collection after detaching visuals; reordering adjusts native stacking without reconstruction. Close requests originate from a stable group context rather than a delegate that may be destroyed by its handler. Nested shortcuts target the nearest focused group.

## Coordinated closing · 0.10

QML closing handlers ask the Python coordinator before accepting native events. Without guards, closing remains synchronous. Pending decisions reject the first native event; final acceptance schedules another event that consumes the prepared attempt without repeating callbacks.

Global attempts collect App and managed windows, including hidden hosts, and close only after unanimous decisions. Autosave/on_close follow acceptance. One-shot Python tokens use weak references and retain inspectable terminal status. Changed participants/guards, cancellation and destruction invalidate pending decisions.

Individual attempts may coexist; global exit replaces them. Application data changes can cancel obsolete approvals. Disposal/permanent removal remain explicit final operations.

## Context menus · 0.11

ContextMenu retains Action references and publishes display metadata. An Instantiator builds Qt items; shortcut labels do not install duplicates. Separators normalize after visibility filtering; equivalent changes avoid unnecessary recreation and selection follows identity where possible.

ContextArea adds pointer/keyboard gestures; MenuButton reuses Button rendering. Local coordinates map into the host menu layer. Public MenuContext is separate from internal QQmlContext ownership. Deferred execution uses generations, source identity, data and availability to reject stale delivery. Later dialogs use values explicitly captured by their callbacks.

## Column layout · 0.12

DataTable tracks visual-to-logical permutations without moving source columns or copying records. Delegates use logical indices; Qt 6.8 width providers use visual indices. Hidden columns get zero width while retaining configuration. Multiple native notifications are coalesced before state/event publication.

Programmatic application suppresses interaction events. Effective native order updates immediately; queued state publication can be superseded by a later explicit order. Persistence reads logical widths and validates layout lists first.

Qt 6.8 can crash moving empty tables, so moves wait for source/proxy rows. Before schema/reset notifications, the view disconnects and clears native reorder mappings; deferred rebind avoids stale indices. Column-count changes reset incompatible layout. Window removal deletes dynamic visual roots before their theme contexts.

## Professional features · 0.13

JSON cell configuration selects logical-column presentation. Direct editors map proxy indices to source before writing. Proxy flags restrict text editing appropriately and validated predicates combine with global search, without eval.

UndoStack stores bounded callbacks, cursor and clean marker, executing before moving the cursor and rejecting reentrancy. Model edits validate/convert before recording; stored-value restoration notifies every view. Structural changes clear positional history.

ChartSurface is a registered QQuickPaintedItem in the internal AuroraUI module. Scene/PNG share QPainter drawing and data-coordinate hit regions. Theme arrives through QML bindings, without Qt Charts dependencies.

DockArea uses SplitViews. DockPanel retains QObject ownership while changing content's visual parent to a floating Window. Dynamic contexts receive the dock host. Optional docks snapshots remain compatible with version 1. Floating windows dock on individual close but permit shutdown when the host is hidden, so they do not block Qt exit.

Debian packaging stages modules/resources/metadata, normalizes permissions and invokes dpkg-deb with root-owner-group. Tests extract and run launchers outside the source tree without system installation or preference writes.

## English defaults · 0.14

Library labels, validation errors, examples, documentation and packaging use English. Public API identifiers and snapshot schema remain stable; user content is not translated. App building selects an English Qt locale. Qt file/folder/color dialogs are the default; native=True explicitly opts into platform-controlled language and behavior.

## Remaining work

Further work includes page eviction/cursor paging, multi-column trees, general mounted-component transfer, tab drag/drop, toolbar overflow, monitor/mode restoration, keyframes/motion paths, accessibility/performance audits and Windows/macOS packaging. The library is experimental and does not expose all of Qt.

# Changelog

## 1.1.0 — feature release

- Added `App.register_qml_component()` and `QMLComponent` for trusted, application-local QML extensions with declared JSON properties.
- Documented the custom QML trust boundary and native-signal access path.
- Added cursor-based paging to `PageRequest`, `PageResult` and `PagedTableModel`, with repeated-token detection and restart-on-reload behavior.
- Added named columns to `TreeModel` and `Tree`; existing `text` nodes remain valid and continue to render as one-column trees.
- Added typed scalar values and per-column validators to tree metadata columns.
- Expanded accessibility names and roles across tables, trees, dialogs and custom QML, with keyboard focus and navigation checks.

Released 2026-12-21. Install with `python -m pip install --upgrade aurora-ui-studio`.

## 1.0.0 — stable release

- First stable release of the public Python API and Qt Quick desktop toolkit.
- Support is validated on Debian 13 x86-64 with Python 3.13 and Qt/PySide6 6.8.2.
- PyPI wheel smoke tests also pass on Debian 12, Ubuntu 24.04, Arch, Fedora 45, openSUSE Tumbleweed and Void glibc.
- The release checks cover offscreen, X11/XCB and headless Weston, both themes, four display scales, 197 tests, package security checks, typing, Debian install/upgrade/reinstall/purge and documentation.
- FreeBSD 15.1 and OpenBSD 8.0 pass native-PySide6 smoke tests in GitHub Actions; the probes validate installation and window construction, not full desktop behavior.
- See the compatibility and production-readiness guides for platform scope and documented limits.

## 1.0.0rc4 — category icon set

- Added themed outline icons for packages, internet, images, multimedia, games, development, office and utilities.
- Kept new icon names available through the existing `Icon` component and `available_icons()` API.

## 1.0.0rc3 — multiline output controls

- Added a public `TextArea.wrap` option, enabled by default, for multiline content.
- Preserved explicit no-wrap behavior for logs and other fixed-line output.

## 1.0.0rc2 — interface refinements

- Optional leading icons and clear actions on Input/TextArea, preserving text bindings, focus and single input-event delivery.
- Themed Select popups with bounded height, scrolling, scaled rows, accessible labels and plain-text option rendering.
- Contrast-adjusted semantic text for tinted badges/alerts, with matching selection styling.
- A responsive project-dashboard recipe and interaction/contrast regression tests.
- Existing applications retain their input defaults; the release remains a candidate.

## 1.0.0rc1 — production preparation

- GPL-3.0-only licensing and Manuel Rosa author/maintainer metadata.
- Deterministic API snapshots including effective events and observable properties.
- Corrected typing declarations, consumer typing checks, lint/security automation and explicit release gates.
- Shared contrast-aware button states, larger-text table layout and chart text scaling.
- Faster built-in numeric model sorting/filtering, retaining custom Qt model behavior.
- Container lifecycle and platform probes, bounded stress tests and benchmark instrumentation modes.
- CI workflow, security/contribution policies and documentation publication preparation.
- This is a prerelease; unexecuted platform, vulnerability and deployment gates remain explicit blockers.

## 0.15.0

- Complete English documentation portal: installation, core concepts, application structure, tasks/failures, design/accessibility, troubleshooting, compatibility and testing, alongside the existing feature guides.
- Offline HTML with responsive navigation, local full-text search, light/dark themes, syntax highlighting, code copying, print styles and Markdown downloads.
- Generated reference for every public export, including constructor signatures, inherited state defaults, callbacks, properties and methods.
- Eight complete runnable recipes, individual source downloads, a recipe ZIP and a portable documentation ZIP.
- Debian packages include the HTML portal and recipes; inventory remains a separate source-only application, excluded from Debian/wheel packages.
- Documentation checks verify local links/fragments, API coverage and Python snippet syntax; recipe tests exercise construction, validation, edits/undo and task delivery.
- Shared appearance tokens, density/text scaling, contrast options, authored accessibility checks and keyboard focus helpers, with documented coverage limits.

## 0.14.0

- English interface throughout the library and examples, including menus, dialogs, accessibility labels, notifications, empty/loading states and validation errors.
- English README, guides, historical release notes and Debian metadata.
- English sample records and CSV headers; updated search fixtures retain Unicode and accent-normalization coverage.
- English Qt locale and Qt dialogs by default; `native=True` remains available for platform dialogs.
- Public API names, stable layout identifiers and settings schema remain unchanged. Existing user content and preferences are not rewritten.
- Refreshed English previews and Debian package.

## 0.13.0

- `Cell` and `DataTable.column_cells`: text, checkbox, selector, progress, image and button presentations with source-row context.
- Compound column filters with all/any conditions, numeric ranges and ISO dates, combined with global search.
- `UndoStack`, reversible commands, clean markers, shortcut actions and automatic `TableModel` edit history; structural changes invalidate history.
- `Chart`: line, bar and pie charts, light/dark palettes, live state updates, point events and PNG export using the same Qt renderer.
- `DockArea` and `DockPanel`: five regions, resizable dividers, floating windows and persistent layout without rebuilding controls.
- Integrated `examples/workbench.py`, available in the showcase, with charts over filtered records and CSV/PNG export.
- Debian packaging without root/network access, launcher, desktop entry and smoke tests from the extracted package.
- Professional/distribution guides, integration tests and previews at two window sizes.

## 0.12.0

- Reorder and hide `DataTable` columns while preserving model coordinates, selection, edits and widths.
- `column_order`, `hidden_columns`, `movable_columns`, `visible_columns`, `move_column()`, `hide_column()`, `show_column()` and `column_width()`; `column_move` event and `columnLayoutChanged` signal.
- CSV export with `visible_only=True`, combined with row filtering and sorting.
- Persist column order/visibility with backward-compatible snapshots and validation before applying changes.
- Handle empty models, paging and schema changes on Qt 6.8; destroy dynamic visual fragments before their window contexts.
- Column chooser, button-based reordering, standalone example, guide and previews at two sizes.

## 0.11.0

- `ContextMenu`, `ContextArea`, `MenuButton` and `MenuContext`: right-click, Menu/Shift+F10 and action-button menus.
- Dynamic shared `Action` collections, checkable items, shortcut labels, live availability and normalized separators.
- Copied source context, preparation before opening and deferred action delivery that preserves focus when opening dialogs.
- Source/data/collection changes, reopening and disposal invalidate stale deliveries; nested areas and dynamic fragments are supported.
- Shared-action card demonstration, `examples/context_menus.py`, guide and previews at two sizes.
- 14 new tests; 116 total. Compiler-only tests cover the new visual types.

## 0.10.0

- `App`/`Window.on_close_request` receive `CloseRequest` with accept, reject and deferred confirmation, including native Qt closing.
- Coordinated exit consults all windows, including hidden ones, before closing any; rejection preserves the whole workspace.
- Repeated requests are coalesced; cancellation, participant/guard changes and disposal invalidate old decisions.
- `close_pending` and `CloseRequest.on_resolved()` support status and confirmation cleanup.
- Document workspace protects individual windows and global exit; dedicated example and closing guide.
- 12 new tests; 102 total. Autosave is verified only after exit acceptance.

## 0.9.0

- Dynamic `Tabs` pages: add, remove, replace and reorder while preserving remaining native objects and state.
- Selection by identity, live metadata and `tabs.current`; replacing the active page selects its replacement.
- `Page.closable`, close buttons and `request_close()` with deferred application decisions.
- Arrow navigation, configurable close shortcut, nested-group scope and horizontally scrolling headers.
- Incremental contexts expose ancestors, including tabs created dynamically.
- In-memory document workspace, `examples/tabs.py` and tabs guide.
- 13 new tests; 90 total. Previous mutation-rejection tests now verify supported operations and wrong-thread rejection.

## 0.8.0

- `PagedTableModel`, `PageRequest` and `PageResult`: background providers, atomic page validation and incremental Qt notifications.
- Automatic loading near the end of the table, manual loading, status/count, pause, retry and error messages.
- Copied query parameters and stale-result protection; no delivery after application disposal.
- Shared read-only paged models; CSV export includes loaded records only.
- Simulated 20,000-record dataset with recoverable errors and source-side search/order; dedicated example and guide.
- 18 new tests; 77 total, including no loading in hidden windows or eager fetch of the entire source.

## 0.7.0

- `CommandPalette` with `Ctrl+K`, accent-insensitive token search, ranked results, keyboard navigation, focus restoration and a virtualized list.
- Shared menu/shortcut actions; `description`, `category`, `keywords` and `Action.trigger()`.
- Automatic per-window discovery or replaceable explicit collections, including detached actions.
- Live metadata/availability/check-state updates; deferred execution rechecks availability and lifetime.
- Showcase integration, standalone example and commands guide.
- Ten new tests; 59 total. Normal, filtered and empty palette previews at two sizes.

## 0.6.0

- Numeric/color animation with `Tween`, `Sequence` and `Parallel`, easing, pause/resume, seeking, completion and cancellation.
- Visual transforms and Router fade/slide transitions.
- `Collapsible` preserves controls and state when collapsed.
- Explicit `reduced_motion`, included in snapshots, completes active animations and stops animated indicators.
- Automatic cancellation on replacement, manual writes, removal and disposal.
- Motion demonstration, standalone example and guide. Nine new tests; 49 total.

## 0.5.0

- JSON `Settings` with defensive copies, defaults, transactional reload and atomic replacement.
- Opt-in appearance, geometry, splitter and column persistence using stable names.
- Optional autosave; saving errors do not prevent windows from closing.
- Restore geometry within available screens without opening secondary windows.
- Deferred geometry synchronization prevents theme changes from restoring stale dimensions.
- `ToolBar`, `Icon`, `IconButton` and themed Canvas button icons.
- Settings commands and a data toolbar; tests for corrupt files, save failures, restarts, incompatible layouts and dynamic icons/toolbars.

## 0.4.0

- `TableModel`: typed Qt model, validators, incremental operations and validated CSV import.
- `DataTable`: row/column virtualization, adjustable widths, multiple selection, sort/filter proxies and validated editing.
- `TreeModel`/`Tree`: unique IDs, expansion, selection, renaming and incremental node insertion/removal.
- `Window`: declared/dynamic secondary windows, shared theme, preserved state on reopening and permanent removal.
- Shared models with independent filters and selections; data page, inspector, smaller example and editor/lifecycle tests.
- Earlier APIs, including `Table`, remain available.

## 0.3.0

- Incremental composition: add, insert, replace and remove subtrees without recreating unrelated controls.
- `View` with inherited defaults, bindings and custom events through `emit_event()`.
- `Router` with lazy factories, path parameters, back/forward history, replacement and optional caching.
- Factory/compiler failures preserve the previous page and history.
- `parent=None` explicitly creates a detached component, including inside a `with` block.
- Composition page, cross-module reuse example, route previews, stable internal IDs and separate fragment contexts.
- Composition, removal, history, focus/state preservation and recovery tests.

## 0.2.0

- Menus, submenus, checkable actions and shortcuts; dialogs and file/folder/color pickers.
- Notifications, badges, alerts and busy indicators; named forms with required fields, patterns and validators.
- Filterable/sortable/editable tables and CSV, with source-row indices preserved.
- Adaptive grids, splitters, selection lists, one-way bindings and replaceable callbacks.
- Background tasks with main-thread results; configurable palettes and danger/ghost buttons.
- Explicit Qt lifetime management, documentation, previews and integration tests.

### Compatibility with 0.1

Existing components and the basic example remain available. Table validation checks row lengths and selection/sort bounds; reset `index` and `sort_column` in the same call when replacing incompatible data. `Table.view` contains filtered/sorted data; `rows` preserves source records. `dispose()` is permanent: create a new `App` for another instance.

## 0.1.0

First demonstration with a Python API, Qt Quick, layouts, forms, themes and a simple table.

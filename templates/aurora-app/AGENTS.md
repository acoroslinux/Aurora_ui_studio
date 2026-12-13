# Project instructions

## Purpose and language

Build a standalone desktop application using the installed **Aurora UI 1.0.0rc4** Python API. This directory is an application project, separate from the Aurora library's development repository. No earlier conversation is required: read `PROJECT_CONTEXT.md` and the bundled reference as needed.

Keep application interface text, error messages, documentation and code comments in **English**, unless the owner explicitly changes that requirement. The application domain and requested features come from the owner's current instructions; the starter screen does not define business requirements.

## Runtime and dependencies

- Import the API with `import aurora_ui as ui`.
- Install `aurora-ui-studio` 1.0.0~rc4 as a system `.deb`, including its Qt/PySide6 dependencies, and verify the actual version before developing.
- Run with `/usr/bin/python3 app.py`. The installed library normally resolves under `/usr/lib/python3/dist-packages/aurora_ui`.
- Do not copy or vendor the Aurora source into this application, add paths to the original repository, or replace the UI with Tkinter, CustomTkinter, Qt Widgets or a web frontend unless explicitly requested.
- A normal isolated virtual environment cannot see apt-installed modules. If an environment is needed, use `/usr/bin/python3 -m venv --system-site-packages .venv`, then install only additional application dependencies there.
- Check actual APIs in the bundled documentation and installed module before using them. Do not assume a property or widget exists just because it exists in another toolkit.

## Reference material

Bundled documentation is in `docs/aurora-ui/`, copied from Aurora 1.0.0rc4. Start with `api.md`; use the feature-specific guides when needed. These files travel with the application project.

The Debian package also supplies:

- Reference: `/usr/share/doc/aurora-ui-studio/docs/`.
- Examples: `/usr/share/aurora-ui/examples/`.
- Demonstrations: `aurora-ui-studio` and `aurora-ui-studio --demo showcase`.

The original library repository and its chat are not required to run or develop this project.

## Core API rules

- Use one `ui.App`, with exactly one main visual content root, normally `ui.Column` or `ui.Row`. Declare menus, actions and dialogs alongside that root before building.
- Use `with` blocks or explicit `parent=` to build the component tree. Read with `.get()`, update with `.set()`, handle events through constructor callbacks or `.on()`, and connect live values with `.bind()`.
- `.set()` does not simulate user events. Bindings are one-way and should not form cycles. `.get()` returns defensive copies.
- UI construction, `.set()` and model mutations belong on the main thread. Use `app.run_task(..., on_success=..., on_error=...)` for slow work; callbacks return to the UI thread. Use `app.call_soon()` from other workers.
- Dynamic layout children mount on the next tick; use `app.flush()` only if immediate `.native` access is needed. Removed components cannot be reattached.
- `app.run()` handles the event loop and final disposal. An externally managed loop must call `app.dispose()` explicitly. Do not use an App after disposal.

## Components available

- Layout: `Column`, `Row`, `Grid`, `Card`, `Scroll`, `Split`, `DockArea`, `DockPanel`, `Collapsible`.
- Controls: `Text`, `Input`, `TextArea`, `Button`, `CheckBox`, `Switch`, `Select`, `SpinBox`, `Slider`, `Progress`, `Icon`, `IconButton`, `Badge`, `Alert`.
- Navigation: `Tabs` with `Page` children, `Router`, `ListBox`, `MenuBar`, `Menu`, `Action`, `ContextMenu`, `ContextArea`, `MenuButton`, `CommandPalette`.
- Data: `TableModel`, `DataTable`, `PagedTableModel`, `PageRequest`, `PageResult`, `TreeModel`, `Tree`, `Cell`.
- Services: `Settings`, `UndoStack`, `Chart`, `Window`, `Dialog`, file/folder/color dialogs, notifications and background tasks.

## Important feature contracts

- For typed/editable tables use `TableModel` and `DataTable`, rather than the simpler `Table`. Sort/filter/edit/selection indices refer to source-model coordinates even after column movement. Column configuration uses logical source indices too.
- `Cell` factories provide text, checkbox, select, image, progress and button cells. `set_filters()` supports column conditions; see `professional.md` for operators.
- Paged models are read-only. Local filters and CSV export include loaded rows only; global queries belong in the page provider.
- `UndoStack` can record TableModel edits. Structural row changes clear that history. General input-field editing is not automatically added to it.
- Charts support line/bar/pie series and PNG export. Docks use five regions and preserve native fields when detached.
- `Tabs.request_close(index)` passes a `Page` to its handler. App/Window close guards receive a `CloseRequest`; these are different protocols.
- `Settings` layout snapshots save appearance, geometry and named layout components, not application records or arbitrary form data. Implement application storage explicitly when needed.
- Use stable names for persisted windows/tables/workspaces. Keep app-specific configuration outside the installation directory, normally under XDG config/data paths.
- Qt dialogs default to nonnative English controls. `native=True` opts into platform-controlled behavior and language.

## Verification

Run the starter without a display:

```bash
QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software /usr/bin/python3 app.py --smoke-test
```

For a graphical check, run `/usr/bin/python3 app.py`. Validate relevant behavior and watch for QML errors. Test business logic and persistence as appropriate to the implemented application; the upstream library's own test suite is not part of this project.

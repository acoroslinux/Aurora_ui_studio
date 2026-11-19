# Troubleshooting

Start with the exact interpreter and error output. Many installation issues come from running a different Python than the one that owns the installed library.

## Import fails

```bash
/usr/bin/python3 -c "import sys; print(sys.executable); import aurora_ui; print(aurora_ui.__file__)"
/usr/bin/python3 -c "import PySide6; print(PySide6.__version__)"
```

If Aurora was installed through apt, use `/usr/bin/python3` or a system-site-packages virtual environment. If using pip, activate the environment where you installed the project. A source checkout's `src/` layout is not automatically importable from every arbitrary directory; use an editable install during development.

## The Qt platform plugin cannot load

Confirm that a graphical session is available and the selected Qt backend matches it. For diagnostics:

```bash
QT_DEBUG_PLUGINS=1 /usr/bin/python3 app.py
```

Read the error for the exact missing library/plugin and install the matching Debian system dependency. Do not mix unrelated Qt plugin directories through `QT_PLUGIN_PATH`. For construction checks without a display:

```bash
QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software /usr/bin/python3 app.py
```

That runs invisibly and remains in its event loop unless your application provides a smoke/exit path. The documented recipes support `--smoke-test` explicitly.

## A QML module is missing

Check the `.deb` dependency list or `tools/build_deb.py`: Qt Quick, Controls, Layouts, Window, Dialogs, Templates and WorkerScript modules are required. Qt/PySide6 must be at least 6.8. If using Debian's split packages, install the required modules from a repository providing compatible versions.

## Unknown property or event

Aurora has its own API. A Qt, Tkinter or web CSS property is not automatically an Aurora property. Look up the component's exact state defaults and callbacks in the [reference](reference.md). Constructor callbacks use `on_click=...`; late registration uses `.on("click", ...)`.

Properties such as custom CSS stylesheets, arbitrary HTML content and a general grid row/column-span API are not currently exposed. Use the supported layouts and theme API.

## More than one main content root

Put the main visuals in one `Column`, `Row`, `Split`, or another appropriate container. Direct application siblings can include menus/actions/dialogs/managed windows. Two unrelated top-level visual columns are not a valid main layout.

## A control is too small or content is clipped

Set `fill_width=True`/`fill_height=True` on the intended growing containers. Use minimum dimensions for a table/panel, and wrap long content in `Scroll`. Explicit fixed heights can conflict with larger text; test at your expected scale and compact window sizes. See [design and accessibility](design-accessibility.md).

## A binding overwrites a manual value

Bindings remain active after `.set()`. Call `.unbind("property")` before taking permanent manual control. Avoid circular bindings or transforms that only accept some possible source values.

## Programmatic changes do not run a handler

This is deliberate. `.set(text=...)` changes state without simulating user input. Factor shared behavior into an application function and call it explicitly when needed.

## A table selects the wrong record after sorting

Callbacks report **source model** indices, not visible positions. Use `model.row(source_index)` and keep a stable ID field for business identity. Do not index an independently sorted Python list with a view position. Source indices can change after insertions/removals/reloads.

## Paging search/export misses records

Local filters/sorting and normal CSV export affect loaded rows. For a global query, pass criteria through `model.reload(query=...)` and apply them in the provider before paging. A full-query export must be implemented by the source service; it must not silently treat loaded rows as the full source.

## Model editing is rejected

Check `editable=True`, model flags, column type conversion and validators. `TableModel` validators return an error message or `None`, rather than a success boolean. Paged models are read-only. Inspect the model's `validationFailed` signal or the DataTable error message.

## The UI freezes

Move blocking work out of callbacks with `run_task()`. Do not call `future.result()`, `time.sleep()`, network requests or large synchronous database operations on the UI thread. Keep result application small; thousands of individual control creations are not a substitute for a virtualized table.

## Settings do not restore data

Layout settings save appearance, geometry and supported named layouts. They do not save records, form values or passwords. Assign stable names and use application storage for domain data. Invalid settings are reported, not silently repaired. See [settings](settings-toolbars.md).

## A native object is missing

Before build/mount, `.native` is `None`. For a dynamically added visual, wait for the next tick or call `app.flush()`. After removal/disposal, native access is invalid. Native Qt APIs are outside Aurora's portability guarantees.

## Dialog labels use another language

Built-in Qt dialogs default to `native=False` for English controls. `native=True` opts into system integration and platform-controlled language. The library does not translate your own application data or text.

## Documentation search is unavailable

The HTML portal includes its search index as a local script; no server is necessary. Ensure `assets/search-index.js` and `assets/app.js` remain alongside the pages, enable JavaScript, and extract the entire documentation ZIP before opening `index.html`. Navigation and article content work without JavaScript.

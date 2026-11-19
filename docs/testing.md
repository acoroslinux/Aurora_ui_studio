# Testing and validation

Test application behavior, inspect actual rendered controls and distinguish automated checks from workflows that require a graphical session.

## Library tests

From the source checkout, with the development dependencies installed:

```bash
/usr/bin/python3 -m pytest -q
/usr/bin/python3 -m pytest tests/test_distribution.py -q
/usr/bin/python3 -m pytest tests/test_documentation.py -q
```

The suite configures offscreen Qt/software rendering. The Debian test builds and extracts a package, checks its contents, and runs workbench/showcase smoke checks outside the source tree. It does not install the package with apt or prove a clean-machine dependency resolution.

## Documentation and recipe checks

```bash
/usr/bin/python3 tools/build_docs.py
/usr/bin/python3 tools/check_docs.py
/usr/bin/python3 examples/recipes/hello.py --smoke-test
/usr/bin/python3 examples/recipes/data_table.py --screenshot /tmp/aurora-table.png
```

The documentation check verifies local links/fragments, public-export coverage and Python syntax in Markdown examples. Recipe tests build all complete examples and exercise selected interactions. Markdown snippets with application-owned placeholders are teaching fragments, rather than independent applications; the downloadable recipes provide complete programs.

## Rendered previews

```bash
/usr/bin/python3 tools/render_preview.py
/usr/bin/python3 tools/render_workbench.py
/usr/bin/python3 tools/platform_probe.py --backend offscreen --scales 1,1.25,1.5,2
```

The platform probe records the actual Qt platform/device pixel ratio, screenshots and selected keyboard/accessibility checks. It is a diagnostic tool, not a full accessibility or physical monitor audit. Use `--help` for output options and explicitly select `xcb` or `wayland` only when that backend is available in the test session.

## Performance measurements

```bash
/usr/bin/python3 tools/benchmark.py --help
/usr/bin/python3 tools/benchmark.py
```

Measurements depend on hardware, Qt, backend and workload. Compare compatible environments and retain the JSON metadata. A benchmark does not establish a universal performance guarantee. `TableModel` still holds its rows in memory even though `DataTable` virtualizes delegates.

## Application tests

Keep business/storage logic testable without launching a window. Test conversion and validation before populating the model, transaction failures, identity after sort/filter/reload, and explicit recovery from background errors. Use a temporary configuration/data directory in tests so they do not modify a user's preferences.

For a GUI smoke check, construct the app, call `build()`, allow Qt to process events, inspect required native elements and `dispose()` on the main thread. Do not reuse the disposed instance.

## Manual platform review

Verify normal keyboard navigation, the target screen reader, display scaling, small-window layouts, native dialogs if used, floating/docked panels and window decorations. Test external errors such as a read-only save directory or an unavailable data source. Record which platform/version combinations were actually exercised.

# Debian distribution

Packaging was introduced in experimental version 0.13. The current package includes the Python library, English examples/documentation, icon and an **Aurora UI Studio** application-menu entry.

The inventory reference application is optional and remains in the source repository only. Its modules, example script and application launcher are excluded from the `.deb`; it is not required to use the API. Python wheel packages also include only the `aurora_ui` library.

## Build

From the project directory, with Python 3.11+, `dpkg-deb`, Aurora's dependencies and the documentation build requirements (`requirements-docs.txt`, or Debian `python3-markdown` and `python3-pygments`):

```bash
/usr/bin/python3 tools/build_deb.py
```

Current output:

```text
dist/aurora-ui-studio_1.0.0~rc4_all.deb
```

Choose another destination with:

```bash
/usr/bin/python3 tools/build_deb.py --output /tmp/aurora-ui-studio.deb
```

Building uses a temporary tree, requires neither root nor network access, excludes Python caches and does not modify the system installation. `Architecture: all` describes Python/resources; Debian supplies native Qt dependencies.

The build generates the complete offline HTML documentation, including local search and downloadable recipes. Documentation-build tools are not runtime dependencies of the installed library.

## Install and run

```bash
sudo apt install ./dist/aurora-ui-studio_1.0.0~rc4_all.deb
aurora-ui-studio
```

The default launcher opens the professional workbench. For the complete showcase:

```bash
aurora-ui-studio --demo showcase
```

The package requires Python 3.10+, PySide6/Qt 6.8+, QML Controls, Layouts, Window, Dialogs, Templates, WorkerScript and SVG support. The optional `qt6-wayland` platform plugin is recommended for Wayland desktops. Required dependencies are recorded in `Depends`; apt may download missing packages. Target Debian releases/repositories must provide these versions.

The library installs to `/usr/lib/python3/dist-packages/aurora_ui`, examples to `/usr/share/aurora-ui/examples`, and documentation to `/usr/share/doc/aurora-ui-studio`. Preferences use `$XDG_CONFIG_HOME/aurora-ui/` or `~/.config/aurora-ui/`, with separate workbench/showcase files. Demo records are not persisted.

Run `aurora-ui-studio --docs` or open `/usr/share/doc/aurora-ui-studio/html/index.html` for the HTML portal. Markdown guides remain in the `docs/` subdirectory; focused runnable recipes are under `/usr/share/aurora-ui/examples/recipes/`.

## Verify without installing

```bash
dpkg-deb --info dist/aurora-ui-studio_1.0.0~rc4_all.deb
dpkg-deb --contents dist/aurora-ui-studio_1.0.0~rc4_all.deb
```

`tests/test_distribution.py` builds/extracts a real package into a temporary directory and runs both launchers with `--smoke-test`, offscreen Qt and system modules. Smoke mode builds/closes without writing preferences. This verifies extracted launchers rather than an apt installation or a machine without Qt. The package depends on system Qt; it is not a self-contained executable bundling Qt.

The Python project distribution is named `aurora-ui-studio`; its import package remains `aurora_ui`. Install its release candidate from PyPI with `python -m pip install --pre aurora-ui-studio`. PyPI publication uses the repository's GitHub Actions workflow and PyPI Trusted Publishing. For your own application, adapt package metadata, launcher and resources in `packaging/` and `tools/build_deb.py`.

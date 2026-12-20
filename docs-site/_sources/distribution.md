# Linux distribution and installation

Packaging was introduced in experimental version 0.13. The current package includes the Python library, English examples/documentation, icon and an **Aurora UI Studio** application-menu entry.

The inventory reference application is optional and remains in the source repository only. Its modules, example script and application launcher are excluded from the `.deb`; it is not required to use the API. Python wheel packages also include only the `aurora_ui` library.

## Build

From the project directory, with Python 3.11+, `dpkg-deb`, Aurora's dependencies and the documentation build requirements (`requirements-docs.txt`, or Debian `python3-markdown` and `python3-pygments`):

```bash
/usr/bin/python3 tools/build_deb.py
```

Current output:

```text
dist/aurora-ui-studio_1.0.0_all.deb
```

Choose another destination with:

```bash
/usr/bin/python3 tools/build_deb.py --output /tmp/aurora-ui-studio.deb
```

Building uses a temporary tree, requires neither root nor network access, excludes Python caches and does not modify the system installation. `Architecture: all` describes Python/resources; Debian supplies native Qt dependencies.

The build generates the complete offline HTML documentation, including local search and downloadable recipes. Documentation-build tools are not runtime dependencies of the installed library.

## Install and run

```bash
sudo apt install ./dist/aurora-ui-studio_1.0.0_all.deb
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
dpkg-deb --info dist/aurora-ui-studio_1.0.0_all.deb
dpkg-deb --contents dist/aurora-ui-studio_1.0.0_all.deb
```

`tests/test_distribution.py` builds/extracts a real package into a temporary directory and runs both launchers with `--smoke-test`, offscreen Qt and system modules. Smoke mode builds/closes without writing preferences. This verifies extracted launchers rather than an apt installation or a machine without Qt. The package depends on system Qt; it is not a self-contained executable bundling Qt.

The Python project distribution is named `aurora-ui-studio`; its import package remains `aurora_ui`. Install it from PyPI in a virtual environment with `python -m pip install aurora-ui-studio`. PyPI publication uses the repository's GitHub Actions workflow and PyPI Trusted Publishing. For your own application, adapt package metadata, launcher and resources in `packaging/` and `tools/build_deb.py`.

## Native packages on other Linux distributions

The PyPI install includes PySide6 Python wheels. The operating system still needs graphics, font, GLib, X11/XCB or Wayland libraries. Package names vary by distribution. These package sets were resolved in disposable containers and the installed wheel was smoke-tested with `QT_QPA_PLATFORM=offscreen` (unless noted below). Install them with each distro's normal package manager; package sets can change as repositories evolve.

| Distribution | Python and installer | Native runtime packages used for the smoke test |
| --- | --- | --- |
| Debian 12 / Ubuntu 24.04 | `python3`, `python3-venv`, `python3-pip` | `libegl1`, `libgl1`, `libxkbcommon0`, `libxkbcommon-x11-0`, `libxcb-cursor0`, `libxcb-icccm4`, `libxcb-keysyms1`, `libxcb-shape0`, `libxcb-xinerama0`, `libxcb-xkb1`, `libx11-xcb1`, `libdbus-1-3`, `libfontconfig1`, `libfreetype6`, `libglib2.0-0`, `libxrender1`, `libxi6`, `libgssapi-krb5-2` |
| Arch Linux | `python`, `python-pip` | `libglvnd`, `libxkbcommon`, `xcb-util-cursor`, `krb5`, `fontconfig`, `freetype2`, `glib2`, `dbus`, `libx11`, `libxcb`, `mesa` |
| Fedora | `python3`, `python3-pip` | `libglvnd-glx`, `libglvnd-egl`, `libxkbcommon-x11`, `xcb-util-cursor`, `krb5-libs`, `fontconfig`, `freetype`, `glib2`, `dbus-libs`, `libX11-xcb`, `libxcb`, `mesa-libEGL`, `mesa-libGL` |
| openSUSE Tumbleweed | `python313`, `python313-pip` | `Mesa-libEGL1`, `Mesa-libGL1`, `libxkbcommon0`, `libxcb-cursor0`, `krb5`, `fontconfig`, `libglib-2_0-0`, `libgthread-2_0-0`, `dbus-1`, `libX11-xcb1`, `libxcb1`, `libX11-6` |
| Void Linux (glibc image) | `python3`, `python3-pip` | `libglvnd`, `libxkbcommon`, `libxkbcommon-x11`, `libxcb`, `mit-krb5-libs`, `fontconfig`, `freetype`, `glib`, `dbus`, `libX11`, `xcb-util-cursor`, `mesa` |

For openSUSE, Arch, Fedora and Void, these checks confirm a Python wheel installation and headless Qt Quick window creation. They do not replace testing on a physical desktop session. The Debian package is a separate format and currently targets Debian's Python and Qt packaging. Void musl was not tested; the published PySide6 wheels used here target glibc (`manylinux_2_34_x86_64`), so do not assume the pip installation works on musl.

## BSD compatibility probes

FreeBSD and OpenBSD provide native PySide6 packages, so their planned probes install Aurora into a virtual environment while exposing the system PySide6 package. They do not install the Linux PyPI PySide6 wheel. The repository workflow runs these smoke tests in BSD virtual machines:

| System | Native Python and PySide6 packages |
| --- | --- |
| FreeBSD 15.1 | `python312`, `py312-pip`, `py312-setuptools`, `py312-pyside6` |
| OpenBSD 8 | `python%3.14`, `py3-pip`, `py3-setuptools`, `pyside6` |

These are exploratory compatibility probes. Treat a BSD target as validated only after the [BSD workflow](https://github.com/acoroslinux/Aurora_ui_studio/blob/main/.github/workflows/bsd-compatibility.yml) completes successfully. NetBSD currently has a PySide6 pkgsrc work-in-progress rather than a binary package in this test plan, so it is not included yet.

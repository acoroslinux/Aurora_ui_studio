# Getting started

Build your first Aurora window, then run it from its own project directory. Aurora applications are Python programs; the documentation website is only a reference and is not part of their rendering engine.

## Choose an installation

Use one of these paths. Keep the Python interpreter consistent between installing and running.

| Installation | Best for | Run with |
| --- | --- | --- |
| Debian `.deb` | System Qt packages and a ready-to-use library | `/usr/bin/python3` |
| PyPI in a virtual environment | An isolated Python project | The activated environment's `python` |
| Editable source checkout | Developing Aurora itself | The environment where Aurora is installed |

### Debian package

Install the package with apt so declared Qt dependencies are resolved:

```bash
sudo apt install ./dist/aurora-ui-studio_1.0.0_all.deb
/usr/bin/python3 -c "import aurora_ui as ui; print(ui.__version__)"
aurora-ui-studio
```

Run the install command from the Aurora repository or adjust the path to your downloaded `.deb`. Your repositories must provide PySide6/Qt 6.8 or later. See [distribution](distribution.md) for supported Linux package names, package contents and build requirements.

The API does not require the inventory application. It is excluded from the package.

### Install from PyPI

Create and activate an environment, then install the stable package:

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install aurora-ui-studio
python -c "import aurora_ui as ui; print(ui.__version__)"
```

The distribution name is `aurora-ui-studio`; the import name is `aurora_ui`. Linux applications need a graphical session and Qt Quick support. Debian 13 has full UI validation; Debian 12, Ubuntu 24.04, Arch, Fedora, openSUSE Tumbleweed and Void glibc passed PyPI wheel smoke tests. Native runtime package names are in [distribution](distribution.md). Do not use `pip install aurora-ui`: that name belongs to a different project.

### Install from a source checkout

From the Aurora source checkout:

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e .
python -c "import aurora_ui as ui; print(ui.__version__)"
```

This installs Python dependencies declared in `pyproject.toml`. Linux still needs suitable Qt platform/system libraries and a graphical session.

A normal virtual environment cannot see apt-installed PySide6 or Aurora. To reuse the Debian packages:

```bash
/usr/bin/python3 -m venv --system-site-packages .venv
. .venv/bin/activate
```

## Create a separate project

Create a directory for your application, then put the following in `app.py`. Once Aurora is installed, this project does not need the library repository or the conversation that created it.

```bash
mkdir my-aurora-app
cd my-aurora-app
```

```python
import aurora_ui as ui

app = ui.App(title="My first Aurora application", width=840, height=560)
with app:
    with ui.Column(padding=32, gap=18, fill_width=True, fill_height=True):
        ui.Text("Hello, Aurora", size=30, weight="bold")
        field = ui.Input(placeholder="What is your name?",
                         accessible_name="Your name")
        greeting = ui.Text("Welcome!", muted=True)
        ui.Button("Say hello", on_click=lambda: greeting.set(
            text=f"Hello, {field.get('text') or 'world'}!"))
        ui.Spacer()

if __name__ == "__main__":
    raise SystemExit(app.run())
```

Run it using the interpreter for your installation:

```bash
/usr/bin/python3 app.py
```

## Understand the first window

1. `App` owns the main window, graphics engine and application services.
2. `with app:` sets the implicit parent for components created inside it.
3. The `Column` is the single main visual root. Its fill flags let it occupy the window.
4. Input text lives in component state. Read it with `.get("text")`; change labels with `.set(text=...)`.
5. The callback runs when the user clicks. `.set()` by itself does not simulate a click or input event.
6. `run()` builds the interface, enters the Qt event loop and disposes the application when it exits.

## Run a documented recipe

From a source checkout:

```bash
/usr/bin/python3 examples/recipes/hello.py
/usr/bin/python3 examples/recipes/forms.py
/usr/bin/python3 examples/recipes/data_table.py
```

Installed Debian examples are available under `/usr/share/aurora-ui/examples/recipes/`. Each recipe also supports a build-and-close check:

```bash
QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software \
  /usr/bin/python3 examples/recipes/hello.py --smoke-test
```

Smoke mode verifies construction and rendering, and does not replace interacting with the controls. Appearance preferences are disabled in recipe smoke mode.

## Next steps

Learn [core concepts](concepts.md), work through the [recipes](examples.md), or copy the existing starter in `templates/aurora-app/` for a project with its own context and reference documents. Check the starter's declared API version against your installed library before using newer features.

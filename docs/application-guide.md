# Build a standalone application

An Aurora application should depend on the installed library, own its data and configuration, and remain understandable without the Aurora development repository.

## Suggested structure

```text
my-application/
  app.py
  views/
    dashboard.py
    editor.py
  services/
    repository.py
  models/
    records.py
  assets/
  tests/
  README.md
```

For a small application, a single `app.py` is enough. Split files when doing so clarifies responsibilities. Import Aurora with `import aurora_ui as ui`; do not copy the library source into the application.

## Separate responsibilities

| Layer | Owns | Avoid |
| --- | --- | --- |
| Views | Controls, layout, callbacks, UI state | SQL and network requests in click handlers |
| Application services | Workflows, validation, failure handling | Reading Qt controls inside workers |
| Storage | Transactions, files, database/API contracts | Using layout Settings as a database |
| Models | Typed data and Qt notifications | Direct mutations of private row arrays |

A typical save callback validates the form and copies its values on the main thread, runs storage work in `run_task()`, then updates controls in a completion callback. Open database connections in the thread that uses them. Keep a stable business ID separately from a table's positional source row index.

## Validate at the boundary

`Form.validate()` is UI feedback; storage still needs domain validation and transactional writes. Treat file/network/database values as input that may be missing, malformed or stale. Convert values before handing them to typed models and present expected failures with an actionable message.

For editable local tables use `TableModel`. For remote/read-only batches use `PagedTableModel`. For source writes from a paged view, call the application service and reload after success; paged models do not write back automatically.

## Background work

Capture ordinary Python values before entering a worker:

```python
values = form.values
button.set(enabled=False)
app.run_task(lambda: repository.save(values),
             on_success=on_saved,
             on_error=on_save_failed)
```

`repository`, `on_saved`, `on_save_failed`, `form` and `button` are application objects here. Restore button availability on both completion paths. Use operation IDs or application-owned cancellation tokens if a result can become obsolete. Never block the GUI with `future.result()`.

## Configuration and application data

On Linux, prefer XDG locations:

```python
from pathlib import Path
import os

config_root = Path(os.environ.get("XDG_CONFIG_HOME", str(Path.home() / ".config")))
data_root = Path(os.environ.get("XDG_DATA_HOME", str(Path.home() / ".local/share")))
settings = ui.Settings(config_root / "my-application" / "preferences.json")
```

Settings loads an existing file without creating it. Saving creates the necessary directory through its persistence implementation. Store databases, user documents and backups in application-managed locations under a suitable data directory or a user-selected path, rather than writing under `/usr/share` or next to an installed executable.

Give persisted windows, splitters, tables and dock workspaces stable names. Settings snapshots preserve appearance/layout; they do not save records, passwords, arbitrary form values or open documents.

## Unsaved work and closing

A tab close callback receives a `Page`. A window/application close guard receives a `CloseRequest`. Use the matching protocol and defer a request when awaiting a confirmation or save operation. Reject failed saves and invalidate stale approvals with `cancel_close()` when state changes. See [closing](closing.md) for full examples.

Do not bypass guards with direct `QGuiApplication.quit()`. `App.dispose()` is permanent cleanup, not a user-facing close request.

## Keep dependencies explicit

Record the Python version, Aurora version and any additional packages in the application's README/package metadata. For system-installed Aurora, `/usr/bin/python3` normally imports from `/usr/lib/python3/dist-packages`. If a virtual environment must reuse these packages, create it with `--system-site-packages`.

The source project is currently named `aurora-ui-prototype` in Python metadata; the import is `aurora_ui`, and the Debian package is `aurora-ui-studio`. These names are different intentionally in the current experimental release.

## Shipping your application

Aurora's `.deb` installs the library and its demonstration tools. Your application needs its own name, executable, desktop entry, dependencies and resources. Adapt the packaging pattern rather than distributing the Aurora showcase as your product. The optional inventory reference application is not a runtime dependency and is excluded from the Aurora packages.

Review the generated package contents, run it from outside the source directory and test install/upgrade behavior in a disposable target system. See [distribution](distribution.md), [testing](testing.md) and [compatibility](compatibility.md).

# Compatibility and current limits

Aurora UI Studio **1.1.0** is a compatible feature release in the 1.x series. The full desktop validation target is Debian 13 x86-64 with Python 3.13 and Qt/PySide6 6.8.2. PyPI wheel smoke tests also passed in disposable containers for Debian 12, Ubuntu 24.04, Arch Linux, Fedora, openSUSE Tumbleweed and Void Linux glibc. Those checks install the wheel and create/close a headless Qt Quick window; they do not have the same coverage as Debian 13.

## Runtime and platforms

Python 3.10 or later and PySide6/Qt 6.8 or later are required. Python metadata currently allows PySide6 below version 7. The Debian package requires distributions/repositories that provide the listed Qt/PySide modules.

Full UI validation covers Debian 13 x86-64 with Python 3.13 and Qt/PySide6 6.8.2 using offscreen/software rendering, X11/XCB under Xvfb, and the Wayland plugin with headless Weston. Both themes, keyboard behavior, authored accessibility names, chart keyboard use and scales 1, 1.25, 1.5 and 2 are checked. Cross-distribution smoke results and native package names are recorded in [Linux distribution and installation](distribution.md). This does not certify screen-reader conformance, physical multi-monitor behavior or every desktop compositor. Windows and macOS are outside the project scope.

FreeBSD 15.1 and OpenBSD 8.0 passed headless Qt Quick smoke tests through each system's native PySide6 package. This verifies installation and window construction, not full desktop behavior. The Linux PyPI binary wheel is not the package tested on BSD.

## API expectations

Use names exported by `aurora_ui`. Internal renderer/runtime modules and `_` members are implementation details. `.native` and `App.register_qml_component()` intentionally expose Qt/QML-specific escape hatches; code using them needs its own compatibility testing. Custom QML source is trusted application code and should be checked against each target Qt version.

The repository includes `api/public.json` and `tools/api_contract.py` to detect signature/default/event changes. Names in `aurora_ui.__all__` and their documented signatures are the supported public API. Within the 1.x series, compatible additions and fixes are expected; breaking changes require a major version and migration notes. Internal modules, `_` names, undocumented members and direct Qt objects reached through `.native` are implementation- or platform-specific.

## Feature boundaries

| Area | Current boundary |
| --- | --- |
| Layout and styling | Aurora properties/tokens; no general CSS stylesheet or HTML widget API |
| Dynamic components | Supported layouts, routes and tabs; no arbitrary mounted reparenting |
| Data models | Local rows stay in memory; fixed model schema |
| Paging | Offset or cursor batches retained until reload; no page eviction or automatic source writes |
| Local filtering/export | Loaded records only on a paged source |
| Trees | Hierarchical string first column with typed scalar metadata columns and validators; no per-column delegates |
| Docks | Five regions; no arbitrary nested/tabbed/cross-host docking |
| Charts | Line/bar/pie, categorical axes and PNG; no zoom/pan/log/vector export |
| Animation | Tweens/compositions; no keyframe/path system |
| Persistence | Appearance and supported named layouts; no record/form/document persistence |
| Windows | Window-manager placement applies; no persisted monitor/maximized/fullscreen mode |
| Accessibility | Names/roles/focus and partial authored checks; no conformance certification |
| Threads | Cooperative workers; no forced interruption |

## Data and snapshot compatibility

English UI changes preserve API identifiers and the preference schema. A snapshot with changed translated table headers skips incompatible column layouts safely. Stable component names are needed for reliable restoration. Invalid snapshots raise errors before applying changes; unknown/removed named targets are ignored where documented.

Applications own database schema migration, record identity and backups. The optional inventory app is source-only and is not a runtime dependency or part of the Debian/wheel distribution.

## Before shipping an application

Validate the exact target interpreter, Qt packages, compositor/window manager and display scales. Test keyboard access, larger text, persistence failure and task failures. Use clean-system installation tests for your own package rather than treating a successfully extracted Aurora `.deb` as proof of the whole installation lifecycle.

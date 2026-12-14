# Compatibility and current limits

Aurora UI Studio **1.0.0rc4** is experimental. This guide states implemented boundaries so that applications can choose appropriate designs.

## Runtime and platforms

Python 3.10 or later and PySide6/Qt 6.8 or later are required. Python metadata currently allows PySide6 below version 7. The Debian package requires distributions/repositories that provide the listed Qt/PySide modules.

The local validation host uses Debian, Python 3.13 and Qt/PySide6 6.8.2. Offscreen/software rendering is useful for automated checks. Windows/macOS installers, every possible Qt version, physical gestures, real screen readers and all Wayland/window-manager behavior are not established by these tests. Build the platform matrix needed by your own application.

## API expectations

Use names exported by `aurora_ui`. Internal renderer/runtime modules and `_` members are implementation details. `.native` intentionally exposes a platform/Qt-specific escape hatch; code using it needs its own compatibility testing.

The repository includes `api/public.json` and `tools/api_contract.py` to detect intentional signature/default/event changes. A matching snapshot is a review aid, not a guarantee of semantic or binary compatibility. The experimental release does not promise a frozen 1.0 API.

## Feature boundaries

| Area | Current boundary |
| --- | --- |
| Layout and styling | Aurora properties/tokens; no general CSS stylesheet or HTML widget API |
| Dynamic components | Supported layouts, routes and tabs; no arbitrary mounted reparenting |
| Data models | Local rows stay in memory; fixed model schema |
| Paging | Offset/limit batches retained until reload; no eviction/cursor cache or automatic source writes |
| Local filtering/export | Loaded records only on a paged source |
| Trees | Single visible text column |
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

# App

Own the main window, Qt Quick engine, theme, task executor and application lifecycle.

**Import:** `from aurora_ui import App`  
**Feature guide:** [Read the guide](../concepts.md)

## Constructor

```text
App(*, settings=None, settings_key='ui', **properties)
```

| Parameter | Notes |
| --- | --- |
| `settings` | Optional Settings object used for appearance/layout restoration and autosave. |
| `settings_key` | Snapshot key inside the attached Settings object. |
| `properties` | Supported state keys and on_event callbacks; see the default-state/events tables. |

## Usage example

Examples use `import aurora_ui as ui`. Names such as `app`, `layout`, `model` and workflow callbacks are supplied by your application; see the complete runnable recipes for a full program.

```python
app = ui.App(title="Workspace", width=960, height=640)
with app:
    with ui.Column(fill_width=True, fill_height=True):
        ui.Text("Welcome", size=28)
app.run()
```

State properties and callbacks are accepted as keyword arguments. Unknown keys are rejected. Common layout/accessibility properties are described in [core concepts](../concepts.md#logical-dimensions-and-layouts).

Inherits `.get()`, `.set()`, `.on()`, `.bind()`, `.unbind()`, `.focus()`, tree operations and `.native` from [Component](component.md).

## Default state

Defaults below include inherited component state. Values are read from the current implementation when this documentation is built.

| Property | Default | Notes |
| --- | --- | --- |
| `accent` | `"#8b7cf8"` | Primary accent color accepted by Qt. |
| `close_pending` | `false` | Library-managed closing status; setting it does not accept a request. |
| `colors` | `{}` | Semantic palette overrides. |
| `density` | `"comfortable"` | comfortable or compact. |
| `design_tokens` | `{}` | Named shared dimension/font overrides. |
| `font_family` | `"Sans Serif"` | Requested font; Qt chooses a fallback when unavailable. |
| `height` | `820` | Preferred height in Qt logical pixels. |
| `high_contrast` | `false` | Use a higher-contrast base palette. |
| `min_height` | `580` | Minimum height requested from the layout. |
| `min_width` | `760` | Minimum width requested from the layout. |
| `notice` | `""` | Current in-app notification text; normally managed through notify(). |
| `notice_duration` | `3500` | Notification display time in milliseconds; 0 keeps it until dismissed. |
| `notice_id` | `0` | Library-managed sequence number used to restart notification timing. |
| `notice_kind` | `"info"` | Notification tone: info, success, warning or error. |
| `offset_x` | `0.0` | Visual horizontal translation; it does not change layout allocation. |
| `offset_y` | `0.0` | Visual vertical translation; it does not change layout allocation. |
| `opacity` | `1.0` | Visual alpha between 0 and 1. |
| `reduced_motion` | `false` | Reduce supported motion effects. |
| `rotation` | `0.0` | Visual rotation in degrees; it does not rearrange siblings. |
| `scale` | `1.0` | Nonnegative visual scale; it does not change layout allocation. |
| `text_scale` | `1.0` | Global text scale from 0.75 through 2.5. |
| `theme` | `"dark"` | dark or light. |
| `title` | `"Aurora UI Studio"` | Window, page, panel or chart title. |
| `width` | `1200` | Preferred width in Qt logical pixels. |

## Events

Use the constructor callback below or register later with `.on("event", callback)`. Callback state updates precede delivery; ordinary `.set()` does not simulate user interaction.

| Callback | Payload |
| --- | --- |
| `on_close_request` | A CloseRequest for App/Window; a Page for Tabs. The application decides how to proceed. |

## Methods

### audit_accessibility

```text
audit_accessibility(self)
```

Report authored missing names and palette contrast; not a screen-reader audit.

### build

```text
build(self)
```

See the linked feature guide for this operation's contract.

### call_soon

```text
call_soon(self, callback)
```

Schedule a callable on the UI thread (also safe from worker threads).

### cancel_close

```text
cancel_close(self)
```

See the linked feature guide for this operation's contract.

### close

```text
close(self)
```

See the linked feature guide for this operation's contract.

### configure_design

```text
configure_design(self, **tokens)
```

See the linked feature guide for this operation's contract.

### configure_theme

```text
configure_theme(self, **colors)
```

Override named palette tokens for both light and dark modes.

### dispose

```text
dispose(self)
```

Final cleanup on the UI thread. This App cannot be reused afterwards.

### flush

```text
flush(self)
```

Mount pending additions now; normally this happens on the next UI tick.

### notify

```text
notify(self, message, *, kind='info', duration=3500)
```

Show an in-app notification; duration=0 keeps it until dismissed.

### register_qml_component

```text
register_qml_component(self, name, source, *, base_type='Item', imports=(), properties=None)
```

Register a trusted QML component before building this App.

### restore_state

```text
restore_state(self, settings=None, *, key=None)
```

See the linked feature guide for this operation's contract.

### run

```text
run(self)
```

See the linked feature guide for this operation's contract.

### run_task

```text
run_task(self, task, *, on_success=None, on_error=None)
```

Run a callable in a worker; deliver completion callbacks on the UI thread.

### save_state

```text
save_state(self, settings=None, *, key=None)
```

See the linked feature guide for this operation's contract.

### use_settings

```text
use_settings(self, settings, *, key='ui', autosave=True, restore=True)
```

See the linked feature guide for this operation's contract.


## Readable properties

Read these as Python attributes rather than through `.get()`. Component state keys in the earlier table still use `.get("key")`.

| Attribute | Notes |
| --- | --- |
| `design` | Qt-observable property. |
| `themeColors` | Qt-observable property. |
| `windows` | See the feature guide for this attribute's semantics. |

## Qt integration and renderer hooks

These Aurora-defined members support Qt model protocols, QML delivery or lower-level integration. Prefer the high-level operations above for ordinary application code. Their presence does not mean a native interaction should be simulated by calling them.

| Member | Notes |
| --- | --- |
| `closeChildren(self)` | See the linked feature guide for this operation's contract. |
| `dismissNotification(self)` | See the linked feature guide for this operation's contract. |
| `requestClose(self)` | See the linked feature guide for this operation's contract. |

## Qt signals

Connect through `instance.signal_name.connect(callback)`. Signals provide Qt observation and differ from the constructor's on_event callbacks. Most components inherit `stateChanged`, `motionChanged` and `callbackFailed`.

| Signal | Declaration |
| --- | --- |
| `callbackFailed` | `callbackFailed(QString)` |
| `designChanged` | `designChanged()` |
| `motionChanged` | `motionChanged()` |
| `stateChanged` | `stateChanged()` |

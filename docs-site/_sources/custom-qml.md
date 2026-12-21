# Custom QML components

Aurora's built-in components cover common desktop interfaces. When a project needs a specialized visual, register a small QML component on its `App` and instantiate it in the ordinary component tree. This is an escape hatch for trusted application code; it does not turn untrusted strings into executable QML.

## Register and use a component

Register each type before `App.build()` or `App.run()`. `source` is the content inside the QML component's root item. `base_type` selects that root type, `imports` lists additional QML modules, and `properties` declares accepted Python properties together with JSON defaults.

```python
import aurora_ui as ui

app = ui.App(title="Custom QML example")
app.register_qml_component(
    "StatusMeter",
    """
    property real value
    property string label
    implicitWidth: 240
    implicitHeight: 54
    Column {
        anchors.fill: parent
        spacing: 6
        Text { text: label; color: "white" }
        ProgressBar { from: 0; to: 100; value: parent.parent.value }
    }
    """,
    imports=("QtQuick.Controls",),
    properties={"value": 0.0, "label": ""},
)

with app:
    with ui.Column(padding=24, gap=16, fill_width=True, fill_height=True):
        meter = ui.QMLComponent("StatusMeter", value=62.5, label="Import progress")
        ui.Button("Advance", on_click=lambda: meter.set(value=min(100.0, meter.get("value") + 12.5)))

app.run()
```

Declare each registered property in the QML body without an initializer; the Python default supplies its initial value and remains bound to the component. Custom property names must be QML identifiers and cannot replace Aurora's common layout/accessibility properties. Values must be finite JSON data; each value must match the JSON type of its registered default. `None` defaults allow any JSON value. Use Aurora's `width`, `height`, `visible`, `enabled`, `accessible_name` and layout properties for the wrapper behavior.

`QMLComponent` supports the regular component tree, `.get()`, `.set()`, bindings and `.native`. QML signals are not converted into Python `on_*` callbacks; connect a signal on the native object after building when needed:

```python
app.build()
meter.native.activated.connect(on_activated)
```

## Trust and limits

Treat the registered QML body as source code from the application developer. Do not construct it from user input or remote content. Application values remain ordinary properties passed through Aurora state; they are not inserted into the QML source. QML source and module imports are included in each generated document, including secondary windows and dynamically mounted fragments.

Registration is local to one `App` and must happen before the first build. Use a unique uppercase QML type name, such as `StatusMeter`; built-in Qt and Aurora QML type names are reserved. This extension supplies component composition and property bindings, not a second theme system: custom visuals must choose their own colors and accessibility behavior. Verify native QML signals, keyboard behavior and accessibility in the target application and Qt version.

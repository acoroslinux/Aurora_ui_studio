# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Python component tree and live state for the Qt Quick renderer."""

from __future__ import annotations

from contextvars import ContextVar
from copy import deepcopy
import json
import re
import sys
from typing import Callable

from PySide6.QtCore import QObject, Property, Signal, Slot, QUrl, QThread, Qt, QLocale
from PySide6.QtGui import QGuiApplication, QColor
from PySide6.QtQml import QQmlApplicationEngine, QJSValue
from PySide6.QtQuickControls2 import QQuickStyle

_AUTO_PARENT = object()

_parent: ContextVar[Component | None] = ContextVar("aurora_parent", default=None)


class Component(QObject):
    """A live component. Build the tree before App.build()/run().

    Read values with .get("text"), update them with .set(text="...").
    The native Qt object is available through .native after building.
    """

    stateChanged = Signal()
    motionChanged = Signal()
    callbackFailed = Signal(str)
    no_arg_events = {"click", "trigger", "reject", "close"}
    kind = "component"
    defaults: dict = {"opacity": 1.0, "scale": 1.0, "rotation": 0.0, "offset_x": 0.0, "offset_y": 0.0}
    events: tuple[str, ...] = ()
    common = {
        "width",
        "height",
        "fill_width",
        "fill_height",
        "min_width",
        "min_height",
        "max_width",
        "max_height",
        "stretch",
        "visible",
        "enabled",
        "tooltip",
        "accessible_name",
        "accessible_description",
        "tab_focus",
        "name",
    }

    def __init__(self, parent=_AUTO_PARENT, **properties):
        super().__init__()
        self.children: list[Component] = []
        self._callbacks: dict[str, Callable] = {}
        self._bindings = {}
        self._animations = {}
        self._animation_write = 0
        self._defaults = {}
        for cls in reversed(type(self).__mro__):
            self._defaults.update(cls.__dict__.get("defaults", {}))
        self._state = deepcopy(self._defaults)
        self._native = None
        self._built = False
        self._removed = False
        self._uid = None
        self._qml_root = None
        self._context = None
        self._geometry_pending = False
        for key in tuple(properties):
            if key.startswith("on_"):
                event = key[3:]
                if event not in self.events:
                    raise TypeError(f"{type(self).__name__}: unknown event {key!r}")
                callback = properties.pop(key)
                if not callable(callback):
                    raise TypeError(f"{key} must be callable")
                self._callbacks[event] = callback
        self._validate(properties)
        self._state.update(deepcopy(properties))
        owner = _parent.get() if parent is _AUTO_PARENT else parent
        if owner is not None and not isinstance(owner, Component):
            raise TypeError("parent must be a Component or None")
        self.owner = None
        if owner is not None:
            owner.add(self)

    @property
    def application(self):
        node = self
        while node.owner is not None:
            node = node.owner
        return node if node.kind == "app" else None

    @Slot(float, bool)
    def layoutSize(self, value, vertical):
        self.set(**{"height" if vertical else "width": value})

    @Slot(str, result="QVariantList")
    def iconPaths(self, name):
        from .icons import ICONS

        return ICONS.get(name, [])

    @Slot()
    def queueGeometry(self):
        if self._removed or self._geometry_pending:
            return
        app = self.application
        if app is None or app._disposed:
            return
        self._geometry_pending = True

        def sync():
            self._geometry_pending = False
            if not self._removed and self.native is not None:
                Component.set(self, width=self.native.width(), height=self.native.height())

        app.call_soon(sync)

    def _prepare(self):
        """Hook for lazy components before QML compilation."""

    def _children_changed(self):
        """Hook after an adoption or removal changes the child list."""

    def add(self, child, *, index=None):
        """Adopt an unattached component; live layouts mount it on the next UI tick."""
        if self._removed:
            raise RuntimeError("The component has been removed")
        if not isinstance(child, Component) or child is self or self in child.walk():
            raise TypeError("Invalid child component or cycle in the tree")
        if child.owner is self and index is None:
            return child
        if child.owner is not None or child._removed or child._built:
            raise ValueError("The component already has a parent, was removed or was already built")
        containers = {
            "app",
            "column",
            "row",
            "grid",
            "card",
            "scroll",
            "tabs",
            "page",
            "dialog",
            "menubar",
            "menu",
            "split",
            "window",
            "toolbar",
            "collapsible",
            "context_area",
            "dock_area",
            "dock_panel",
        }
        if self.kind not in containers:
            raise TypeError("This component cannot contain child components")
        restricted = {"menubar": {"menu"}, "menu": {"action", "menu_separator", "menu"}, "tabs": {"page"}}
        if self.kind in restricted and child.kind not in restricted[self.kind]:
            raise TypeError(f"{self.kind}: invalid child component: {child.kind}")
        if index is None:
            index = len(self.children)
        if type(index) is not int or not 0 <= index <= len(self.children):
            raise IndexError("Invalid insertion index")
        app = self.application
        new_window = self.kind == "app" and child.kind == "window"
        if self._built:
            if new_window:
                app._runtime.assert_thread()
            else:
                app._runtime.validate_parent(self, child)
        child.setParent(self)
        child.owner = self
        self.children.insert(index, child)
        if self._built:
            if new_window:
                app.call_soon(lambda: child.build() if not child._removed else None)
            else:
                app._runtime.enqueue(child)
        self._children_changed()
        return child

    def remove(self):
        """Remove this subtree; native resources are released after the callback returns."""
        if self._removed:
            return
        if self.owner is None:
            raise ValueError("The component has no parent")
        app = self.application
        if app is not None and app.engine is not None:
            app._runtime.remove(self)
        else:
            owner = self.owner
            owner.children.remove(self)
            self.owner = None
            for child in self.walk():
                for name in tuple(child._bindings):
                    child.unbind(name)
                child._callbacks.clear()
                child._removed = True
            self.deleteLater()
            owner._children_changed()

    def clear(self):
        for child in list(self.children):
            child.remove()
        return self

    def replace(self, replacement):
        if self.owner is None or self._removed:
            raise ValueError("The component has no parent or has already been removed")
        owner = self.owner
        owner.add(replacement, index=owner.children.index(self))
        self.remove()
        return replacement

    def emit_event(self, event, value=None):
        if event not in self.events:
            raise ValueError(f"Unknown event: {event}")
        self.dispatch(event, value)

    def _validate(self, properties):
        unknown = properties.keys() - (self._defaults.keys() | self.common)
        if unknown:
            raise TypeError(f"{type(self).__name__}: unknown properties: {', '.join(sorted(unknown))}")
        enums = {
            "theme": {"dark", "light"},
            "weight": {"normal", "medium", "bold"},
            "variant": {"primary", "secondary", "danger", "ghost"},
            "notice_kind": {"info", "success", "warning", "error"},
            "tone": {"info", "success", "warning", "error"},
            "mode": {"open", "open_many", "save"},
            "orientation": {"horizontal", "vertical"},
        }
        for key, values in enums.items():
            if key in properties and properties[key] not in values:
                raise ValueError(f"{key}: use one of these options: {', '.join(sorted(values))}")
        for key in {
            "fill_width",
            "fill_height",
            "visible",
            "enabled",
            "checked",
            "checkable",
            "password",
            "read_only",
            "wrap",
            "muted",
            "indeterminate",
            "opened",
            "modal",
            "required",
            "descending",
            "editable",
            "running",
            "sortable",
            "native",
            "can_back",
            "can_forward",
            "reduced_motion",
            "expanded",
            "close_pending",
        } & properties.keys():
            if not isinstance(properties[key], bool):
                raise TypeError(f"{key} must be bool")
        for key in {"items", "columns", "rows", "filters", "selected_files"} & properties.keys():
            if key == "columns" and self.kind == "grid":
                if type(properties[key]) is not int or properties[key] < 1:
                    raise ValueError("Grid.columns must be a positive integer")
            elif not isinstance(properties[key], list):
                raise TypeError(f"{key} must be a list")
        for key in {"items", "filters", "selected_files"} & properties.keys():
            if not all(isinstance(item, str) for item in properties[key]):
                raise TypeError(f"{key} must contain only strings")
        for key in {
            "width",
            "height",
            "min_width",
            "min_height",
            "max_width",
            "max_height",
            "stretch",
            "gap",
            "padding",
            "radius",
            "size",
            "value",
            "minimum",
            "min_cell_width",
            "maximum",
            "step",
            "index",
            "sort_column",
            "notice_duration",
            "notice_id",
            "opacity",
            "scale",
            "rotation",
            "offset_x",
            "offset_y",
            "transition_duration",
            "duration",
        } & properties.keys():
            if type(properties[key]) not in (int, float):
                raise TypeError(f"{key} must be a number")
        for key in {
            "title",
            "text",
            "placeholder",
            "color",
            "accent",
            "font_family",
            "source",
            "tooltip",
            "accessible_name",
            "accessible_description",
            "name",
            "message",
            "accept_text",
            "cancel_text",
            "shortcut",
            "error",
            "pattern",
            "filter_text",
            "notice",
            "folder",
            "path",
        } & properties.keys():
            if not isinstance(properties[key], str):
                raise TypeError(f"{key} must be a string")
        if "opacity" in properties and not 0 <= properties["opacity"] <= 1:
            raise ValueError("opacity must be between 0 and 1")
        if "scale" in properties and properties["scale"] < 0:
            raise ValueError("scale cannot be negative")
        if "colors" in properties:
            colors = properties["colors"]
            tokens = {"bg", "surface", "raised", "field", "border", "text", "muted", "success", "warning", "danger"}
            if not isinstance(colors, dict) or colors.keys() - tokens:
                raise ValueError("colors: unknown theme tokens")
            if any(not isinstance(v, str) or not QColor(v).isValid() for v in colors.values()):
                raise ValueError("colors: use valid Qt colors")
        if "accent" in properties and not QColor(properties["accent"]).isValid():
            raise ValueError("accent: invalid color")
        if "tab_focus" in properties and type(properties["tab_focus"]) is not bool:
            raise TypeError("tab_focus must be bool")
        if self.kind == "app":
            from .theme import validate_design

            validate_design({**self._state, **properties})
        json.dumps(properties, allow_nan=False)  # Only portable QML values.

    @Property("QVariantMap", notify=stateChanged)
    def state(self):
        return deepcopy(self._state)

    @Property(bool, notify=motionChanged)
    def motionActive(self):
        return bool(self._animations)

    @property
    def native(self):
        return self._native

    def get(self, name, default=None):
        return deepcopy(self._state.get(name, default))

    def set(self, **properties):
        if self._removed:
            raise RuntimeError("The component has been removed")
        if QThread.currentThread() != self.thread():
            raise RuntimeError("Update the interface on the main thread; use App.call_soon().")
        self._validate(properties)
        if not self._animation_write:
            for name in properties:
                animation = self._animations.get(name)
                if animation is not None:
                    animation.cancel()
        if any(self._state.get(k) != v for k, v in properties.items()):
            self._state.update(deepcopy(properties))
            self.stateChanged.emit()
        if self.kind == "app" and properties.get("reduced_motion") is True:
            for animation in tuple(self._motion_handles):
                animation.finish()
        return self

    def animate(self, *, duration=250, easing="out_cubic", on_finished=None, **targets):
        from .motion import Tween

        return Tween(self, duration=duration, easing=easing, **targets).play(on_finished=on_finished)

    def stop_animations(self, *, finish=False):
        for animation in set(self._animations.values()):
            animation.finish() if finish else animation.cancel()
        return self

    def focus(self):
        """Focus a mounted, enabled visual control; return whether it received focus."""
        from .models import ui_thread

        ui_thread(self)
        if self._removed or self.native is None:
            return False
        if not hasattr(self.native, "forceActiveFocus"):
            raise TypeError("Focus requires a visual component")
        if not self.native.isVisible() or not self.native.isEnabled():
            return False
        self.native.forceActiveFocus(Qt.FocusReason.TabFocusReason)
        return bool(self.native.property("activeFocus"))

    def on(self, event, callback):
        """Set/replace an event handler, including after the UI has been built."""
        if event not in self.events or not callable(callback):
            raise TypeError("Unknown event or invalid callback")
        if event == "close_request" and self.kind in {"app", "window"}:
            app = self.application
            coordinator = getattr(app, "_close_coordinator", None)
            if coordinator is not None:
                coordinator.cancel(self)
        self._callbacks[event] = callback
        return self

    def bind(self, name, source, source_property, *, transform=None):
        """One-way live binding from another component's property."""
        if not isinstance(source, Component) or source_property not in source._state:
            raise ValueError("Source property does not exist")
        if transform is not None and not callable(transform):
            raise TypeError("transform must be callable")

        def update():
            value = source.get(source_property)
            self.set(**{name: transform(value) if transform else value})

        update()  # Validate and initialize before connecting.
        self.unbind(name)
        source.stateChanged.connect(update)
        self._bindings[name] = (source, update)
        return self

    def unbind(self, name):
        binding = self._bindings.pop(name, None)
        if binding:
            source, update = binding
            import shiboken6

            if shiboken6.isValid(source):
                source.stateChanged.disconnect(update)
        return self

    @Slot(str, "QVariant")
    def dispatch(self, event, value):
        if self._removed or event not in self.events:
            return
        if isinstance(value, QJSValue):
            value = value.toVariant()
        # Input changes update state before calling application code.
        field = {"input": "text", "toggle": "checked", "change": "value", "select": "index"}.get(event)
        if field:
            self.set(**{field: value})
        self._call_callback(event, value)

    def _call_callback(self, event, value=None):
        callback = self._callbacks.get(event)
        if callback:
            try:
                callback() if event in self.no_arg_events else callback(value)
            except Exception as exc:
                self.callbackFailed.emit(str(exc))
                sys.excepthook(type(exc), exc, exc.__traceback__)

    def __enter__(self):
        self._token = _parent.set(self)
        return self

    def __exit__(self, *_):
        _parent.reset(self._token)

    def walk(self):
        yield self
        for child in self.children:
            yield from child.walk()


class App(Component):
    designChanged = Signal()
    kind = "app"
    events = ("close_request",)
    defaults = {
        "title": "Aurora UI Studio",
        "width": 1200,
        "height": 820,
        "min_width": 760,
        "min_height": 580,
        "theme": "dark",
        "accent": "#8b7cf8",
        "font_family": "Sans Serif",
        "colors": {},
        "reduced_motion": False,
        "density": "comfortable",
        "text_scale": 1.0,
        "high_contrast": False,
        "design_tokens": {},
        "close_pending": False,
        "notice": "",
        "notice_kind": "info",
        "notice_duration": 3500,
        "notice_id": 0,
    }
    _queued = Signal(object)

    def __init__(self, *, settings=None, settings_key="ui", **properties):
        super().__init__(**properties)
        self.stateChanged.connect(self.designChanged.emit)
        self._settings = None
        self._settings_key = settings_key
        self._autosave = False
        self._layout_snapshot = None
        self._motion_handles = set()
        self._executor = None
        self._generation = 0
        self._disposed = False
        self._closing = False
        self.engine = None
        self._qml_components = {}
        self.qt_app = None
        from .runtime import Runtime

        self._runtime = Runtime(self)
        from .closing import CloseCoordinator

        self._close_coordinator = CloseCoordinator(self)
        self._queued.connect(self._invoke, Qt.ConnectionType.QueuedConnection)
        if settings is not None:
            self.use_settings(settings, key=settings_key)

    def register_qml_component(self, name, source, *, base_type="Item", imports=(), properties=None):
        """Register a trusted QML component before building this App."""
        if self._disposed:
            raise RuntimeError("The application has already been disposed")
        if self.engine is not None:
            raise RuntimeError("Register QML components before App.build()")
        if not isinstance(name, str) or not re.fullmatch(r"[A-Z][A-Za-z0-9_]*", name):
            raise ValueError("QML component names must be QML type identifiers starting with an uppercase letter")
        if name in self._qml_components:
            raise ValueError(f"QML component is already registered: {name}")
        if not isinstance(base_type, str) or not re.fullmatch(
            r"[A-Z][A-Za-z0-9_]*(?:\.[A-Z][A-Za-z0-9_]*)*", base_type
        ):
            raise ValueError("base_type must be a QML type identifier")
        if not isinstance(source, str) or not source.strip():
            raise ValueError("QML component source must be a non-empty string")
        if re.search(r"^\s*(?:import|pragma)\b", source, re.MULTILINE):
            raise ValueError("QML component source is a component body; pass module names with imports=")
        if not isinstance(imports, (tuple, list)) or not all(
            isinstance(module, str)
            and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.]*(?: \d+(?:\.\d+)?)?(?: as [A-Za-z_][A-Za-z0-9_]*)?", module)
            for module in imports
        ):
            raise ValueError("imports must contain QML module names, optional versions and aliases")
        if properties is None:
            properties = {}
        if not isinstance(properties, dict):
            raise TypeError("properties must be a mapping of QML property names to JSON defaults")
        if any(
            not isinstance(key, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key) or key.startswith("on_")
            for key in properties
        ):
            raise ValueError("QML property names must be identifiers and cannot use the on_* callback prefix")
        inherited_properties = (
            Component.common
            | set(Component.defaults)
            | {
                "activeFocus",
                "anchors",
                "children",
                "data",
                "focus",
                "id",
                "implicitHeight",
                "implicitWidth",
                "objectName",
                "parent",
                "resources",
                "state",
                "x",
                "y",
                "z",
            }
        )
        if properties.keys() & inherited_properties:
            raise ValueError("Custom QML properties cannot reuse Aurora or inherited QML item properties")
        try:
            json.dumps(properties, allow_nan=False)
        except (TypeError, ValueError) as error:
            raise TypeError("QML property defaults must contain finite JSON values") from error
        standard_imports = {"QtQuick", "AuroraUI 1.0", "QtQuick.Controls", "QtQuick.Layouts"}
        self._qml_components[name] = {
            "source": source.strip(),
            "base_type": base_type,
            "imports": tuple(module for module in imports if module not in standard_imports),
            "properties": dict(properties),
        }
        return self

    @Property("QVariantMap", notify=designChanged)
    def design(self):
        from .theme import metrics

        return metrics(self._state)

    @Property("QVariantMap", notify=designChanged)
    def themeColors(self):
        from .theme import palette

        return palette(self.get("theme"), self.get("accent"), self.get("colors"), self.get("high_contrast"))

    def configure_design(self, **tokens):
        return self.set(design_tokens={**self.get("design_tokens"), **tokens})

    def audit_accessibility(self):
        """Report authored missing names and palette contrast; not a screen-reader audit."""
        from .theme import contrast_ratio

        issues = []
        interactive = {
            "input",
            "textarea",
            "select",
            "slider",
            "spinbox",
            "button",
            "iconbutton",
            "checkbox",
            "switch",
            "listbox",
            "data_table",
            "tree",
            "chart",
            "tabs",
            "command_palette",
            "dialog",
            "file_dialog",
            "folder_dialog",
            "color_dialog",
            "qml_component",
        }
        for node in self.walk():
            keys = (
                ("accessible_name",)
                if node.kind == "qml_component"
                else ("accessible_name", "text", "placeholder", "title", "name", "label")
            )
            if node.kind in interactive and not any(node.get(key) for key in keys):
                issues.append({"kind": "missing_name", "component": node.get("name") or node.kind})
        colors = self.themeColors
        for key in ("text", "muted", "link"):
            for background in ("bg", "surface", "field"):
                ratio = contrast_ratio(colors[key], colors[background])
                if ratio < 4.5:
                    issues.append(
                        {"kind": "contrast", "foreground": key, "background": background, "ratio": round(ratio, 2)}
                    )
        return issues

    @Slot(object)
    def _invoke(self, callback):
        try:
            if not self._disposed:
                callback()
        except Exception as exc:
            self.callbackFailed.emit(str(exc))
            sys.excepthook(type(exc), exc, exc.__traceback__)

    def call_soon(self, callback):
        """Schedule a callable on the UI thread (also safe from worker threads)."""
        if not callable(callback):
            raise TypeError("callback must be callable")
        if not self._disposed:
            self._queued.emit(callback)

    def use_settings(self, settings, *, key="ui", autosave=True, restore=True):
        from .settings import Settings

        if not isinstance(settings, Settings) or not isinstance(key, str) or not key:
            raise TypeError("Use a Settings object and a nonempty string key")
        if restore:
            self.restore_state(settings, key=key)
        else:
            self._layout_snapshot = None
        self._settings, self._settings_key, self._autosave = settings, key, bool(autosave)
        return self

    def save_state(self, settings=None, *, key=None):
        from .persistence import capture
        from .settings import Settings

        target = settings if settings is not None else self._settings
        if not isinstance(target, Settings):
            raise TypeError("Provide a Settings object to save the layout")
        snapshot = capture(self)
        target.set(key or self._settings_key, snapshot).save()
        return snapshot

    def restore_state(self, settings=None, *, key=None):
        from .persistence import validate, apply
        from .settings import Settings

        target = settings if settings is not None else self._settings
        if not isinstance(target, Settings):
            raise TypeError("Provide a Settings object to restore the layout")
        snapshot = target.get(key or self._settings_key)
        if snapshot is None:
            return False
        snapshot = validate(self, snapshot)
        if self.native is not None:
            apply(self, snapshot)
        else:
            self.set(**snapshot.get("appearance", {}))
        self._layout_snapshot = snapshot
        return True

    def configure_theme(self, **colors):
        """Override named palette tokens for both light and dark modes."""
        self.set(colors={**self.get("colors"), **colors})

    def notify(self, message, *, kind="info", duration=3500):
        """Show an in-app notification; duration=0 keeps it until dismissed."""
        if type(duration) is not int or duration < 0:
            raise ValueError("duration must be a nonnegative integer")
        self.set(notice=message, notice_kind=kind, notice_duration=duration, notice_id=self.get("notice_id") + 1)

    @Slot()
    def dismissNotification(self):
        self.set(notice="")

    def run_task(self, task, *, on_success=None, on_error=None):
        """Run a callable in a worker; deliver completion callbacks on the UI thread."""
        from concurrent.futures import ThreadPoolExecutor

        if self._disposed:
            raise RuntimeError("The application has already been disposed")
        if not callable(task) or any(cb is not None and not callable(cb) for cb in (on_success, on_error)):
            raise TypeError("task and callbacks must be callable")
        if self._executor is None:
            self._executor = ThreadPoolExecutor(max_workers=4, thread_name_prefix="aurora")
        import weakref

        app_ref = weakref.ref(self)
        generation = self._generation
        future = self._executor.submit(task)

        def completed(result):
            if result.cancelled():
                return

            def deliver():
                target = app_ref()
                if target is None or target._disposed or generation != target._generation:
                    return
                error = result.exception()
                if error is not None:
                    if on_error:
                        on_error(error)
                    else:
                        target.callbackFailed.emit(str(error))
                        sys.excepthook(type(error), error, error.__traceback__)
                elif on_success:
                    on_success(result.result())

            target = app_ref()
            if target is not None and not target._disposed:
                target.call_soon(deliver)

        future.add_done_callback(completed)
        return future

    def build(self):
        from .renderer import render

        if self._disposed:
            raise RuntimeError("The application has already been disposed")
        if self.engine is not None:
            return self.native
        self._runtime.prepare(self)
        source = render(self)
        QLocale.setDefault(QLocale("en_US"))
        existing = QGuiApplication.instance()
        if existing is None:
            QQuickStyle.setStyle("Basic")
        self.qt_app = existing or QGuiApplication(sys.argv)
        self.setParent(self.qt_app)
        self.engine = QQmlApplicationEngine(self)
        nodes = list(self.walk())
        for node in nodes:
            self.engine.rootContext().setContextProperty(f"n{node._uid}", node)
        self.engine.loadData(source.encode(), QUrl("qrc:/aurora/Main.qml"))
        if not self.engine.rootObjects():
            import shiboken6

            shiboken6.delete(self.engine)
            self.engine = None
            raise RuntimeError("Could not load the QML interface; see the errors above.")
        root = self.engine.rootObjects()[0]
        for node in nodes:
            ancestor = node
            in_window = False
            while ancestor is not None:
                if ancestor.kind == "window":
                    in_window = True
                    break
                ancestor = ancestor.owner
            if not in_window:
                node._native = root if node is self else root.findChild(QObject, f"node_{node._uid}")
                if node.kind == "qml_component":
                    node._qml_root = root.findChild(QObject, f"host_{node._uid}")
                node._built = True
        for window in self.windows:
            window.build()
        if self._layout_snapshot is not None:
            from .persistence import apply

            apply(self, self._layout_snapshot)
        return root

    @property
    def windows(self):
        return [child for child in self.children if child.kind == "window" and not child._removed]

    @Slot()
    def closeChildren(self):
        if self._closing:
            return
        self._closing = True
        if self._autosave and self._settings is not None:
            try:
                self.save_state()
            except Exception as error:
                self.callbackFailed.emit(str(error))
                sys.excepthook(type(error), error, error.__traceback__)
        for window in self.windows:
            self._close_coordinator.force_close(window)

    def _children_changed(self):
        coordinator = getattr(self, "_close_coordinator", None)
        if coordinator is not None:
            coordinator.topology_changed()

    @Slot(result=bool)
    def requestClose(self):
        return self._close_coordinator.request(self)

    def cancel_close(self):
        return self._close_coordinator.cancel()

    def flush(self):
        """Mount pending additions now; normally this happens on the next UI tick."""
        if self.engine is not None:
            self._runtime.flush()

    def run(self):
        try:
            self.build()
            return self.qt_app.exec()
        finally:
            self.dispose()

    def dispose(self):
        """Final cleanup on the UI thread. This App cannot be reused afterwards."""
        if self._disposed:
            return
        for animation in tuple(self._motion_handles):
            animation.cancel()
        self._close_coordinator.dispose()
        self._generation += 1
        self._disposed = True
        for node in self.walk():
            for name in tuple(node._bindings):
                node.unbind(name)
            node._callbacks.clear()
        if self._executor is not None:
            self._executor.shutdown(wait=False, cancel_futures=True)
            self._executor = None
        if self.engine is not None:
            self._runtime.dispose()
            import shiboken6

            shiboken6.delete(self.engine)
            self.engine = None
        for node in self.walk():
            node._native = None
            node._built = False
            node._removed = True
        # Models are QObject children of App. Release them on the UI thread,
        # before QApplication shuts down or a worker releases its last reference.
        import shiboken6

        shiboken6.delete(self)

    def close(self):
        if self._disposed:
            return False
        self._runtime.assert_thread()
        if self.native:
            return self.native.close()
        return False

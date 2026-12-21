# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Secondary application windows sharing one Qt engine and application theme."""

from PySide6.QtCore import QObject, Slot, QUrl
from PySide6.QtQml import QQmlComponent, QQmlContext, QQmlEngine
import shiboken6
from .core import Component, _AUTO_PARENT, _parent


class Window(Component):
    kind = "window"
    defaults = {
        "title": "Aurora",
        "width": 740,
        "height": 520,
        "min_width": 360,
        "min_height": 260,
        "opened": False,
        "close_pending": False,
    }
    events = ("close", "close_request")

    def __init__(self, parent=_AUTO_PARENT, **properties):
        owner = _parent.get() if parent is _AUTO_PARENT else parent
        if not isinstance(owner, Component) or owner.kind != "app":
            raise ValueError("Window requires an App parent")
        self._removing = False
        super().__init__(parent=owner, **properties)

    def build(self):
        app = self.application
        if self._removed:
            raise RuntimeError("The window has been removed")
        app._runtime.assert_thread()
        if self._built:
            return self.native
        if app.engine is None:
            app.build()
            return self.native
        from .renderer import render

        app._runtime.prepare(self)
        source = render(app, surface=self)
        context = QQmlContext(app.engine.rootContext(), app.engine)
        for node in self.walk():
            context.setContextProperty(f"n{node._uid}", node)
        compiler = QQmlComponent(app.engine)
        compiler.setData(source.encode(), QUrl("qrc:/aurora/Window.qml"))
        native = compiler.create(context)
        if native is None:
            errors = "\n".join(error.toString() for error in compiler.errors())
            shiboken6.delete(context)
            shiboken6.delete(compiler)
            raise RuntimeError(f"Could not create the window:\n{errors}")
        QQmlEngine.setObjectOwnership(native, QQmlEngine.ObjectOwnership.CppOwnership)
        QObject.setParent(native, app.native)
        native.setTransientParent(app.native)
        for node in self.walk():
            node._native = native if node is self else native.findChild(QObject, f"node_{node._uid}")
            if node.kind == "qml_component":
                node._qml_root = native.findChild(QObject, f"host_{node._uid}")
            node._built = True
        self._context = context
        self._qml_root = native
        shiboken6.delete(compiler)
        if app._layout_snapshot is not None:
            from .persistence import apply

            apply(app, app._layout_snapshot, scope=self)
        return native

    def open(self):
        if self._removed:
            raise RuntimeError("The window has been removed")
        if self._removing or self.application._closing:
            return self
        self.build()
        self.set(opened=True)
        self.native.raise_()
        self.native.requestActivate()
        return self

    def close(self):
        if self._removed:
            return False
        self.application._runtime.assert_thread()
        if self.native is not None and self.native.isVisible():
            return self.native.close()
        else:
            self.set(opened=False)
            return True

    @Slot(result=bool)
    def requestClose(self):
        return self.application._close_coordinator.request(self)

    def cancel_close(self):
        if self._removed:
            return False
        return self.application._close_coordinator.cancel(self)

    @Slot()
    def windowClosed(self):
        if self._removed:
            return
        self.set(opened=False)
        self._call_callback("close")

    def remove(self):
        if self._removed or self._removing:
            return
        app = self.application
        app._runtime.assert_thread()
        app._close_coordinator.cancel(self)
        self._removing = True
        nodes = list(self.walk())
        removed = set(nodes)
        for child in nodes:
            child.stop_animations()
        for target in app.walk():
            for name, (source, _) in tuple(target._bindings.items()):
                if target in removed or source in removed:
                    target.unbind(name)
        app._close_coordinator.force_close(self)
        # Fragments reference the window's theme through their own contexts.
        # Destroy them before the window deletes that theme object.
        for node in nodes:
            if node in app._runtime.fragments and node.native is not None:
                node.native.setVisible(False)
                node.native.setParentItem(None)
                node.native.deleteLater()
        if self.native is not None:
            self.native.deleteLater()
        for node in nodes:
            if node._context is not None and shiboken6.isValid(node._context):
                node._context.deleteLater()
            node._context = None
            node._native = None
            node._qml_root = None
            node._callbacks.clear()
            node._removed = True
            node._built = False
            if node in app._runtime.fragments:
                app._runtime.fragments.remove(node)
        app.children.remove(self)
        self.owner = None
        app._children_changed()
        self.deleteLater()

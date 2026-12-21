# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Incremental QML mounting; existing controls are never rebuilt to add a sibling."""

from PySide6.QtCore import QObject, QThread, QUrl
from PySide6.QtQml import QQmlComponent, QQmlContext, QQmlEngine
import shiboken6


class Runtime:
    containers = {
        "column",
        "row",
        "grid",
        "card",
        "scroll",
        "page",
        "dialog",
        "split",
        "toolbar",
        "collapsible",
        "tabs",
        "context_area",
        "dock_area",
        "dock_panel",
    }
    nonvisual = {
        "app",
        "window",
        "dialog",
        "menubar",
        "menu",
        "menu_separator",
        "action",
        "file_dialog",
        "folder_dialog",
        "color_dialog",
        "command_palette",
        "context_menu",
    }

    def __init__(self, app):
        self.app = app
        self.next_id = 0
        self.pending = []
        self.fragments = []
        self.scheduled = False
        self.flushing = False

    def assert_thread(self):
        if self.app._disposed:
            raise RuntimeError("The application has already been disposed")
        if QThread.currentThread() != self.app.thread():
            raise RuntimeError("Update the tree on the main thread; use App.call_soon().")

    def validate_parent(self, parent, child=None):
        self.assert_thread()
        if parent.kind not in self.containers:
            raise RuntimeError("Dynamic composition is supported in layouts and Tabs; build menus before starting.")
        if parent.kind == "tabs" and child is not None and child.kind != "page":
            raise TypeError("Tabs only accepts Page components")
        if child is not None and child.kind in self.nonvisual:
            raise TypeError("Only add visual components to this layout")

    def prepare(self, root):
        # walk() visits children after yielding their parent, including lazy pages.
        for node in root.walk():
            node._prepare()
        for node in root.walk():
            if node._uid is None:
                node._uid = self.next_id
                self.next_id += 1

    def enqueue(self, node):
        if node not in self.pending:
            self.pending.append(node)
        if not self.scheduled:
            self.scheduled = True
            self.app.call_soon(self.flush)

    def flush(self):
        self.assert_thread()
        if self.flushing:
            return
        self.scheduled = False
        self.flushing = True
        try:
            while self.pending:
                node = self.pending.pop(0)
                if node._removed or node._built or node.owner is None:
                    continue
                if not node.owner._built:
                    continue  # Its pending ancestor will include the whole subtree.
                try:
                    self.mount(node)
                except Exception:
                    if not node._removed and node.owner is not None:
                        node.remove()
                    raise
        finally:
            self.flushing = False

    def mount(self, node):
        from .renderer import render

        self.prepare(node)
        nodes = list(node.walk())
        if any(child.kind in self.nonvisual for child in nodes):
            raise TypeError("A dynamic fragment must contain only visual components")
        source = render(self.app, fragment=node)
        context = QQmlContext(self.app.engine.rootContext(), self.app.engine)
        host = node.owner
        while host.kind not in {"app", "window"}:
            host = host.owner
        ancestor = node.owner
        while ancestor is not None:
            if ancestor.kind == "dock_area":
                context.setContextProperty("dockHost", ancestor.native)
                break
            ancestor = ancestor.owner
        context.setContextProperty("window", host.native)
        context.setContextProperty("t", host.native.findChild(QObject, "aurora_theme"))
        ancestor = node.owner
        while ancestor is not None:
            context.setContextProperty(f"n{ancestor._uid}", ancestor)
            ancestor = ancestor.owner
        for child in nodes:
            context.setContextProperty(f"n{child._uid}", child)
        compiler = QQmlComponent(self.app.engine)
        compiler.setData(source.encode(), QUrl("qrc:/aurora/Fragment.qml"))
        native = compiler.create(context)
        if native is None:
            errors = "\n".join(error.toString() for error in compiler.errors())
            shiboken6.delete(context)
            shiboken6.delete(compiler)
            raise RuntimeError(f"Could not create the dynamic component:\n{errors}")
        QQmlEngine.setObjectOwnership(native, QQmlEngine.ObjectOwnership.CppOwnership)
        owner = node.owner
        native.setParent(owner.native)
        if owner.kind == "split":
            before = sum(sibling._built for sibling in owner.children[: owner.children.index(node)])
            owner.native.insertItem(before, native)
        else:
            body_name = (
                f"dock_slot_{node.get('area')}_{owner._uid}" if owner.kind == "dock_area" else f"body_{owner._uid}"
            )
            body = owner.native.findChild(QObject, body_name)
            if body is None:
                shiboken6.delete(native)
                shiboken6.delete(context)
                shiboken6.delete(compiler)
                raise RuntimeError("The destination layout was not found")
            native.setParentItem(body)
            # Keep Python order when replacing/inserting between existing items.
            for sibling in owner.children[owner.children.index(node) + 1 :]:
                if sibling._built and sibling.native is not None:
                    native.stackBefore(sibling._qml_root or sibling.native)
                    break
        for child in nodes:
            child._native = (
                native.findChild(QObject, f"node_{child._uid}")
                if child.kind == "qml_component" or child is not node
                else native
            )
            if child.kind == "qml_component":
                child._qml_root = native if child is node else native.findChild(QObject, f"host_{child._uid}")
            child._built = True
        node._qml_root = native
        node._context = context
        self.fragments.append(node)
        shiboken6.delete(compiler)

    def remove(self, node):
        self.validate_parent(node.owner)
        nodes = list(node.walk())
        removed = set(nodes)
        for child in nodes:
            child.stop_animations()
        for target in self.app.walk():
            for name, (source, _) in tuple(target._bindings.items()):
                if target in removed or source in removed:
                    target.unbind(name)
        native = node._qml_root or node.native
        if native is not None and shiboken6.isValid(native):
            native.setVisible(False)
            if node.owner.kind == "split":
                index = sum(sibling._built for sibling in node.owner.children[: node.owner.children.index(node)])
                node.owner.native.takeItem(index)
            native.setParentItem(None)
            native.deleteLater()
        for child in nodes:
            if child._context is not None and shiboken6.isValid(child._context):
                child._context.deleteLater()
                child._context = None
            if child in self.fragments:
                self.fragments.remove(child)
            child._callbacks.clear()
            child._qml_root = None
            child._native = None
            child._built = False
            child._removed = True
        owner = node.owner
        owner.children.remove(node)
        node.owner = None
        owner._children_changed()
        # Native UI is deleted before its QObject models and binding contexts.
        node.deleteLater()

    def dispose(self):
        # Native fragments are QObject children of the main QML scene. Let
        # QQmlApplicationEngine destroy that scene before its child contexts;
        # destroying their contexts separately can invalidate live QML bindings.
        self.pending.clear()
        self.fragments.clear()

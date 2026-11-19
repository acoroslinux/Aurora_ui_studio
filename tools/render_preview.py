# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Render the showcase without a display: /usr/bin/python3 tools/render_preview.py."""

import argparse
import os
from pathlib import Path
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QUICK_BACKEND", "software")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PySide6.QtCore import QTimer
from examples.showcase import create_app
import aurora_ui as ui


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("artifacts/v014"))
    parser.add_argument("--width", type=int, default=1200)
    parser.add_argument("--height", type=int, default=820)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    app = create_app()
    app.set(width=args.width, height=args.height)
    app.build()
    tabs = next(node for node in app.walk() if isinstance(node, ui.Tabs))
    dialog = next(node for node in app.walk() if isinstance(node, ui.Dialog) and node.get("title") == "New project")
    steps = [
        (0, "dark", "overview"),
        (0, "dark", "commands"),
        (0, "light", "commands-filtered"),
        (0, "dark", "commands-empty"),
        (1, "dark", "controls"),
        (2, "light", "settings"),
        (3, "dark", "resources"),
        (3, "light", "motion-expanded"),
        (4, "dark", "composition"),
        (4, "light", "route-detail"),
        (5, "dark", "data"),
        (5, "light", "inspector"),
        (5, "dark", "paging"),
        (5, "light", "paging-error"),
        (5, "dark", "paging-retried"),
        (5, "light", "paging-filtered"),
        (4, "dark", "documents"),
        (4, "light", "documents-reordered"),
        (4, "dark", "documents-confirm"),
        (4, "light", "documents-window-close"),
        (4, "dark", "documents-exit"),
        (3, "dark", "context-menus"),
        (3, "dark", "context-popup"),
        (3, "light", "context-protected"),
        (3, "light", "context-dropdown"),
        (3, "dark", "context-palette"),
        (5, "dark", "columns"),
        (5, "light", "columns-reordered"),
        (5, "dark", "columns-hidden"),
        (5, "light", "columns-restored"),
        (0, "dark", "dialog"),
    ]
    failed = []
    expected_count = len(steps)
    saved_paths = []

    def capture():
        if not steps:
            app.close()
            return
        index, theme, name = steps.pop(0)
        tabs.set(index=index)
        app.set(theme=theme)
        if name.startswith("commands"):
            palette = next(node for node in app.walk() if isinstance(node, ui.CommandPalette))
            palette.open()
            if name == "commands-filtered":
                palette.search("navigation")
            elif name == "commands-empty":
                palette.search("No match")
        if name == "motion-expanded":
            fold = next(node for node in app.walk() if node.get("name") == "motion_fold")
            fold.expand()
        if name == "composition":
            board = next(node for node in app.walk() if node.get("name") == "counter_board")
            board.add_counter()
            app.flush()
        if name == "route-detail":
            router = next(node for node in app.walk() if isinstance(node, ui.Router))
            router.go("/projects/42")
            app.flush()

            def reveal_route():
                scroll = next(node for node in app.walk() if node.get("name") == "composition_scroll")
                viewport = scroll.native.property("contentItem")
                viewport.setProperty(
                    "contentY", max(0, viewport.property("contentHeight") - viewport.property("height"))
                )

            QTimer.singleShot(80, reveal_route)
        if name == "data":
            tree = next(node for node in app.walk() if node.get("name") == "workspace_tree")
            tree.expand_all()
        if name == "inspector":
            window = next(node for node in app.windows if node.get("name") == "inspector")
            window.set(opened=True)
        if name.startswith("paging"):
            window = next(node for node in app.windows if node.get("name") == "paging")
            window.set(width=min(args.width, 1000), height=min(args.height, 720))
            window.open()
            demo = next(node for node in window.walk() if node.get("name") == "paging_demo")
            if name == "paging-error":
                demo.simulate_failure()
            elif name == "paging-retried":
                demo.model.load_more()
            elif name == "paging-filtered":
                demo.search.set(text="record 001")
                demo.refresh()
        if name == "dialog":
            dialog.open()
        if name.startswith("documents"):
            window = next(node for node in app.windows if node.get("name") == "documents")
            window.set(width=min(args.width, 1000), height=min(args.height, 740))
            window.open()
            demo = next(node for node in window.walk() if node.get("name") == "documents_demo")
            if name == "documents-reordered":
                demo.add_document("A new page created at runtime. Text in other documents stays intact.")
                app.flush()
                demo.title_input.set(text="Project notes")
                demo.rename_current()
                demo.move_current(-1)
            elif name == "documents-confirm":
                demo.documents[demo.tabs.current]["editor"].native.setProperty(
                    "text", "These changes have not been saved in this session yet."
                )
                demo.tabs.request_close(demo.tabs.get("index"))
            elif name in {"documents-window-close", "documents-exit"}:
                text = (
                    "This text is preserved if you keep editing in the window."
                    if name == "documents-window-close"
                    else "This text has not been saved before quitting the application."
                )
                demo.documents[demo.tabs.current]["editor"].native.setProperty("text", text)
                if name == "documents-window-close":
                    window.close()
                else:
                    app.close()
        if name.startswith("context-"):
            window = next(node for node in app.windows if node.get("name") == "context_menus")
            window.set(width=min(args.width, 1000), height=min(args.height, 720))
            window.open()
            demo = next(node for node in window.walk() if node.get("name") == "context_demo")
            if name in {"context-popup", "context-protected"}:
                identifier = 1 if name == "context-popup" else 2
                QTimer.singleShot(80, lambda: demo.menu.open_for(demo.records[identifier]["area"], 24, 36))
            elif name == "context-dropdown":
                demo.select_item(1)
                QTimer.singleShot(80, demo.menu_button.native.clicked.emit)
            elif name == "context-palette":
                demo.palette.open()
        if name.startswith("columns"):
            window = next(node for node in app.windows if node.get("name") == "columns")
            window.set(width=min(args.width, 1000), height=min(args.height, 720))
            window.open()
            demo = next(node for node in window.walk() if node.get("name") == "columns_demo")

            def prepare_columns():
                if name == "columns-reordered":
                    demo.table.set(column_order=[1, 5, 0, 3, 4, 2])
                    demo.table.sort(3, descending=True)
                elif name == "columns-hidden":
                    demo.table.set(hidden_columns=[0, 2])
                    demo.menu.open_for(demo.column_picker, 0, 42)
                elif name == "columns-restored":
                    demo.menu.close()
                    demo.reset_columns()

            QTimer.singleShot(80, prepare_columns)
        QTimer.singleShot(200, lambda: save(name))

    def save(name, attempt=0):
        path = args.output / f"{name}.png"
        target = app.native
        if name == "inspector":
            target = next(node for node in app.windows if node.get("name") == "inspector").native
        if name.startswith("paging"):
            window = next(node for node in app.windows if node.get("name") == "paging")
            demo = next(node for node in window.walk() if node.get("name") == "paging_demo")
            if demo.model.status["loading"] and attempt < 100:
                QTimer.singleShot(50, lambda: save(name, attempt + 1))
                return
            if demo.model.status["loading"]:
                failed.append(path)
            target = window.native
        if name.startswith("documents"):
            target = next(node for node in app.windows if node.get("name") == "documents").native
        if name.startswith("context-"):
            target = next(node for node in app.windows if node.get("name") == "context_menus").native
        if name.startswith("columns"):
            target = next(node for node in app.windows if node.get("name") == "columns").native
        if not target.grabWindow().save(str(path)):
            failed.append(path)
        else:
            saved_paths.append(path)
        print(path)
        if name.startswith("commands"):
            next(node for node in app.walk() if isinstance(node, ui.CommandPalette)).close()
        if name == "dialog":
            dialog.close()
        if name == "inspector":
            next(node for node in app.windows if node.get("name") == "inspector").close()
        if name.startswith("paging"):
            next(node for node in app.windows if node.get("name") == "paging").close()
        if name.startswith("documents"):
            window = next(node for node in app.windows if node.get("name") == "documents")
            demo = next(node for node in window.walk() if node.get("name") == "documents_demo")
            if demo.confirmation.get("opened"):
                demo.confirmation.native.reject()
            demo.save_current()
            window.close()
        if name.startswith("context-"):
            window = next(node for node in app.windows if node.get("name") == "context_menus")
            demo = next(node for node in window.walk() if node.get("name") == "context_demo")
            demo.menu.close()
            demo.palette.close()
            window.close()
        if name.startswith("columns"):
            window = next(node for node in app.windows if node.get("name") == "columns")
            next(node for node in window.walk() if node.get("name") == "columns_demo").menu.close()
            window.close()
        QTimer.singleShot(40, capture)

    QTimer.singleShot(100, capture)
    try:
        app.qt_app.exec()
    finally:
        app.dispose()
    return bool(failed) or len(saved_paths) != expected_count


if __name__ == "__main__":
    raise SystemExit(main())

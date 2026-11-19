# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Render integrated features in dark/light themes, also with a floating panel."""

import argparse
import os
from pathlib import Path
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QUICK_BACKEND", "software")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PySide6.QtCore import QObject, QTimer
from examples.workbench import create_app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("artifacts/v014-workbench"))
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=860)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    app = create_app()
    app.set(width=args.width, height=args.height)
    app.build()
    demo = next(node for node in app.walk() if node.get("name") == "workbench_demo")
    steps = ["overview", "filtered", "pie", "line", "floating", "restored"]
    failed = []

    def step():
        if not steps:
            app.close()
            return
        name = steps.pop(0)
        if name == "filtered":
            demo.minimum.set(value=20)
            demo.maximum.set(value=55)
            demo.active_only.set(checked=True)
            demo.apply_filters()
            app.set(theme="light")
        elif name == "pie":
            demo.chart_picker.set(index=2)
            demo.refresh_charts()
            app.set(theme="dark")
        elif name == "line":
            demo.clear_filters()
            demo.chart_picker.set(index=1)
            demo.refresh_charts()
            app.set(theme="light")
        elif name == "floating":
            demo.table_panel.detach()
            demo.table.set(column_order=[1, 2, 3, 4, 5, 6, 7, 8, 0])
            demo.table.edit(0, 4, 45)
        elif name == "restored":
            demo.table_panel.dock("center")
            demo.workspace.restore_layout(demo.initial_layout)
            demo.history.undo()
            app.set(theme="dark")
        QTimer.singleShot(200, lambda: save(name))

    def save(name):
        target = app.native if name != "floating" else demo.table_panel.native.findChild(QObject, "aurora_dock_window")
        path = args.output / (name + ".png")
        if not target.grabWindow().save(str(path)):
            failed.append(path)
        print(path)
        QTimer.singleShot(30, step)

    QTimer.singleShot(120, step)
    try:
        app.qt_app.exec()
    finally:
        app.dispose()
    return bool(failed)


if __name__ == "__main__":
    raise SystemExit(main())

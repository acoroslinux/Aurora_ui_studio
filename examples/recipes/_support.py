# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Shared command-line runner for the documentation recipes."""

import argparse
import os
from pathlib import Path
import sys

# Allows running recipes directly from a source checkout. Installed examples use
# the installed library when no sibling src directory exists.
_source = Path(__file__).resolve().parents[2] / "src"
if _source.is_dir():
    sys.path.insert(0, str(_source))


def launch(factory):
    parser = argparse.ArgumentParser(description=factory.__doc__)
    parser.add_argument("--smoke-test", action="store_true", help="Build and close without saving preferences")
    parser.add_argument("--screenshot", type=Path, help="Save a preview and exit")
    args = parser.parse_args()
    preview = args.smoke_test or args.screenshot is not None
    if preview:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        os.environ.setdefault("QT_QUICK_BACKEND", "software")
    app = factory(smoke=preview)
    if not preview:
        return app.run()
    try:
        from PySide6.QtCore import QEventLoop, QTimer

        app.build()
        loop = QEventLoop()
        QTimer.singleShot(250, loop.quit)
        loop.exec()
        if args.screenshot:
            args.screenshot.parent.mkdir(parents=True, exist_ok=True)
            if not app.native.grabWindow().save(str(args.screenshot)):
                raise RuntimeError("Could not save screenshot")
    finally:
        app.dispose()
    return 0

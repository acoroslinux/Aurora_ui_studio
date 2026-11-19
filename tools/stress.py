# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Exercise repeated model/view/composition lifetimes with bounded memory checks."""

import argparse
import gc
import json
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QUICK_BACKEND", "software")


def rss():
    for line in Path("/proc/self/status").read_text().splitlines():
        if line.startswith("VmRSS:"):
            return int(line.split()[1]) * 1024
    raise RuntimeError("Linux current RSS could not be measured")


def stress(iterations=100, rows=10000, max_growth_mb=64):
    import aurora_ui as ui
    from PySide6.QtCore import QCoreApplication, QEvent, QEventLoop, QTimer
    from PySide6.QtGui import QGuiApplication
    from PySide6.QtQuickControls2 import QQuickStyle

    QQuickStyle.setStyle("Basic")
    qt = QGuiApplication.instance() or QGuiApplication([])
    samples = []
    started = time.monotonic()
    for iteration in range(iterations):
        app = ui.App(reduced_motion=True)
        model = ui.TableModel(
            ["ID", "Name", "Quantity"],
            [[i, f"Product {i}", i % 100] for i in range(rows)],
            types=[int, str, int],
            parent=app,
        )
        with app:
            with ui.Column(fill_height=True) as layout:
                table = ui.DataTable(model=model, editable=True, fill_height=True)
        try:
            app.build()
            table.filter("Product 1")
            table.sort(2, descending=True)
            table.edit(1, 2, 42)
            card = ui.Card(parent=layout)
            ui.Input(parent=card, text="Temporary field")
            app.flush()
            card.remove()
            app.flush()
            loop = QEventLoop()
            QTimer.singleShot(10, loop.quit)
            loop.exec()
        finally:
            app.dispose()
        del table, model, card, layout, app
        gc.collect()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        qt.processEvents()
        samples.append(rss())
        if (iteration + 1) % 10 == 0:
            print(f"{iteration + 1}/{iterations} lifecycle cycles completed", flush=True)
    warmup = min(10, iterations // 3)
    growth = max(0, max(samples[warmup:]) - min(samples[warmup:]))
    return dict(
        iterations=iterations,
        rows=rows,
        backend=qt.platformName(),
        seconds=round(time.monotonic() - started, 2),
        rss_samples_bytes=samples,
        post_warmup_growth_bytes=growth,
        max_growth_mb=max_growth_mb,
        passed=growth <= max_growth_mb * 1024 * 1024,
        scope="Bounded repeated-lifetime test; does not replace prolonged interactive/production use.",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iterations", type=int, default=100)
    parser.add_argument("--rows", type=int, default=10000)
    parser.add_argument("--max-growth-mb", type=float, default=64)
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts/quality/stress.json")
    args = parser.parse_args()
    if not 10 <= args.iterations <= 10000 or not 100 <= args.rows <= 1000000 or args.max_growth_mb <= 0:
        parser.error("Use 10–10,000 iterations, 100–1,000,000 rows and a positive memory budget")
    report = stress(args.iterations, args.rows, args.max_growth_mb)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({key: value for key, value in report.items() if key != "rss_samples_bytes"}, indent=2))
    return not report["passed"]


if __name__ == "__main__":
    raise SystemExit(main())

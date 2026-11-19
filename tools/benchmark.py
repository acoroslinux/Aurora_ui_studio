# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Measure reproducible workloads; thresholds require an explicit local baseline."""

import argparse
import gc
import json
import os
from pathlib import Path
import platform
import resource
import statistics
import sys
import tempfile
import time
import tracemalloc

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QUICK_BACKEND", "software")
sys.path.insert(0, str(ROOT / "src"))


def benchmark(rows=100000, iterations=3, trace_memory=False):
    import aurora_ui as ui
    from PySide6.QtCore import QEventLoop, QTimer, qVersion
    from PySide6.QtGui import QGuiApplication
    from PySide6.QtQuickControls2 import QQuickStyle

    QQuickStyle.setStyle("Basic")
    qt = QGuiApplication.instance() or QGuiApplication([])
    results = {
        name: []
        for name in ("model_seconds", "build_seconds", "filter_seconds", "sort_seconds", "chart_export_seconds")
    }
    if trace_memory:
        tracemalloc.start()
    for iteration in range(iterations):
        app = ui.App(reduced_motion=True)
        start = time.perf_counter()
        model = ui.TableModel(
            ["ID", "Name", "Stock"],
            [[i, f"Product {i:06}", i % 100] for i in range(rows)],
            types=[int, str, int],
            parent=app,
        )
        results["model_seconds"].append(time.perf_counter() - start)
        with app:
            with ui.Column(fill_height=True):
                table = ui.DataTable(model=model, fill_height=True, column_widths=[100, 250, 120])
                chart = ui.Chart(series=[{"name": "Load", "values": [i % 100 for i in range(500)]}], height=200)
        try:
            start = time.perf_counter()
            app.build()
            results["build_seconds"].append(time.perf_counter() - start)
            loop = QEventLoop()
            QTimer.singleShot(40, loop.quit)
            loop.exec()
            start = time.perf_counter()
            table.filter("Product 000")
            results["filter_seconds"].append(time.perf_counter() - start)
            table.filter("")
            start = time.perf_counter()
            table.sort(2, descending=True)
            results["sort_seconds"].append(time.perf_counter() - start)
            with tempfile.TemporaryDirectory(prefix="aurora-bench-") as directory:
                start = time.perf_counter()
                chart.export_png(Path(directory) / "chart.png")
                results["chart_export_seconds"].append(time.perf_counter() - start)
        finally:
            app.dispose()
            del table, chart, model, app
            gc.collect()
            qt.processEvents()
    peak = None
    if trace_memory:
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
    return dict(
        environment=dict(
            python=platform.python_version(),
            qt=qVersion(),
            system=platform.system(),
            machine=platform.machine(),
            backend=qt.platformName(),
            memory_tracing=trace_memory,
        ),
        workload=dict(rows=rows, iterations=iterations, chart_points=500),
        medians={key: statistics.median(value) for key, value in results.items()},
        samples=results,
        python_peak_bytes=peak,
        process_peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--trace-memory", action="store_true", help="Trace Python allocations; timings include instrumentation overhead"
    )
    parser.add_argument("--rows", type=int, default=100000)
    parser.add_argument("--iterations", type=int, default=3)
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts/quality/benchmarks.json")
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--max-regression", type=float, default=0.35)
    args = parser.parse_args()
    if not 100 <= args.rows <= 1000000 or not 1 <= args.iterations <= 20:
        parser.error("Use 100–1,000,000 rows and 1–20 iterations")
    result = benchmark(args.rows, args.iterations, args.trace_memory)
    failed = False
    if args.baseline:
        baseline = json.loads(args.baseline.read_text())
        if baseline["environment"] != result["environment"] or baseline["workload"] != result["workload"]:
            parser.error("Baseline environment and workload must match; do not compare unrelated machines")
        result["regressions"] = {key: value / baseline["medians"][key] - 1 for key, value in result["medians"].items()}
        failed = any(value > args.max_regression for value in result["regressions"].values())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))
    return failed


if __name__ == "__main__":
    raise SystemExit(main())

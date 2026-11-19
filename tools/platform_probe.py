# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Exercise a real Qt platform plugin, keyboard, accessibility and high-DPI output."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def probe(output: Path, theme: str):
    sys.path.insert(0, str(ROOT / "src"))
    import aurora_ui as ui
    from PySide6.QtCore import QCoreApplication, QEvent, QEventLoop, QTimer, Qt, qInstallMessageHandler, qVersion
    from PySide6.QtGui import QAccessible, QKeyEvent

    logs = []
    previous = qInstallMessageHandler(lambda kind, context, text: logs.append(text))
    app = ui.App(
        title="Aurora platform verification",
        width=960,
        height=720,
        min_width=640,
        min_height=480,
        theme=theme,
        reduced_motion=True,
        font_family="DejaVu Sans",
    )
    hits = []
    with app:
        with ui.Column(padding=24, fill_height=True):
            ui.Text("Aurora component laboratory", size=26, weight="bold")
            ui.Text("Keyboard, contrast, native accessibility and display scaling.", muted=True)
            with ui.Row(fill_width=True):
                field = ui.Input(name="probe_input", placeholder="Your name", accessible_name="Your name")
                button = ui.Button("Apply", fill_width=False, on_click=lambda: hits.append(True))
                ui.Switch(text="Enabled", checked=True)
            with ui.Row(fill_width=True):
                ui.Select(items=["First choice", "Second choice"], accessible_name="Choice")
                ui.SpinBox(value=5, accessible_name="Quantity")
                ui.IconButton("search", label="Search")
            with ui.Row(fill_width=True):
                ui.Badge("Available", tone="success")
                ui.Badge("Needs attention", tone="warning")
                ui.Badge("Error state", tone="error")
            model = ui.TableModel(["Name", "Quantity"], [["Keyboard", 12], ["Monitor", 8]], parent=app)
            ui.DataTable(
                name="probe_table",
                model=model,
                editable=True,
                fill_height=True,
                min_height=120,
                accessible_name="Products",
            )
            chart = ui.Chart(
                title="Quarterly stock",
                height=200,
                series=[{"name": "Units", "values": [8, 12, 16]}],
                categories=["Jan", "Feb", "Mar"],
            )

    def pump(ms=50):
        loop = QEventLoop()
        QTimer.singleShot(ms, loop.quit)
        loop.exec()

    def key(code, text=""):
        for kind in (QEvent.Type.KeyPress, QEvent.Type.KeyRelease):
            QCoreApplication.sendEvent(app.native, QKeyEvent(kind, code, Qt.KeyboardModifier.NoModifier, text))

    try:
        app.build()
        pump(120)
        QAccessible.setActive(True)
        assert field.focus(), "Input could not receive focus"
        key(Qt.Key.Key_A, "A")
        assert field.get("text") == "A", "Keyboard text did not reach the input"
        key(Qt.Key.Key_Tab, "\t")
        assert button.native.property("activeFocus"), "Tab did not advance to the button"
        key(Qt.Key.Key_Space, " ")
        assert hits == [True], "Space did not activate the button exactly once"
        accessible = QAccessible.queryAccessibleInterface(field.native)
        assert accessible is not None, "Input has no native accessibility interface"
        assert accessible.text(QAccessible.Text.Name) == "Your name", "Accessible name was lost"
        assert accessible.state().focusable, "Input is not accessible as focusable"
        assert chart.focus()
        key(Qt.Key.Key_Right)
        key(Qt.Key.Key_Return, "\r")
        assert chart.get("point_index") == 0, "Chart keyboard navigation failed"
        field.set(text="")
        button.focus()
        pump()
        output.mkdir(parents=True, exist_ok=True)
        image = output / f"{theme}.png"
        assert app.native.grabWindow().save(str(image)), "Screenshot could not be saved"
        screens = app.qt_app.screens()
        transfer = None
        if len(screens) > 1:
            app.native.setScreen(screens[1])
            pump()
            transfer = app.native.screen() is screens[1]
        from PySide6.QtGui import QFontInfo

        report = dict(
            platform=app.qt_app.platformName(),
            qt=qVersion(),
            scale=app.native.devicePixelRatio(),
            font=QFontInfo(app.native.property("font")).family(),
            screens=len(screens),
            screen_transfer=transfer,
            keyboard=True,
            accessible_name=accessible.text(QAccessible.Text.Name),
            chart_keyboard=True,
            palette_issues=app.audit_accessibility(),
            image=str(image),
            errors=[
                line
                for line in logs
                if "qrc:/aurora/" in line or "ReferenceError" in line or "Error incubating" in line
            ],
        )
        assert not report["errors"], report["errors"]
        (output / f"{theme}.json").write_text(json.dumps(report, indent=2) + "\n")
        return report
    finally:
        app.dispose()
        qInstallMessageHandler(previous)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend", choices=["offscreen", "xcb", "wayland"], default="offscreen")
    parser.add_argument("--scales", default="1,1.25,1.5,2")
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts/quality/platform")
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--theme", choices=["light", "dark"], default="dark")
    args = parser.parse_args()
    if args.worker:
        print(json.dumps(probe(args.output, args.theme)))
        return 0
    reports = []
    for scale in args.scales.split(","):
        value = float(scale)
        if not 0.5 <= value <= 4:
            parser.error("Scale must be between 0.5 and 4")
        for theme in ("dark", "light"):
            destination = args.output / args.backend / scale
            env = dict(
                os.environ,
                QT_QPA_PLATFORM=args.backend,
                QT_QUICK_BACKEND="software",
                QT_SCALE_FACTOR=scale,
                QT_ACCESSIBILITY="1",
            )
            result = subprocess.run(
                [
                    sys.executable,
                    str(Path(__file__).resolve()),
                    "--worker",
                    "--theme",
                    theme,
                    "--output",
                    str(destination),
                ],
                env=env,
                text=True,
                capture_output=True,
                timeout=40,
            )
            if result.returncode:
                print(result.stdout + result.stderr, file=sys.stderr)
                return result.returncode
            report = json.loads(result.stdout.strip().splitlines()[-1])
            if report["platform"] != args.backend or abs(report["scale"] - value) > 0.01:
                raise RuntimeError("Qt used an unexpected platform or scale")
            reports.append(report)
            print(f"{args.backend} {scale}× {theme}: keyboard, chart, accessibility and capture passed")
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / f"{args.backend}-summary.json").write_text(json.dumps(reports, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

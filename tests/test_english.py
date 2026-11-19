# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""English defaults remain independent of the host locale and sample searches work."""

import csv
import pytest
from PySide6.QtCore import QLocale
import aurora_ui as ui
from tests.test_data_windows import messages as messages
from tests.test_columns import pump


def test_english_defaults_and_qt_dialogs_on_non_english_host(qt, messages):
    previous = QLocale()
    QLocale.setDefault(QLocale(QLocale.Language.Portuguese))
    app = ui.App()
    try:
        with app:
            with ui.Column():
                field = ui.Input(required=True)
            dialog = ui.Dialog()
            file = ui.FileDialog()
            folder = ui.FolderDialog()
            color = ui.ColorDialog()
            palette = ui.CommandPalette()
        app.build()
        assert QLocale().language() == QLocale.Language.English
        assert dialog.get("accept_text") == "Confirm" and dialog.get("cancel_text") == "Cancel"
        assert file.get("title") == "Select file" and file.get("filters") == ["All files (*)"]
        assert folder.get("title") == "Select folder" and color.get("title") == "Choose color"
        assert all(not picker.get("native") for picker in (file, folder, color))
        assert palette.get("placeholder") == "Search commands…"
        assert not field.validate() and field.get("error") == "This field is required."
        with pytest.raises(TypeError, match="unknown properties"):
            field.set(unsupported=True)
    finally:
        app.dispose()
        QLocale.setDefault(previous)


def test_english_showcase_command_opens_workbench_and_exports_headers(qt, messages, tmp_path):
    from examples.showcase import create_app

    app = create_app()
    try:
        app.build()
        palette = next(node for node in app.walk() if node.get("name") == "main_commands")
        palette.open()
        palette.search("professional workbench")
        assert len(palette.results) == 1
        assert palette.results[0]["text"] == "Professional workbench…"
        assert palette.activate(0)
        pump(100)
        host = next(window for window in app.windows if window.get("name") == "workbench")
        assert host.native.isVisible()
        demo = next(node for node in host.walk() if node.get("name") == "workbench_demo")
        output = tmp_path / "products.csv"
        demo.table.export_csv(output)
        with output.open(encoding="utf-8", newline="") as stream:
            rows = list(csv.reader(stream))
        assert rows[0] == ["ID", "Product", "Active", "Status", "Stock", "Progress", "Image", "Action", "Date"]
        assert rows[1][3] == "In progress"
        demo.table.edit(0, 4, 55)
        assert demo.undo_action.get("text") == "Undo: Edit Stock"
        host.close()
    finally:
        app.dispose()

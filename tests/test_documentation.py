# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Validate the offline portal and exercise the examples it teaches."""

import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import zipfile

import pytest

ROOT = Path(__file__).resolve().parents[1]
RECIPES = ROOT / "examples/recipes"


@pytest.fixture(scope="module")
def portal(tmp_path_factory):
    pytest.importorskip("markdown")
    pytest.importorskip("pygments")
    from tools.build_docs import build

    return build(tmp_path_factory.mktemp("documentation") / "site")


def test_portal_links_reference_search_and_downloads(portal):
    from tools.check_docs import check
    import aurora_ui as ui

    assert not check(portal)
    metadata = json.loads((portal / "build-info.json").read_text())
    assert metadata["exports"] == sorted(ui.__all__)
    from tools.docs_catalog import PROPERTY_HELP, USAGE
    from tools.build_docs import defaults_for

    assert set(USAGE) == set(ui.__all__)
    for name in ui.__all__:
        cls = getattr(ui, name)
        if isinstance(cls, type):
            assert defaults_for(cls).keys() <= PROPERTY_HELP.keys()
    textarea = (portal / "_sources/reference/textarea.md").read_text()
    events = textarea.split("## Events", 1)[1].split("\n## ", 1)[0]
    assert "`on_input`" in events and "`on_submit`" not in events
    index = (portal / "index.html").read_text()
    assert 'lang="en"' in index
    assert "search-dialog" in index and "Skip to content" in index
    search = (portal / "assets/search-index.js").read_text()
    assert "DataTable" in search and "validation" in search
    with zipfile.ZipFile(portal / "downloads/aurora-recipes.zip") as archive:
        assert "_support.py" in archive.namelist()
        assert "forms.py" in archive.namelist()
        assert not any("inventory" in name for name in archive.namelist())
    with zipfile.ZipFile(portal.parent / f"aurora-ui-docs-{ui.__version__}.zip") as archive:
        assert "index.html" in archive.namelist()
        assert "assets/search-index.js" in archive.namelist()
        assert "reference/datatable.html" in archive.namelist()


def test_builder_refuses_to_replace_user_directory(tmp_path):
    pytest.importorskip("markdown")
    from tools.build_docs import build

    (tmp_path / "important.txt").write_text("Keep this file")
    with pytest.raises(ValueError, match="unrecognized"):
        build(tmp_path)
    assert (tmp_path / "important.txt").read_text() == "Keep this file"


def load_recipe(name):
    # Recipes are standalone scripts, deliberately not an installed Python package.
    sys.path.insert(0, str(RECIPES))
    try:
        spec = importlib.util.spec_from_file_location("recipe_" + name, RECIPES / (name + ".py"))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.remove(str(RECIPES))


@pytest.mark.parametrize(
    "name",
    [
        "hello",
        "forms",
        "data_table",
        "background_tasks",
        "navigation",
        "appearance",
        "charts",
        "paging",
        "project_dashboard",
    ],
)
def test_recipe_builds_without_qml_errors_or_preference_writes(name, tmp_path):
    env = dict(
        os.environ,
        QT_QPA_PLATFORM="offscreen",
        QT_QUICK_BACKEND="software",
        XDG_CONFIG_HOME=str(tmp_path / "config"),
        PYTHONDONTWRITEBYTECODE="1",
    )
    result = subprocess.run(
        [sys.executable, str(RECIPES / (name + ".py")), "--smoke-test"],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        timeout=25,
    )
    assert result.returncode == 0, result.stderr
    assert not any(
        error in result.stderr for error in ("TypeError", "ReferenceError", "failed to load", "Error incubating")
    )
    assert not (tmp_path / "config").exists()


def test_form_recipe_validation_and_feedback(qt):
    app = load_recipe("forms").build_app(smoke=True)
    try:
        import aurora_ui as ui

        form = next(node for node in app.walk() if isinstance(node, ui.Form))
        app.build()
        button = next(node for node in app.walk() if node.kind == "button")
        summary = next(node for node in app.walk() if node.kind == "alert")
        button.emit_event("click")
        assert summary.get("tone") == "error"
        fields = {node.get("name"): node for node in form.walk() if node.kind == "input"}
        fields["full_name"].set(text="Alex Morgan")
        fields["email"].set(text="alex@example.com")
        button.emit_event("click")
        assert summary.get("tone") == "success"
        assert form.values["full_name"] == "Alex Morgan"
    finally:
        app.dispose()


def test_table_recipe_validates_edits_and_tracks_undo(qt):
    app = load_recipe("data_table").build_app(smoke=True)
    try:
        import aurora_ui as ui

        table = next(node for node in app.walk() if node.kind == "data_table")
        history = app.findChild(ui.UndoStack)
        app.build()
        before = table.source_model.row(0)[1]
        assert not table.edit(0, 1, -1)
        assert table.source_model.row(0)[1] == before
        assert table.edit(0, 1, 25)
        assert table.source_model.row(0)[1] == 25
        history.undo()
        assert table.source_model.row(0)[1] == before
        history.redo()
        assert table.source_model.row(0)[1] == 25
        table.filter("keyboard")
        assert table.qt_model.rowCount() == 1
    finally:
        app.dispose()


def test_background_recipe_delivers_on_ui_thread(qt):
    from PySide6.QtCore import QEventLoop, QTimer

    app = load_recipe("background_tasks").build_app(smoke=True)
    try:
        app.build()
        button = next(node for node in app.walk() if node.kind == "button")
        button.emit_event("click")
        assert not button.get("enabled")
        loop = QEventLoop()
        QTimer.singleShot(500, loop.quit)
        loop.exec()
        assert button.get("enabled")
        assert any(node.kind == "text" and node.get("text").startswith("Report total:") for node in app.walk())
    finally:
        app.dispose()

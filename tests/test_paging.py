# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Background paging, model/view integration and stale request lifetime."""

from threading import Event, get_ident
import time
import pytest

pytest.importorskip("PySide6")
from PySide6.QtCore import QObject, Qt, qInstallMessageHandler
import aurora_ui as ui


def until(qt, predicate, timeout=3):
    deadline = time.monotonic() + timeout
    while not predicate() and time.monotonic() < deadline:
        qt.processEvents()
        time.sleep(0.002)
    assert predicate(), "Timed out waiting for the asynchronous page"


@pytest.fixture
def scene(qt):
    logs = []
    previous = qInstallMessageHandler(lambda kind, context, text: logs.append(text))
    app = ui.App()
    with app:
        layout = ui.Column(fill_height=True)
    yield app, layout
    app.dispose()
    qInstallMessageHandler(previous)
    assert not [m for m in logs if "qrc:/aurora/" in m or "ReferenceError" in m or "TypeError" in m]


def test_paging_runs_provider_off_thread_and_appends_validated_rows(scene, qt, tmp_path):
    app, layout = scene
    threads, requests, loaded = [], [], []

    def loader(request):
        threads.append(get_ident())
        requests.append(request)
        return ui.PageResult([[str(i)] for i in range(request.offset, min(7, request.offset + request.limit))], total=7)

    model = ui.PagedTableModel(["Value"], loader, app=app, page_size=3, types=[int], auto_fetch=False)
    model.pageLoaded.connect(lambda offset, count: loaded.append((offset, count)))
    future = model.load_more()
    assert future is not None and model.status["loading"]
    assert model.load_more() is None
    until(qt, lambda: not model.status["loading"])
    assert model.rows == [[0], [1], [2]]
    model.load_more()
    until(qt, lambda: model.rowCount() == 6)
    model.load_more()
    until(qt, lambda: not model.status["has_more"])
    assert model.status["total"] == 7
    assert [r.offset for r in requests] == [0, 3, 6]
    assert loaded == [(0, 3), (3, 3), (6, 1)]
    assert all(thread != get_ident() for thread in threads)
    assert model.load_more() is None
    path = tmp_path / "loaded.csv"
    model.export_csv(path)
    assert len(path.read_text().splitlines()) == 8


def test_unknown_total_short_page_and_empty_terminal_page(scene, qt):
    app, layout = scene
    pages = [[[1], [2]], [[3]], []]
    model = ui.PagedTableModel(["Value"], lambda request: pages.pop(0), app=app, page_size=2, auto_fetch=False)
    model.load_more()
    until(qt, lambda: model.rowCount() == 2)
    assert model.status["total"] is None and model.status["has_more"]
    model.load_more()
    until(qt, lambda: not model.status["has_more"])
    assert model.status["total"] == 3
    other = ui.PagedTableModel(["Value"], lambda request: [], app=app, auto_fetch=False)
    other.load_more()
    until(qt, lambda: not other.status["loading"])
    assert other.status["total"] == 0 and not other.status["has_more"]


def test_cursor_paging_advances_opaque_cursor_and_restarts_on_reload(scene, qt):
    app, layout = scene
    requests = []

    def loader(request):
        requests.append(request)
        if request.cursor is None:
            return ui.PageResult([["first"]], next_cursor={"after": "a"})
        if request.cursor == {"after": "a"}:
            return ui.PageResult([["second"]], next_cursor="opaque-b")
        return ui.PageResult([["third"]])

    model = ui.PagedTableModel(["Value"], loader, app=app, page_size=1, auto_fetch=False)
    model.load_more()
    until(qt, lambda: model.rowCount() == 1)
    assert model.status["cursor_paged"] is True
    model.load_more()
    until(qt, lambda: model.rowCount() == 2)
    model.load_more()
    until(qt, lambda: not model.status["loading"] and not model.status["has_more"])

    assert model.rows == [["first"], ["second"], ["third"]]
    assert [request.cursor for request in requests] == [None, {"after": "a"}, "opaque-b"]
    assert [request.offset for request in requests] == [0, 1, 2]

    model.reload(query={"filter": "new"})
    until(qt, lambda: model.rowCount() == 1)
    assert requests[-1].cursor is None
    assert requests[-1].query == {"filter": "new"}


def test_cursor_paging_rejects_repeated_cursor_and_non_json_cursors(scene, qt):
    app, layout = scene
    model = ui.PagedTableModel(
        ["Value"],
        lambda request: ui.PageResult([[request.offset]], next_cursor="same"),
        app=app,
        page_size=1,
        auto_fetch=False,
    )
    model.load_more()
    until(qt, lambda: model.rowCount() == 1)
    model.load_more()
    until(qt, lambda: bool(model.status["error"]))
    assert model.rows == [[0]]
    assert "repeated cursor" in model.status["error"]

    invalid = ui.PagedTableModel(
        ["Value"],
        lambda request: ui.PageResult([[1]], next_cursor=object()),
        app=app,
        auto_fetch=False,
    )
    invalid.load_more()
    until(qt, lambda: bool(invalid.status["error"]))
    assert "cursor must be a finite JSON value" in invalid.status["error"]


def test_max_pages_evicts_old_rows_without_reusing_offsets(scene, qt):
    app, layout = scene
    requests = []

    def loader(request):
        requests.append(request.offset)
        return ui.PageResult(
            [[value] for value in range(request.offset, min(8, request.offset + request.limit))], total=8
        )

    model = ui.PagedTableModel(
        ["Value"], loader, app=app, page_size=2, max_pages=2, auto_fetch=False
    )
    for expected in (2, 4, 6):
        model.load_more()
        until(qt, lambda expected=expected: model.status["loaded"] == expected and not model.status["loading"])
    assert requests == [0, 2, 4]
    assert model.rows == [[2], [3], [4], [5]]
    assert model.status["loaded"] == 6
    assert model.status["retained"] == 4
    assert model.rowCount() == 4

    model.reload(query={"fresh": True})
    until(qt, lambda: model.status["loaded"] == 2 and not model.status["loading"])
    assert requests[-1] == 0
    assert model.rows == [[0], [1]]
    assert model.status["retained"] == 2


def test_max_pages_validation_and_unbounded_default(scene):
    app, layout = scene
    for value in (0, -1, True, 1.5, 10_001):
        with pytest.raises(ValueError, match="max_pages"):
            ui.PagedTableModel(["Value"], lambda request: [], app=app, max_pages=value)
    unbounded = ui.PagedTableModel(["Value"], lambda request: [], app=app, auto_fetch=False)
    assert unbounded.status["max_pages"] is None


def test_failure_keeps_previous_rows_and_retries_the_same_offset(scene, qt):
    app, layout = scene
    attempts = []

    def loader(request):
        attempts.append(request.offset)
        if len(attempts) == 2:
            raise OSError("Connection unavailable")
        return [[request.offset]]

    model = ui.PagedTableModel(["Value"], loader, app=app, page_size=1)
    failures = []
    model.loadFailed.connect(failures.append)
    model.load_more()
    until(qt, lambda: model.rowCount() == 1)
    model.load_more()
    until(qt, lambda: bool(model.status["error"]))
    assert model.rows == [[0]] and not model.canFetchMore()
    assert failures == ["Connection unavailable"]
    model.load_more()
    until(qt, lambda: model.rowCount() == 2)
    assert attempts == [0, 1, 1]
    assert not model.status["error"]


def test_cancel_pauses_and_ignores_a_late_success(scene, qt):
    app, layout = scene
    started, release = Event(), Event()
    attempts = []

    def loader(request):
        attempts.append(request.offset)
        if len(attempts) == 1:
            started.set()
            release.wait(3)
        return [[request.offset]]

    model = ui.PagedTableModel(["Value"], loader, app=app, page_size=1)
    try:
        old = model.load_more()
        until(qt, started.is_set)
        model.cancel()
        assert model.status["paused"] and not model.canFetchMore()
        model.load_more()
        until(qt, lambda: model.rowCount() == 1)
        release.set()
        until(qt, old.done)
        qt.processEvents()
        assert model.rows == [[0]] and not model.status["paused"]
    finally:
        release.set()


def test_reload_rejects_old_responses_and_copies_query(scene, qt):
    app, layout = scene
    started, release = Event(), Event()

    def loader(request):
        if request.query["term"] == "old":
            started.set()
            release.wait(3)
        value = request.query["term"]
        request.query["term"] = "worker mutation"
        return ui.PageResult([[value]], total=1)

    model = ui.PagedTableModel(["Name"], loader, app=app, query={"term": "old"}, auto_fetch=False)
    try:
        old = model.load_more()
        until(qt, started.is_set)
        query = {"term": "new"}
        model.reload(query=query)
        query["term"] = "caller mutation"
        until(qt, lambda: model.rows == [["new"]])
        release.set()
        until(qt, old.done)
        qt.processEvents()
        assert model.rows == [["new"]] and model.query == {"term": "new"}
        assert model.status["total"] == 1
    finally:
        release.set()


@pytest.mark.parametrize(
    "result",
    [
        ui.PageResult([[1]], total=0),
        ui.PageResult([], has_more=True),
        ui.PageResult([[1]], total=2, has_more=False),
        [[1], [2]],
        [["invalid"]],
        "invalid",
    ],
)
def test_invalid_page_is_atomic_and_stops_automatic_retry(scene, qt, result):
    app, layout = scene
    model = ui.PagedTableModel(["Value"], lambda request: result, app=app, page_size=1, types=[int])
    model.load_more()
    until(qt, lambda: bool(model.status["error"]))
    assert model.rowCount() == 0 and not model.canFetchMore()


def test_qt_table_fetches_initial_page_and_shares_status_between_views(scene, qt):
    app, layout = scene
    requests = []

    def loader(request):
        requests.append(request.offset)
        return ui.PageResult(
            [[i, f"Record {i}"] for i in range(request.offset, min(1000, request.offset + request.limit))], total=1000
        )

    model = ui.PagedTableModel(["ID", "Name"], loader, app=app, page_size=30)
    first = ui.DataTable(parent=layout, model=model, fill_height=True)
    app.build()
    until(qt, lambda: model.rowCount() >= 30)
    assert model.rowCount() < 1000
    assert first.load_status["total"] == 1000
    view = first.native.findChild(QObject, "aurora_data_table")
    until(qt, lambda: view.property("contentHeight") > view.property("height"))
    before = model.rowCount()
    view.setProperty("contentY", view.property("contentHeight") - view.property("height"))
    until(qt, lambda: model.rowCount() > before)
    with ui.Window(parent=app) as window:
        with ui.Column(fill_height=True):
            second = ui.DataTable(model=model, fill_height=True)
    window.open()
    until(qt, lambda: second.native is not None)
    before = model.rowCount()
    first.load_more()
    until(qt, lambda: model.rowCount() > before)
    assert first.load_status == second.load_status
    first.select_rows([1])
    model.reload(total=1000)
    until(qt, lambda: model.rowCount() >= 30 and not model.status["loading"])
    assert not first.get("selected_rows")
    # Models remain usable after a secondary view is removed.
    window.remove()
    qt.processEvents()
    before = model.rowCount()
    model.load_more()
    until(qt, lambda: model.rowCount() > before)


def test_read_only_and_invalid_reload_do_not_cancel_valid_request(scene, qt):
    app, layout = scene
    started, release = Event(), Event()

    def loader(request):
        started.set()
        release.wait(3)
        return [[1]]

    model = ui.PagedTableModel(["Value"], loader, app=app, auto_fetch=False)
    try:
        model.load_more()
        until(qt, started.is_set)
        with pytest.raises(ValueError):
            model.reload(total=-1)
        assert model.status["loading"]
        release.set()
        until(qt, lambda: model.rowCount() == 1)
        assert not model.flags(model.index(0, 0)) & Qt.ItemFlag.ItemIsEditable
        assert not model.setData(model.index(0, 0), 2)
        for method, args in (
            (model.append_rows, ([[2]],)),
            (model.remove_rows, (0,)),
            (model.set_rows, ([],)),
            (model.load_csv, ("unused.csv",)),
        ):
            with pytest.raises(TypeError):
                method(*args)
    finally:
        release.set()


def test_dispose_while_worker_runs_suppresses_delivery(qt):
    started, release = Event(), Event()
    app = ui.App()

    def loader(request):
        started.set()
        release.wait(3)
        return [[1]]

    model = ui.PagedTableModel(["Value"], loader, app=app, auto_fetch=False)
    seen = []
    model.pageLoaded.connect(lambda *args: seen.append(args))
    future = model.load_more()
    until(qt, started.is_set)
    app.dispose()
    release.set()
    until(qt, future.done)
    qt.processEvents()
    assert not seen


def test_manual_footer_retry_and_loaded_only_sort_filter(scene, qt):
    app, layout = scene
    attempts = []

    def loader(request):
        attempts.append(request.offset)
        if len(attempts) == 1:
            raise OSError("Temporary failure")
        return ui.PageResult([["Zeta", 2], ["Alfa", 1]], total=2)

    model = ui.PagedTableModel(["Name", "Value"], loader, app=app, auto_fetch=False)
    table = ui.DataTable(parent=layout, model=model, fill_height=True)
    app.build()
    qt.processEvents()
    assert not attempts
    button = table.native.findChild(QObject, "load_more_button")
    button.clicked.emit()
    until(qt, lambda: bool(model.status["error"]))
    assert button.property("text") == "Try again"
    button.clicked.emit()
    until(qt, lambda: model.rowCount() == 2)
    assert not button.property("visible")
    table.sort(1)
    assert table.qt_model.data(table.qt_model.index(0, 0)) == "Alfa"
    table.filter("Zeta")
    assert table.qt_model.rowCount() == 1 and model.rowCount() == 2


def test_zero_total_and_invalid_arguments_do_not_schedule_work(scene, qt):
    app, layout = scene
    calls = []
    model = ui.PagedTableModel(["Value"], lambda request: calls.append(request) or [], app=app, total=0)
    assert model.load_more() is None and not model.canFetchMore() and not calls
    for kwargs in (
        {"page_size": 0},
        {"page_size": True},
        {"total": -1},
        {"auto_fetch": 1},
        {"query": {"x": float("nan")}},
    ):
        with pytest.raises((TypeError, ValueError)):
            ui.PagedTableModel(["Value"], lambda request: [], app=app, **kwargs)
    with pytest.raises(TypeError):
        model.reload(query=[])
    assert model.status["total"] == 0


def test_dispose_from_page_loaded_callback_is_safe(qt):
    import shiboken6

    app = ui.App()
    model = ui.PagedTableModel(["Value"], lambda request: [[1]], app=app, auto_fetch=False)
    model.pageLoaded.connect(lambda offset, count: app.dispose())
    model.load_more()
    until(qt, lambda: not shiboken6.isValid(model))


def test_hidden_window_does_not_fetch_and_idle_view_does_not_prefetch_all(scene, qt):
    app, layout = scene
    calls = []

    def loader(request):
        calls.append(request.offset)
        return ui.PageResult([[i] for i in range(request.offset, request.offset + request.limit)], total=10000)

    model = ui.PagedTableModel(["Value"], loader, app=app, page_size=100)
    with ui.Window(parent=app) as window:
        with ui.Column(fill_height=True):
            ui.DataTable(model=model, fill_height=True)
    app.build()
    # Give both layout and deferred fetch callbacks time to run while hidden.
    deadline = time.monotonic() + 0.15
    while time.monotonic() < deadline:
        qt.processEvents()
        time.sleep(0.002)
    assert not calls
    window.open()
    until(qt, lambda: model.rowCount() >= 100 and not model.status["loading"])
    deadline = time.monotonic() + 0.15
    while time.monotonic() < deadline:
        qt.processEvents()
        time.sleep(0.002)
    assert calls == [0] and model.rowCount() == 100
    window.close()
    qt.processEvents()
    assert calls == [0]

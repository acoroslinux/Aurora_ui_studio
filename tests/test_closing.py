# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Native close events, deferred guards and all-or-nothing application exit."""

import sys
from threading import Thread
import pytest

pytest.importorskip("PySide6")
from PySide6.QtCore import QEventLoop, QTimer, qInstallMessageHandler
import aurora_ui as ui


def pump(ms=25):
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


@pytest.fixture
def scene(qt):
    logs = []
    previous = qInstallMessageHandler(lambda kind, context, text: logs.append(text))
    app = ui.App(reduced_motion=True)
    with app:
        with ui.Column(fill_height=True):
            ui.Input(text="Main")
        with ui.Window(title="First") as first:
            with ui.Column():
                ui.Input(text="First")
        with ui.Window(title="Second") as second:
            with ui.Column():
                ui.Input(text="Second")
    app.build()
    first.open()
    second.open()
    pump()
    yield app, first, second
    app.dispose()
    qInstallMessageHandler(previous)
    assert not [m for m in logs if "qrc:/aurora/" in m or "ReferenceError" in m or "TypeError" in m]


def test_existing_immediate_close_and_synchronous_decisions(scene):
    app, first, second = scene
    seen = []
    first.on("close", lambda: seen.append("closed"))
    first.on("close_request", lambda request: request.reject())
    assert not first.close()
    assert first.native.isVisible() and first.get("opened") and not first.get("close_pending")
    assert not seen
    first.on("close_request", lambda request: request.accept())
    assert first.close()
    assert not first.native.isVisible() and seen == ["closed"]
    assert app.close()
    assert not second.native.isVisible() and not app.native.isVisible()


def test_pending_request_coalesces_and_accepts_once_without_early_close(scene):
    app, first, second = scene
    requests, closed = [], []
    first.on("close_request", requests.append)
    first.on("close", lambda: closed.append(True))
    assert not first.native.close()
    assert first.native.isVisible() and first.get("close_pending") and not closed
    first.close()
    first.native.close()
    assert len(requests) == 1
    request = requests[0]
    assert request.window is first and request.reason == "window" and request.status == "pending"
    assert request.accept()
    assert not request.accept() and not request.reject()
    assert first.native.isVisible()  # Decision is committed on the next UI cycle.
    pump()
    assert not first.native.isVisible() and not first.get("close_pending") and closed == [True]
    first.open()
    assert first.native.isVisible()
    first.close()
    assert len(requests) == 2 and requests[-1] is not request
    requests[-1].reject()


def test_global_exit_waits_for_all_guards_and_reject_keeps_every_window(scene):
    app, first, second = scene
    requests = {}
    for host in (app, first, second):
        host.on("close_request", lambda request, host=host: requests.__setitem__(host, request))
    assert not app.close()
    assert len(requests) == 3 and all(r.reason == "application" for r in requests.values())
    requests[app].accept()
    requests[first].accept()
    pump()
    assert all(host.native.isVisible() for host in (app, first, second))
    requests[second].reject()
    pump()
    assert all(host.native.isVisible() for host in (app, first, second))
    assert not app._closing and not any(host.get("close_pending") for host in (app, first, second))
    assert not requests[second].accept()
    app.close()
    assert all(r.status == "pending" for r in requests.values())
    for request in requests.values():
        request.accept()
    pump()
    assert not any(host.native.isVisible() for host in (app, first, second))
    assert app._closing


def test_reject_invalidates_other_pending_tokens_and_notifies_once(scene):
    app, first, second = scene
    requests, resolved = [], []
    first.on(
        "close_request", lambda r: (requests.append(r), r.on_resolved(lambda token: resolved.append(token.status)))
    )
    second.on("close_request", requests.append)
    app.close()
    requests[1].reject()
    assert requests[0].status == "invalidated" and resolved == ["invalidated"]
    assert not requests[0].accept()
    assert first.native.isVisible() and second.native.isVisible()


def test_independent_windows_and_global_exit_supersedes_pending_requests(scene):
    app, first, second = scene
    requests = []
    first.on("close_request", requests.append)
    second.on("close_request", requests.append)
    first.close()
    second.close()
    assert len(requests) == 2
    requests[0].reject()
    assert requests[1].status == "pending"
    app.close()
    assert requests[1].status == "invalidated" and len(requests) == 4
    assert not second.close() and len(requests) == 4  # Coalesce into global exit.
    requests[-2].accept()
    requests[-1].reject()
    assert first.native.isVisible() and second.native.isVisible()


def test_cancel_can_stop_ready_queued_commit_and_changes_invalidate_exit(scene):
    app, first, second = scene
    requests = []
    first.on("close_request", requests.append)
    app.close()
    requests[-1].accept()
    assert app.cancel_close()
    pump()
    assert app.native.isVisible() and first.native.isVisible()
    app.close()
    with ui.Window(parent=app) as extra:
        ui.Column()
    assert requests[-1].status == "invalidated" and not app.get("close_pending")
    extra.remove()
    app.close()
    first.remove()
    assert requests[-1].status == "invalidated" and app.native.isVisible()


def test_hidden_windows_participate_in_application_exit(scene):
    app, first, second = scene
    first.close()
    requests = []
    first.on("close_request", requests.append)
    app.close()
    assert len(requests) == 1 and requests[0].window is first
    assert app.native.isVisible()
    requests[0].reject()
    assert not first.native.isVisible() and not app._closing


def test_guard_exception_preserves_windows_and_reports_error(scene, monkeypatch):
    app, first, second = scene
    errors, failures = [], []
    monkeypatch.setattr(sys, "excepthook", lambda *error: errors.append(error))
    first.callbackFailed.connect(failures.append)

    def broken(request):
        raise ValueError("Guard failed")

    first.on("close_request", broken)
    assert not app.close()
    assert failures == ["Guard failed"] and len(errors) == 1
    assert all(host.native.isVisible() for host in (app, first, second))
    assert not app.get("close_pending")


def test_dispose_invalidates_pending_tokens_and_remove_is_direct(scene):
    app, first, second = scene
    requests = []
    first.on("close_request", requests.append)
    first.close()
    first.remove()
    assert requests[0].status == "invalidated" and not requests[0].accept()
    second.on("close_request", requests.append)
    app.close()
    app.dispose()
    assert requests[-1].status == "invalidated"
    assert not requests[-1].accept() and not requests[-1].reject()


def test_decisions_require_ui_thread_and_callbacks_cannot_be_replaced_mid_exit(scene):
    app, first, second = scene
    requests, errors = [], []
    first.on("close_request", requests.append)
    app.close()

    def worker():
        try:
            requests[0].accept()
        except RuntimeError as error:
            errors.append(str(error))

    thread = Thread(target=worker)
    thread.start()
    thread.join()
    assert errors and requests[0].status == "pending"
    requests[0].accept()
    first.on("close_request", lambda request: request.reject())
    pump()
    assert app.native.isVisible() and not app.get("close_pending")


def test_autosave_only_runs_after_exit_is_accepted(scene, tmp_path):
    app, first, second = scene
    path = tmp_path / "preferences.json"
    app.use_settings(ui.Settings(path), restore=False)
    requests = []
    app.on("close_request", requests.append)
    app.close()
    assert not path.exists()
    requests[-1].reject()
    assert not path.exists()
    app.close()
    requests[-1].accept()
    pump()
    assert path.exists() and not app.native.isVisible()


def test_document_window_and_hidden_dirty_documents_guard_global_exit(scene):
    from examples.showcase import DocumentsDemo

    app, first, second = scene
    with ui.Window(parent=app, width=900, height=700) as window:
        with ui.Column(padding=20, fill_height=True):
            demo = DocumentsDemo(fill_height=True)
    window.open()
    pump()
    editor = demo.documents[demo.tabs.current]["editor"]
    native = editor.native
    native.setProperty("text", "Keep these changes")
    assert not window.close()
    assert demo.pending_request.reason == "window" and window.native.isVisible()
    demo.confirmation.native.reject()
    assert editor.native is native and editor.get("text") == "Keep these changes"
    # Hiding preserves documents; exiting must still visit their guard.
    window.set(opened=False)
    assert not app.close()
    assert demo.pending_request.reason == "application" and window.native.isVisible()
    assert first.native.isVisible() and second.native.isVisible() and app.native.isVisible()
    demo.confirmation.native.reject()
    assert not app._closing and editor.native is native
    app.close()
    request = demo.pending_request
    native.setProperty("text", "A newer change cancels the request")
    assert request.status == "invalidated" and demo.pending_request is None
    assert not demo.confirmation.get("opened")
    app.close()
    demo.confirmation.native.accept()
    pump()
    assert not any(host.native.isVisible() for host in (app, first, second, window))

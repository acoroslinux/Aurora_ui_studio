# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Live composition must preserve unrelated native objects, state and focus."""

import pytest

pytest.importorskip("PySide6")
from PySide6.QtCore import QEventLoop, QTimer, qInstallMessageHandler
import shiboken6
import aurora_ui as ui


def pump():
    loop = QEventLoop()
    QTimer.singleShot(30, loop.quit)
    loop.exec()


@pytest.fixture
def messages():
    logs = []
    previous = qInstallMessageHandler(lambda kind, context, message: logs.append(message))
    yield logs
    qInstallMessageHandler(previous)
    assert not [m for m in logs if "qrc:/aurora/" in m or "ReferenceError" in m or "TypeError" in m]


class Counter(ui.View):
    defaults = {"title": "Counter", "value": 0}
    events = ("change",)

    def compose(self):
        with ui.Card():
            ui.Text().bind("text", self, "title")
            self.number = ui.Text().bind("text", self, "value", transform=str)
            self.button = ui.Button("Add", on_click=lambda: self.emit_event("change", self.get("value") + 1))


def test_dynamic_subtree_keeps_existing_input_and_focus(qt, messages):
    app = ui.App()
    with app:
        with ui.Column(fill_height=True) as layout:
            field = ui.Input(text="Keep this")
    try:
        app.build()
        field.native.forceActiveFocus()
        original = field.native
        with layout:
            counter = Counter(title="Dynamic")
        assert counter.native is None
        app.flush()
        assert counter.number.native.property("text") == "0"
        assert field.native is original
        assert field.get("text") == "Keep this"
        assert field.native.property("activeFocus")
        counter.button.native.clicked.emit()
        assert counter.number.native.property("text") == "1"
        counter.set(title="Updated", padding=5)
        assert counter.get("gap") == 12  # inherited defaults survive custom defaults
        counter.remove()
        pump()
        assert field.native is original
        assert counter not in layout.children
        with pytest.raises(RuntimeError, match="removed"):
            counter.set(value=8)
    finally:
        app.close()
        app.dispose()


def test_insert_replace_remove_static_and_clear_pending(qt, messages):
    app = ui.App()
    with app:
        with ui.Column() as layout:
            old = ui.Text("Old")
            last = ui.Text("Last")
    try:
        app.build()
        replacement = old.replace(ui.Text("New"))
        app.flush()
        pump()
        assert layout.children == [replacement, last]
        assert replacement.native.parentItem().childItems().index(
            replacement.native
        ) < replacement.native.parentItem().childItems().index(last.native)
        with layout:
            incoming = ui.Input(parent=None, text="Inserted")
        assert incoming.owner is None
        layout.add(incoming, index=1)
        pump()  # additions mount automatically without an explicit flush
        assert incoming.native.property("text") == "Inserted"
        with layout:
            pending = ui.Text("Remove before mounting")
        pending.remove()
        app.flush()
        assert pending.native is None
        layout.clear()
        pump()
        assert not layout.children
        assert not app._runtime.fragments
        for _ in range(5):
            with layout:
                card = Counter()
            app.flush()
            card.remove()
            pump()
        assert not layout.children
        assert not app._runtime.fragments
    finally:
        app.close()
        app.dispose()


def test_dynamic_scroll_split_and_nested_router(qt, messages):
    app = ui.App()
    with app:
        with ui.Split(fill_width=True, fill_height=True) as split:
            with ui.Scroll(fill_height=True) as scroll:
                ui.Text("Initial")
    try:
        app.build()
        with scroll:
            ui.Text("More content")
        with split:
            with ui.Column(fill_width=True) as panel:
                router = ui.Router()

                @router.route("/")
                def home(params):
                    ui.Text("Page created with the panel")

        app.flush()
        assert router.current.native is not None
        assert split.native.property("count") == 2
        extra = ui.Column(width=100)
        with extra:
            ui.Text("First")
        split.add(extra, index=0)
        app.flush()
        assert split.native.property("count") == 3
        pump()
        assert extra.native.x() == 0
        assert scroll.native.x() > extra.native.x()
        extra.remove()
        pump()
        assert split.native.property("count") == 2
        panel.remove()
        pump()
        assert split.native.property("count") == 1
    finally:
        app.close()
        app.dispose()


def test_live_tab_mutation_and_wrong_thread(qt):
    from threading import Thread

    app = ui.App()
    with app:
        tabs = ui.Tabs()
        with tabs:
            ui.Page(title="One")
    try:
        app.build()
        extra = ui.Page(parent=tabs)
        app.flush()
        assert len(tabs.children) == 2 and extra.native is not None
        extra.remove()
        assert len(tabs.children) == 1
        with pytest.raises(TypeError):
            tabs.add(tabs)
        errors = []

        def wrong_thread():
            try:
                ui.Text("Do not attach", parent=tabs.children[0])
            except RuntimeError as error:
                errors.append(str(error))

        worker = Thread(target=wrong_thread)
        worker.start()
        worker.join()
        assert errors and "main thread" in errors[0]
        assert not tabs.children[0].children
    finally:
        app.close()
        app.dispose()


def test_router_lazy_routes_parameters_and_cached_state(qt, messages):
    calls, fields, seen = [], {}, []
    app = ui.App()
    with app:
        router = ui.Router(on_navigate=seen.append, fill_height=True)

    @router.route("/")
    def home(params):
        calls.append("home")
        fields["home"] = ui.Input(text="Initial")

    @router.route("/items/:id")
    def details(params):
        calls.append(params["id"])
        fields[params["id"]] = ui.Input(text=f"Item {params['id']}")

    try:
        assert not calls
        app.build()
        home_native = fields["home"].native
        fields["home"].native.setProperty("text", "Saved state")
        router.go("/items/42", tab="summary")
        app.flush()
        assert router.get("params") == {"id": "42", "tab": "summary"}
        assert fields["42"].native.property("text") == "Item 42"
        assert router.back()
        assert fields["home"].native is home_native
        assert fields["home"].get("text") == "Saved state"
        assert router.forward()
        assert calls == ["home", "42"]
        assert seen[-1]["path"] == "/items/42"
        assert router.get("can_back") and not router.get("can_forward")
        router.go("/items/7", replace=True)
        app.flush()
        assert [e["path"] for e in router.history] == ["/", "/items/7"]
        router.back()
        router.go("/items/9")
        app.flush()
        assert not router.forward()
        assert router.get("path") == "/items/9"
        router.clear_cache()
        pump()
        assert len(router.children) == 1
        assert router.back()
        app.flush()
        assert calls.count("home") == 2
    finally:
        app.close()
        app.dispose()


def test_router_uncached_pages_and_factory_failure_are_transactional(qt, messages):
    app = ui.App()
    calls = []
    with app:
        router = ui.Router()

    @router.route("/", cache=False)
    def home(params):
        calls.append("home")
        ui.Text("Home")

    @router.route("/next", cache=False)
    def next_page(params):
        ui.Text("Next")

    @router.route("/broken")
    def broken(params):
        ui.Text("Partial")
        raise ValueError("factory failed")

    try:
        app.build()
        previous = router.current
        with pytest.raises(ValueError, match="factory"):
            router.go("/broken")
        assert router.current is previous
        assert router.get("path") == "/"
        assert len(router.history) == 1
        assert len(router.children) == 1
        router.go("/next")
        app.flush()
        assert router.back()
        app.flush()
        pump()
        assert calls == ["home", "home"]
        assert len(router.children) == 1
        with pytest.raises(KeyError):
            router.go("/missing")
        assert router.get("path") == "/"

        class Unsupported(ui.Component):
            kind = "unsupported"

        @router.route("/invalid-component")
        def invalid_component(params):
            Unsupported()

        with pytest.raises(ValueError, match="renderer"):
            router.go("/invalid-component")
        assert router.get("path") == "/"
        assert len(router.children) == 1

        @router.route("/reentrant")
        def redirect(params):
            router.go("/next")

        with pytest.raises(RuntimeError):
            router.go("/reentrant")
        assert router.get("path") == "/"
    finally:
        app.close()
        app.dispose()


def test_showcase_composition_callbacks(qt, messages):
    from examples.showcase import create_app

    app = create_app()
    try:
        app.build()
        tabs = next(node for node in app.walk() if isinstance(node, ui.Tabs))
        tabs.set(index=4)
        board = next(node for node in app.walk() if node.get("name") == "counter_board")
        field = next(node for node in app.walk() if node.get("name") == "persistent_demo")
        field.native.setProperty("text", "Keep")
        native = field.native
        add = next(node for node in board.walk() if isinstance(node, ui.Button) and node.get("text") == "+ Add card")
        add.native.clicked.emit()
        pump()
        assert len(board.cards.children) == 3
        remove = next(
            node
            for node in board.cards.children[-1].walk()
            if isinstance(node, ui.Button) and node.get("text") == "Remove"
        )
        remove.native.clicked.emit()
        pump()
        assert len(board.cards.children) == 2
        assert field.native is native and field.get("text") == "Keep"
        router = next(node for node in app.walk() if isinstance(node, ui.Router))
        note = next(node for node in router.current.walk() if node.get("name") == "catalogue_note")
        note.native.setProperty("text", "Preserved note")
        project = next(
            node for node in router.current.walk() if isinstance(node, ui.Button) and node.get("text") == "Project 42"
        )
        project.native.clicked.emit()
        assert router.get("path") == "/projects/42"
        assert router.back()
        assert note.get("text") == "Preserved note"
    finally:
        app.close()
        app.dispose()


def test_failed_initial_route_releases_the_app(qt):
    app = ui.App()
    with app:
        router = ui.Router(initial="/missing")
    with pytest.raises(KeyError):
        app.run()
    assert app._disposed
    assert not shiboken6.isValid(app)
    assert not shiboken6.isValid(router)
    app.dispose()  # Cleanup remains idempotent after an unsuccessful build.

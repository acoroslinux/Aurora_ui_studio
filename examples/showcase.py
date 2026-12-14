# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Run: python examples/showcase.py (after pip install -e .)."""

from pathlib import Path
import sys
from threading import Event
import time
from PySide6.QtCore import Slot

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import aurora_ui as ui

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from examples.workbench import WorkbenchDemo


class CounterCard(ui.View):
    """Reusable control with its own state and change event."""

    defaults = {"title": "Counter", "value": 0}
    events = ("change",)

    def compose(self):
        with ui.Card(padding=18, gap=10):
            ui.Text(size=13, muted=True).bind("text", self, "title")
            ui.Text(size=30, weight="bold").bind("text", self, "value", transform=str)
            with ui.Row(fill_width=True):
                ui.Button("−", variant="secondary", on_click=lambda: self.emit_event("change", self.get("value") - 1))
                ui.Button("+", on_click=lambda: self.emit_event("change", self.get("value") + 1))
                ui.Button("Remove", variant="ghost", on_click=self.remove)


class CounterBoard(ui.View):
    def compose(self):
        self.serial = 0
        with ui.Row(fill_width=True):
            ui.Text("Live components", size=20, weight="bold")
            ui.Button("+ Add card", fill_width=False, on_click=self.add_counter)
            ui.Button("Clear", variant="secondary", fill_width=False, on_click=lambda: self.cards.clear())
        self.cards = ui.Grid(columns=3, min_cell_width=230, gap=14)
        self.add_counter()
        self.add_counter()

    def add_counter(self):
        self.serial += 1
        card = CounterCard(parent=self.cards, title=f"Counter {self.serial:02}")
        if self._built:
            self.application.flush()
            card.set(opacity=0, offset_y=12)
            card.animate(opacity=1, offset_y=0, duration=180)
        return card


class MotionDemo(ui.View):
    def compose(self):
        self.animation = None
        with ui.Card(gap=14):
            ui.Text("Motion and transitions", size=21, weight="bold")
            ui.Text("Animate properties, combine steps and control playback.", muted=True)
            with ui.Card(padding=18, radius=12, name="motion_tile") as self.tile:
                with ui.Row(fill_width=True):
                    ui.Icon("settings", size=32, color="#8b7cf8")
                    with ui.Column(fill_width=True, gap=4):
                        ui.Text("An interface in motion", size=18, weight="bold")
                        ui.Text("Visual offsets preserve the space in the layout.", muted=True, size=12)
            with ui.ToolBar():
                ui.Button("Animate", icon="forward", on_click=self.play)
                ui.Button("Pause/Resume", variant="secondary", on_click=self.pause_resume)
                ui.IconButton("check", label="Finish animation", on_click=self.finish)
                ui.IconButton("refresh", label="Reset card", on_click=self.reset)
            self.status = ui.Text("Ready. Reduced motion can be enabled in Settings.", muted=True, size=12)
            with ui.Collapsible(title="Collapsible panel · preserves fields", name="motion_fold"):
                ui.Input(name="fold_note", placeholder="This text is preserved when collapsing and expanding.")
                ui.Text("Qt animates the height. With reduced motion, the change is immediate.", muted=True, size=12)

    def play(self):
        self.status.set(text="Running…")
        self.animation = ui.Sequence(
            ui.Tween(self.tile, opacity=0.25, offset_x=18, scale=0.97, duration=420),
            ui.Tween(self.tile, opacity=1, offset_x=0, scale=1, duration=420),
        ).play(on_finished=lambda: self.status.set(text="Finished."))

    def pause_resume(self):
        if self.animation is not None and self.animation.status == "running":
            self.animation.pause()
            self.status.set(text="Paused.")
        elif self.animation is not None and self.animation.status == "paused":
            self.animation.resume()
            self.status.set(text="Running…")

    def finish(self):
        if self.animation is not None:
            self.animation.finish()

    def reset(self):
        self.tile.stop_animations()
        self.tile.set(opacity=1, offset_x=0, scale=1)
        self.status.set(text="Card reset.")


class PagedDataDemo(ui.View):
    """A provider-backed dataset that is materialized one page at a time."""

    def compose(self):
        fail_next = Event()
        self.fail_next = fail_next

        def loader(request):
            should_fail = fail_next.is_set()
            if should_fail:
                fail_next.clear()
            time.sleep(0.12)  # Simulate a database/API without blocking the UI.
            if should_fail:
                raise OSError("Simulated connection failure. You can try again.")
            term = request.query.get("search", "").casefold().strip()
            ids = [
                i
                for i in range(1, 20_001)
                if term in f"record {i:05} {('Design', 'Engineering', 'Operations')[i % 3]}".casefold()
            ]
            if request.query.get("descending"):
                ids.reverse()
            rows = [
                [i, f"Record {i:05}", ("Design", "Engineering", "Operations")[i % 3], round((i % 1000) * 1.25, 2)]
                for i in ids[request.offset : request.offset + request.limit]
            ]
            return ui.PageResult(rows, total=len(ids))

        self.model = ui.PagedTableModel(
            ["ID", "Description", "Category", "Value"],
            loader,
            app=self.application,
            page_size=100,
            types=[int, str, str, float],
        )
        ui.Text("Paged data", size=24, weight="bold")
        ui.Text("20,000 records available. Pages load in the background as you need them.", muted=True)
        with ui.Row(fill_width=True):
            self.search = ui.Input(placeholder="Search the source…", on_submit=lambda text: self.refresh())
            ui.Button("Search", icon="search", fill_width=False, on_click=self.refresh)
        with ui.Row(fill_width=True):
            self.order = ui.Select(
                items=["ID ascending", "ID descending"],
                width=180,
                fill_width=False,
                on_select=lambda index: self.refresh(),
            )
            ui.Button("Reload", variant="secondary", on_click=self.refresh)
            self.pause_button = ui.Button("Pause", variant="secondary", on_click=self.model.cancel)
            self.fail_button = ui.Button("Simulate failure", variant="ghost", on_click=self.simulate_failure)
        ui.DataTable(
            name="paged_records",
            model=self.model,
            multiple=True,
            fill_height=True,
            min_height=160,
            column_widths=[90, 260, 150, 130],
        )
        ui.Text("Search and ID order are applied at the source. Headers sort loaded records only.", muted=True, size=12)
        self.model.statusChanged.connect(self._update_controls)
        self._update_controls()

    def refresh(self):
        self.fail_next.clear()
        self.model.reload(query={"search": self.search.get("text"), "descending": self.order.get("index") == 1})

    def simulate_failure(self):
        if not self.model.status["loading"] and self.model.status["has_more"]:
            self.fail_next.set()
            self.model.load_more()

    @Slot()
    def _update_controls(self):
        if not self._removed:
            status = self.model.status
            self.pause_button.set(enabled=status["loading"] or status["has_more"] and not status["paused"])
            self.fail_button.set(enabled=status["has_more"] and not status["loading"])


class DocumentsDemo(ui.View):
    """An in-memory document workspace with deferred close confirmation."""

    def compose(self):
        self.serial, self.pending = 0, None
        self.documents = {}
        host = self.owner
        while host.kind not in {"app", "window"}:
            host = host.owner
        self.host, self.pending_request = host, None
        host.on("close_request", self.request_window_close)
        self.confirmation = ui.Dialog(
            parent=host,
            title="Close document?",
            accept_text="Close without saving",
            cancel_text="Keep editing",
            on_accept=self.confirm_close,
            on_reject=self.cancel_close,
        )
        ui.Text("A workspace for your documents", size=24, weight="bold")
        ui.Text(
            "Documents stay in this session. Unsaved changes require confirmation before closing a tab, window or the application.",
            muted=True,
        )
        with ui.ToolBar():
            ui.Button("New document", icon="plus", on_click=self.add_document)
            self.save_button = ui.Button(
                "Save in session", icon="save", variant="secondary", on_click=self.save_current
            )
            self.left_button = ui.IconButton("back", label="Move tab left", on_click=lambda: self.move_current(-1))
            self.right_button = ui.IconButton("forward", label="Move tab right", on_click=lambda: self.move_current(1))
            self.close_button = ui.IconButton(
                "close",
                label="Close current document (Ctrl+W)",
                on_click=lambda: self.tabs.request_close(self.tabs.get("index")),
            )
        with ui.Row(fill_width=True):
            self.title_input = ui.Input(placeholder="Document name")
            self.rename_button = ui.Button(
                "Rename", variant="secondary", fill_width=False, on_click=self.rename_current
            )
        self.tabs = ui.Tabs(name="document_tabs", fill_height=True, on_close_request=self.request_close)
        self.status = ui.Text(muted=True, size=12)
        self.tabs.stateChanged.connect(self._update_workspace)
        self.tabs.pagesChanged.connect(self._update_workspace)
        self.add_document("Write here. Your text stays when opening or moving other documents.")
        self.add_document("You can close this second document too.")
        self.tabs.set(index=0)
        self._update_workspace()

    def add_document(self, text=""):
        self.host.cancel_close()
        self.serial += 1
        name = f"Document {self.serial}"
        with self.tabs.add_page(name, closable=True, padding=4) as page:
            ui.Text(size=18, weight="bold").bind("text", page, "title")
            editor = ui.TextArea(
                text=text, placeholder="Your ideas…", fill_height=True, on_input=lambda value: self.mark_dirty(page)
            )
            ui.Text("Ctrl+W requests a close. If there are changes, you can keep editing.", muted=True, size=12)
        self.documents[page] = {"name": name, "editor": editor, "dirty": False, "saved": text}
        self._update_workspace()
        return page

    def mark_dirty(self, page):
        self.host.cancel_close()
        entry = self.documents.get(page)
        if entry is not None and not entry["dirty"]:
            entry["dirty"] = True
            page.set(title=entry["name"] + " •")
        self._update_workspace()

    def save_current(self):
        self.host.cancel_close()
        page = self.tabs.current
        if page in self.documents:
            entry = self.documents[page]
            entry["saved"], entry["dirty"] = entry["editor"].get("text"), False
            page.set(title=entry["name"])
            self._update_workspace()

    def rename_current(self):
        self.host.cancel_close()
        page = self.tabs.current
        name = self.title_input.get("text").strip()
        if page in self.documents and name:
            entry = self.documents[page]
            entry["name"] = name
            page.set(title=name + (" •" if entry["dirty"] else ""))

    def move_current(self, direction):
        page = self.tabs.current
        index = self.tabs.get("index") + direction
        if page is not None and 0 <= index < len(self.tabs.children):
            self.tabs.move_page(page, index)

    def request_close(self, page):
        entry = self.documents.get(page)
        if entry and entry["dirty"]:
            self.pending = page
            self.confirmation.set(
                title="Close document?", message=f"{entry['name']} has unsaved changes. Close without saving?"
            )
            self.confirmation.open()
        else:
            page.remove()

    def confirm_close(self):
        if self.pending_request is not None:
            self.pending_request.accept()
            return
        page, self.pending = self.pending, None
        if page is not None and not page._removed:
            page.remove()

    def cancel_close(self):
        self.pending = None
        if self.pending_request is not None:
            self.pending_request.reject()

    def request_window_close(self, request):
        dirty = sum(entry["dirty"] for entry in self.documents.values())
        if not dirty:
            request.accept()
            return
        self.pending = None
        self.pending_request = request
        request.on_resolved(self._window_request_resolved)
        self.confirmation.set(
            title="Quit application?" if request.reason == "application" else "Close window?",
            message=f"There are {dirty} document(s) with unsaved changes. Close without saving?",
        )
        if self.host.kind == "window":
            self.host.open()
        self.confirmation.open()

    def _window_request_resolved(self, request):
        if not self._removed and self.pending_request is request:
            self.pending_request = None
            self.confirmation.close()

    @Slot()
    def _update_workspace(self):
        if self._removed:
            return
        for page in list(self.documents):
            if page not in self.tabs.children:
                self.host.cancel_close()
                del self.documents[page]
        if self.pending is not None and self.pending not in self.tabs.children:
            self.pending = None
            self.confirmation.close()
        page = self.tabs.current
        entry = self.documents.get(page)
        active = page is not None
        index = self.tabs.get("index")
        self.save_button.set(enabled=active)
        self.rename_button.set(enabled=active)
        self.title_input.set(enabled=active, text=entry["name"] if entry else "")
        self.close_button.set(enabled=active)
        self.left_button.set(enabled=active and index > 0)
        self.right_button.set(enabled=active and index < len(self.tabs.children) - 1)
        self.status.set(
            text=f"{len(self.tabs.children)} open document(s)"
            + (" · Unsaved changes •" if entry and entry["dirty"] else " · Everything saved in this session")
        )


class ContextMenusDemo(ui.View):
    """Shared actions resolve the popup source or the current selection."""

    def compose(self):
        self.records, self.selected_id, self.serial, self.pending_rename = {}, None, 0, None
        host = self.owner
        while host.kind not in {"app", "window"}:
            host = host.owner
        with ui.MenuBar(parent=host):
            with ui.Menu("Item"):
                self.details_action = ui.Action("View details", shortcut="Ctrl+I", on_trigger=self.show_details)
                self.rename_action = ui.Action("Rename…", shortcut="F2", on_trigger=self.ask_rename)
                self.favorite_action = ui.Action("Favorite", checkable=True, on_toggle=self.set_favorite)
                ui.MenuSeparator()
                self.duplicate_action = ui.Action("Duplicate card", shortcut="Ctrl+D", on_trigger=self.duplicate_item)
                self.remove_action = ui.Action("Remove card", on_trigger=self.remove_item)
        actions = [
            self.details_action,
            self.rename_action,
            self.favorite_action,
            self.duplicate_action,
            self.remove_action,
        ]
        self.menu = ui.ContextMenu(
            parent=host, name="item_context_menu", actions=[*actions[:3], None, *actions[3:]], on_open=self.prepare_menu
        )
        self.palette = ui.CommandPalette(parent=host, title="Selected item actions", actions=actions)
        self.details = ui.Dialog(parent=host, title="Details", accept_text="Close", cancel_text="")
        self.rename_dialog = ui.Dialog(parent=host, title="Rename card", on_accept=self.confirm_rename)
        with self.rename_dialog:
            self.rename_input = ui.Input(placeholder="Card name")
        ui.Text("The right actions, in the right place", size=24, weight="bold")
        ui.Text(
            "Right-click a card, press Shift+F10 while it has focus, or open Actions. Ctrl+K searches the same actions.",
            muted=True,
        )
        with ui.ToolBar():
            ui.Button("Add card", icon="plus", on_click=lambda: self.add_item(f"Card {self.serial + 1}"))
            self.menu_button = ui.MenuButton("Item actions ▾", menu=self.menu)
            ui.IconButton("search", label="Search actions (Ctrl+K)", on_click=self.palette.open)
        with ui.Scroll(fill_height=True):
            self.cards = ui.Grid(columns=2, min_cell_width=260, gap=16)
        self.status = ui.Text(muted=True, size=12)
        self.add_item("Planning")
        self.add_item("Quarterly report", locked=True)
        self.select_item(1)

    def add_item(self, name, *, locked=False):
        self.serial += 1
        identifier = self.serial
        with ui.Card(parent=self.cards, padding=18) as card:
            with ui.ContextArea(menu=self.menu, context_data={"id": identifier}, gap=12) as area:
                with ui.Row(fill_width=True):
                    ui.Icon("file", size=26)
                    label = ui.Text(name, size=19, weight="bold")
                with ui.Row():
                    ui.Badge("Protected" if locked else "Editable", tone="warning" if locked else "info")
                    favorite = ui.Badge("Favorite", tone="success", visible=False)
                note = ui.Input(name=f"menu_note_{identifier}", placeholder="A note that stays while using the menu…")
                ui.Button("Select this card", variant="secondary", on_click=lambda: self.select_item(identifier))
        self.records[identifier] = {
            "name": name,
            "locked": locked,
            "favorite": False,
            "card": card,
            "area": area,
            "label": label,
            "badge": favorite,
            "note": note,
        }
        self.select_item(identifier)
        return identifier

    def target_id(self):
        context = self.menu.context
        return context.data.get("id") if context and isinstance(context.data, dict) else self.selected_id

    def select_item(self, identifier):
        self.selected_id = identifier if identifier in self.records else None
        record = self.records.get(self.selected_id)
        active = record is not None
        self.menu_button.set(enabled=active, context_data={"id": self.selected_id} if active else None)
        self.details_action.set(enabled=active)
        self.rename_action.set(enabled=active and not record["locked"])
        self.remove_action.set(enabled=active and not record["locked"])
        self.duplicate_action.set(enabled=active)
        self.favorite_action.set(enabled=active, checked=record["favorite"] if active else False)
        self.status.set(
            text=f"Selected: {record['name']} · {len(self.records)} card(s) in this session."
            if active
            else "No cards. Add one to try the menus."
        )

    def prepare_menu(self, context):
        if isinstance(context.data, dict):
            self.select_item(context.data.get("id"))

    def show_details(self):
        record = self.records.get(self.target_id())
        if record:
            self.details.set(
                message=f"{record['name']}\n"
                + (
                    "This card is protected against renaming and removal."
                    if record["locked"]
                    else "You can rename, duplicate or remove this card."
                )
                + "\nActions are shared with the Item menu and Ctrl+K search."
            )
            self.details.open()

    def ask_rename(self):
        identifier = self.target_id()
        record = self.records.get(identifier)
        if record and not record["locked"]:
            self.pending_rename = identifier
            self.rename_input.set(text=record["name"])
            self.rename_dialog.open()

    def confirm_rename(self):
        record = self.records.get(self.pending_rename)
        name = self.rename_input.get("text").strip()
        if record and not record["locked"] and name:
            record["name"] = name
            record["label"].set(text=name)
            self.select_item(self.pending_rename)
        self.pending_rename = None

    def set_favorite(self, checked):
        identifier = self.target_id()
        record = self.records.get(identifier)
        if record:
            record["favorite"] = checked
            record["badge"].set(visible=checked)
            self.select_item(identifier)

    def duplicate_item(self):
        record = self.records.get(self.target_id())
        if record:
            self.add_item(record["name"] + " (copy)")

    def remove_item(self):
        identifier = self.target_id()
        record = self.records.get(identifier)
        if record and not record["locked"]:
            record["card"].remove()
            del self.records[identifier]
            self.select_item(next(iter(self.records), None))


class ColumnsDemo(ui.View):
    """A view layout belongs to the table, while records belong to its model."""

    def compose(self):
        host = self.owner
        while host.kind not in {"app", "window"}:
            host = host.owner
        self.widths = [120, 240, 150, 100, 110, 150]
        self.model = ui.TableModel(
            ["Reference", "Product", "Category", "Stock", "Price", "Status"],
            [
                [
                    f"PRD-{i:03}",
                    ("Lamp", "Desk", "Chair", "Monitor")[i % 4] + f" {i}",
                    ("Office", "Technology", "Lighting")[i % 3],
                    i * 3 % 80,
                    round(25 + i * 4.75, 2),
                    "Restock" if i % 4 == 0 else "Available",
                ]
                for i in range(1, 41)
            ],
            types=[str, str, str, int, float, str],
            parent=self.application,
            validators={
                3: lambda value: "Stock cannot be negative" if value < 0 else None,
                4: lambda value: "Price cannot be negative" if value < 0 else None,
            },
        )
        self.actions = [
            ui.Action(
                label,
                parent=host,
                checkable=True,
                checked=True,
                on_toggle=lambda checked, column=column: self.toggle_column(column, checked),
            )
            for column, label in enumerate(self.model.columns)
        ]
        reset_action = ui.Action("Reset layout", parent=host, on_trigger=self.reset_columns)
        self.menu = ui.ContextMenu(parent=host, actions=[*self.actions, None, reset_action])
        self.export_dialog = ui.FileDialog(
            parent=host,
            title="Export visible columns",
            mode="save",
            filters=["CSV (*.csv)"],
            on_accept=self.export_visible,
        )
        ui.Text("Your table, your way", size=24, weight="bold")
        ui.Text(
            "Drag headers to reorder columns. Click to sort, drag edges to resize and double-click to edit.", muted=True
        )
        with ui.ToolBar():
            ui.MenuButton("Columns ▾", menu=self.menu)
            ui.Button("Reset layout", icon="refresh", variant="secondary", on_click=self.reset_columns)
            self.export_button = ui.Button(
                "Export view…", icon="save", variant="secondary", on_click=self.export_dialog.open
            )
        with ui.Row(fill_width=True):
            self.column_picker = ui.Select(
                items=list(self.model.columns), fill_width=True, on_select=lambda index: self.update_controls()
            )
            self.left = ui.IconButton("back", label="Move column left", on_click=lambda: self.move_selected(-1))
            self.right = ui.IconButton("forward", label="Move column right", on_click=lambda: self.move_selected(1))
        self.search = ui.Input(placeholder="Filter products…", on_input=lambda text: self.table.filter(text))
        self.table = ui.DataTable(
            name="column_records",
            model=self.model,
            editable=True,
            multiple=True,
            column_widths=self.widths,
            fill_height=True,
            min_height=160,
        )
        self.status = ui.Text(muted=True, size=12)
        self.table.columnLayoutChanged.connect(self.update_controls)
        self.update_controls()

    def toggle_column(self, column, visible):
        if visible:
            self.table.show_column(column)
        else:
            self.table.hide_column(column)

    def move_selected(self, offset):
        column = self.column_picker.get("index")
        position = self.table.column_order.index(column) + offset
        if 0 <= position < self.model.columnCount():
            self.table.move_column(column, position)

    def reset_columns(self):
        self.table.set(column_order=[], hidden_columns=[], column_widths=list(self.widths))

    @Slot()
    def update_controls(self):
        if self._removed:
            return
        order, visible = self.table.column_order, self.table.visible_columns
        hidden = set(self.table.get("hidden_columns"))
        for column, action in enumerate(self.actions):
            action.set(checked=column not in hidden)
        self.column_picker.set(
            items=[label + (" · hidden" if c in hidden else "") for c, label in enumerate(self.model.columns)]
        )
        position = order.index(self.column_picker.get("index"))
        self.left.set(enabled=position > 0)
        self.right.set(enabled=position < len(order) - 1)
        self.export_button.set(enabled=bool(visible))
        labels = " → ".join(self.model.columns[c] for c in visible) or "No visible columns"
        self.status.set(text=f"{len(visible)}/{len(order)} columns · {labels}")

    def export_visible(self, paths):
        if paths:
            try:
                self.table.export_csv(paths[0], filtered=True, visible_only=True)
                self.application.notify("Visible columns exported.", kind="success")
            except (OSError, ValueError) as error:
                self.application.notify(str(error), kind="error")


def create_app(settings_path=None):
    preferences = None
    preferences_path = Path(settings_path) if settings_path is not None else Path("artifacts/showcase-settings.json")
    app = ui.App(title="Aurora • Component studio")
    inventory = ui.TableModel(
        ["Reference", "Product", "Stock", "Price", "Status"],
        [
            [
                f"PRD-{i:04}",
                f"Component {i}",
                i % 80,
                round(3 + (i % 100) * 1.25, 2),
                "Available" if i % 3 else "Restock",
            ]
            for i in range(1, 2001)
        ],
        types=[str, str, int, float, str],
        validators={
            2: lambda value: "Stock cannot be negative" if value < 0 else None,
            3: lambda value: "Price cannot be negative" if value < 0 else None,
        },
        parent=app,
    )
    records = [
        ["Company website", "Design", "In progress", "82%"],
        ["Desktop application", "Development", "In progress", "64%"],
        ["Component system", "Interface", "Completed", "100%"],
        ["Documentation", "Content", "Planned", "25%"],
        ["Usability testing", "Research", "Planned", "10%"],
    ]
    with app:
        palette = ui.CommandPalette(name="main_commands", title="What would you like to do?")
        with ui.MenuBar():
            with ui.Menu("File"):
                ui.Action(
                    "New project…",
                    shortcut="Ctrl+N",
                    category="Projects",
                    description="Create a project with a name and category",
                    keywords=["create", "add"],
                    on_trigger=lambda: create_dialog.open(),
                )
                ui.Action(
                    "Export projects to CSV…",
                    shortcut="Ctrl+E",
                    category="Projects",
                    description="Save projects to a CSV file",
                    on_trigger=lambda: export_picker.open(),
                )
                ui.MenuSeparator()
                ui.Action("Quit", shortcut="Ctrl+Q", on_trigger=app.close)
            with ui.Menu("View"):
                ui.Action(
                    "Search",
                    shortcut="Ctrl+F",
                    category="Projects",
                    description="Search the project list",
                    on_trigger=lambda: focus_search(),
                )
                ui.Action(
                    "Toggle theme",
                    shortcut="Ctrl+Shift+T",
                    category="Appearance",
                    keywords=["light", "dark"],
                    on_trigger=lambda: set_theme("light" if app.get("theme") == "dark" else "dark"),
                )
                ui.Action(
                    "Context menus…",
                    category="Interface",
                    keywords=["right-click", "context"],
                    on_trigger=lambda: menus_window.open(),
                )
                ui.Action(
                    "Customize columns…",
                    category="Data",
                    keywords=["table", "hide", "reorder"],
                    on_trigger=lambda: columns_window.open(),
                )
                ui.Action(
                    "Professional workbench…",
                    category="Data",
                    keywords=["charts", "filters", "panels", "undo"],
                    on_trigger=lambda: workbench_window.open(),
                )
            with ui.Menu("Help"):
                ui.Action("About Aurora", on_trigger=lambda: about_dialog.open())
        for index, title in enumerate(
            ["Overview", "Components", "Settings", "Resources", "Composition", "Data and windows"]
        ):
            ui.Action(
                f"Open {title}",
                category="Navigation",
                description=f"Go to page {title}",
                on_trigger=lambda index=index: tabs.set(index=index),
            )
        motion_action = ui.Action(
            "Reduce motion",
            category="Accessibility",
            checkable=True,
            on_toggle=lambda value: app.set(reduced_motion=value),
        )
        motion_action.bind("checked", app, "reduced_motion")
        ui.Action(
            "Unavailable command",
            category="Demo",
            enabled=False,
            description="Disabled actions remain visible and cannot be executed",
        )
        ui.Action(
            "Open paged data", category="Data", keywords=["paging", "loading"], on_trigger=lambda: paging_window.open()
        )
        ui.Action(
            "Open document workspace",
            category="Composition",
            keywords=["documents", "tabs", "editor"],
            on_trigger=lambda: documents_window.open(),
        )
        with ui.Row(fill_width=True, fill_height=True, gap=0):
            with ui.Card(
                width=220, min_width=220, max_width=220, fill_width=False, fill_height=True, radius=0, padding=22, gap=8
            ):
                ui.Text("◈  AURORA", size=22, weight="bold", color="#aa9aff")
                ui.Text("PYTHON INTERFACE KIT", size=10, muted=True)
                ui.Separator()
                ui.Button("Overview", variant="secondary", on_click=lambda: tabs.set(index=0))
                ui.Button("Components", variant="secondary", on_click=lambda: tabs.set(index=1))
                ui.Button("Settings", variant="secondary", on_click=lambda: tabs.set(index=2))
                ui.Button("Resources", variant="secondary", on_click=lambda: tabs.set(index=3))
                ui.Button("Composition", variant="secondary", on_click=lambda: tabs.set(index=4))
                ui.Button("Data and windows", variant="secondary", on_click=lambda: tabs.set(index=5))
                ui.Spacer()
                ui.Text("Your code.\nYour interface.", size=18, weight="bold")
                ui.Text(f"Python + Qt Quick\nRelease candidate {ui.__version__}", muted=True, size=12)
                theme_toggle = ui.Switch(
                    text="Dark theme", checked=True, on_toggle=lambda value: set_theme("dark" if value else "light")
                )
                theme_toggle.bind("checked", app, "theme", transform=lambda theme: theme == "dark")
            with ui.Column(padding=28, gap=20, fill_width=True, fill_height=True):
                with ui.Row(fill_width=True):
                    with ui.Column(fill_width=True, gap=5):
                        ui.Text("Your workspace", size=27, weight="bold")
                        ui.Text("One Python API. An interface with personality.", muted=True)
                    ui.IconButton(
                        "search",
                        label="Search commands (Ctrl+K)",
                        variant="secondary",
                        width=44,
                        fill_width=False,
                        on_click=palette.open,
                    )
                    ui.Button("+ New project", fill_width=False, on_click=lambda: add_project())
                tabs = ui.Tabs(fill_height=True)
                with tabs:
                    with ui.Page(title="Overview", fill_height=True, gap=20):
                        with ui.Scroll(fill_height=True, gap=20):
                            with ui.Grid(columns=3, gap=16, min_cell_width=160):
                                for title, number, detail in [
                                    ("PROJECTS", "05", "Everything in one place"),
                                    ("PUBLIC API", ui.__version__, "Professional workbench"),
                                    ("GRAPHICS ENGINE", "Qt Quick", "Independent of Tkinter"),
                                ]:
                                    with ui.Card(gap=8):
                                        ui.Text(title, size=10, muted=True, weight="bold")
                                        number_label = ui.Text(number, size=28, weight="bold")
                                        if title == "PROJECTS":
                                            project_count = number_label
                                        ui.Text(detail, size=11, muted=True)
                            with ui.Card(min_height=440):
                                with ui.Row(fill_width=True):
                                    ui.Text("Recent projects", size=19, weight="bold")
                                    ui.Spacer(fill_height=False)
                                    search = ui.Input(
                                        placeholder="Search projects…",
                                        width=240,
                                        fill_width=False,
                                        on_input=lambda value: filter_rows(value),
                                    )
                                table = ui.Table(
                                    columns=["Project", "Area", "Status", "Progress"],
                                    rows=records,
                                    fill_height=True,
                                    min_height=260,
                                    on_select=lambda index: selected(index),
                                    on_edit=lambda cell: edited(cell),
                                )
                                with ui.Row(fill_width=True):
                                    ui.Switch(text="Edit cells", on_toggle=lambda checked: table.set(editable=checked))
                                    ui.Text("Click headers to sort.", muted=True, size=11)
                                status = ui.Text("Select a project to see its details.", muted=True, size=12)
                    with ui.Page(title="Components", fill_height=True):
                        with ui.Scroll(fill_height=True):
                            with ui.Grid(columns=2, gap=18, min_cell_width=320):
                                with ui.Card():
                                    ui.Text("Forms", size=20, weight="bold")
                                    name = ui.Input(placeholder="Your name")
                                    ui.Input(placeholder="Password", password=True)
                                    ui.Select(items=["Designer", "Developer", "Product manager"])
                                    ui.TextArea(placeholder="Tell us about your idea…")
                                    ui.CheckBox(text="Receive updates", checked=True)
                                    ui.Button(
                                        "Save profile",
                                        on_click=lambda: feedback.set(
                                            text=f"Profile for {name.get('text') or 'visitor'} saved in this session."
                                        ),
                                    )
                                    feedback = ui.Text("Fill in the form to try it.", muted=True)
                                with ui.Card():
                                    ui.Text("Controls and states", size=20, weight="bold")
                                    ui.Text("Project progress", muted=True)
                                    progress = ui.Progress(value=64)
                                    amount = ui.Text("64%", size=24, weight="bold")
                                    ui.Slider(value=64, on_change=lambda value: update_progress(value))
                                    ui.Switch(text="Notifications", checked=True)
                                    ui.SpinBox(value=3, minimum=1, maximum=20)
                                    ui.Separator()
                                    ui.Button("Primary action", on_click=lambda: feedback.set(text="Action completed."))
                                    ui.Button(
                                        "Secondary action",
                                        variant="secondary",
                                        on_click=lambda: feedback.set(text="Secondary action completed."),
                                    )
                                    ui.Button("Unavailable", enabled=False)
                                    ui.Text(
                                        "Controls preserve Qt focus, text selection and events.", muted=True, size=12
                                    )
                    with ui.Page(title="Settings", fill_height=True):
                        with ui.Scroll(fill_height=True):
                            with ui.Card(max_width=650):
                                ui.Text("Customize your workspace", size=22, weight="bold")
                                ui.Text("Changes apply to the entire interface.", muted=True)
                                reduced_toggle = ui.Switch(
                                    text="Reduce motion", on_toggle=lambda value: app.set(reduced_motion=value)
                                )
                                reduced_toggle.bind("checked", app, "reduced_motion")
                                ui.Text("Accent color", weight="bold")
                                with ui.Row():
                                    for label, color in [
                                        ("Violet", "#8b7cf8"),
                                        ("Blue", "#387de8"),
                                        ("Green", "#21856c"),
                                    ]:
                                        ui.Button(label, on_click=lambda color=color: app.set(accent=color))
                                ui.Button(
                                    "Toggle theme",
                                    variant="secondary",
                                    on_click=lambda: set_theme("light" if app.get("theme") == "dark" else "dark"),
                                )
                                ui.Separator()
                                ui.Text("Preferences and layout", size=18, weight="bold")
                                with ui.ToolBar():
                                    ui.Button(
                                        "Save", icon="save", fill_width=False, on_click=lambda: save_preferences()
                                    )
                                    ui.Button(
                                        "Restore",
                                        icon="refresh",
                                        variant="secondary",
                                        fill_width=False,
                                        on_click=lambda: restore_preferences(),
                                    )
                                    ui.IconButton(
                                        "settings",
                                        label="Reset appearance",
                                        on_click=lambda: app.set(theme="dark", accent="#8b7cf8", colors={}),
                                    )
                                autosave_toggle = ui.Switch(
                                    text="Save preferences on close",
                                    checked=settings_path is not None,
                                    on_toggle=lambda enabled: toggle_autosave(enabled),
                                )
                                ui.Text(str(preferences_path), muted=True, size=11)
                                ui.Text(
                                    "Theme, window geometry, panels and column layout are saved. Data and forms stay in memory.",
                                    muted=True,
                                    size=12,
                                )
                                ui.Separator()
                                ui.Text("Icons drawn in Qt", weight="bold")
                                with ui.Row(gap=12):
                                    for icon_name in ui.available_icons():
                                        ui.Icon(icon_name, tooltip=icon_name)
                            ui.Spacer()
                    with ui.Page(title="Resources", fill_height=True):
                        with ui.Scroll(fill_height=True):
                            MotionDemo(name="motion_demo")
                            ui.Button(
                                "Search commands · Ctrl+K", icon="search", variant="secondary", on_click=palette.open
                            )
                            ui.Button(
                                "Try paged data",
                                icon="file",
                                variant="secondary",
                                on_click=lambda: paging_window.open(),
                            )
                            ui.Button("Try context menus", variant="secondary", on_click=lambda: menus_window.open())
                            ui.Button(
                                "Customize table columns", variant="secondary", on_click=lambda: columns_window.open()
                            )
                            ui.Button(
                                "Open professional workbench",
                                icon="settings",
                                variant="secondary",
                                on_click=lambda: workbench_window.open(),
                            )
                            ui.Alert(
                                "Search actions by name, description or category. Use the arrows, Enter and Escape.",
                                tone="info",
                            )
                            with ui.Grid(columns=2, gap=18, min_cell_width=320):
                                with ui.Card():
                                    ui.Text("Form validation", size=19, weight="bold")
                                    form = ui.Form()
                                    with form:
                                        ui.Text("Name", size=12, muted=True)
                                        ui.Input(
                                            name="nome",
                                            placeholder="At least three characters",
                                            required=True,
                                            validator=lambda value: (
                                                None if len(value.strip()) >= 3 else "Use at least three characters."
                                            ),
                                        )
                                        ui.Text("Email", size=12, muted=True)
                                        ui.Input(
                                            name="email",
                                            placeholder="name@example.com",
                                            required=True,
                                            pattern=r"[^\s@]+@[^\s@]+\.[^\s@]+",
                                        )
                                        ui.RadioGroup(name="plano", items=["Personal", "Team", "Company"])
                                    ui.Button("Validate and save", on_click=lambda: save_form())
                                    form_feedback = ui.Alert("Required fields are checked when saving.", tone="info")
                                with ui.Card():
                                    ui.Text("Dialogs and notifications", size=19, weight="bold")
                                    with ui.Row():
                                        ui.Badge("NEW", tone="success")
                                        ui.Badge("EXPERIMENTAL", tone="warning")
                                    ui.Button("Create a project with details", on_click=lambda: create_dialog.open())
                                    ui.Button("Choose file", variant="secondary", on_click=lambda: file_picker.open())
                                    ui.Button(
                                        "Choose folder", variant="secondary", on_click=lambda: folder_picker.open()
                                    )
                                    ui.Button("Choose color", variant="secondary", on_click=lambda: color_picker.open())
                                    ui.Button(
                                        "Show notification",
                                        variant="ghost",
                                        on_click=lambda: app.notify(
                                            "Your interface is ready for new ideas.", kind="success"
                                        ),
                                    )
                                    ui.Separator()
                                    with ui.Row(fill_width=True):
                                        task_busy = ui.Busy(running=False, visible=False)
                                        task_status = ui.Text("Ready for a background calculation.", muted=True)
                                    task_button = ui.Button(
                                        "Run calculation", variant="secondary", on_click=lambda: start_task()
                                    )

                    with ui.Page(title="Composition", fill_height=True):
                        with ui.Scroll(name="composition_scroll", fill_height=True, gap=20):
                            ui.Alert(
                                "Add and remove cards. Navigate between pages without losing data.", tone="success"
                            )
                            ui.Button(
                                "Open document workspace",
                                icon="window",
                                variant="secondary",
                                on_click=lambda: documents_window.open(),
                            )
                            ui.Input(
                                name="persistent_demo",
                                placeholder="Write here: this field stays when you change the cards.",
                            )
                            CounterBoard(name="counter_board")
                            with ui.Card(min_height=330):
                                ui.Text("Navigation with history", size=20, weight="bold")
                                with ui.Row(fill_width=True):
                                    back_button = ui.Button(
                                        "← Back", variant="secondary", on_click=lambda: router.back()
                                    )
                                    forward_button = ui.Button(
                                        "Forward →", variant="secondary", on_click=lambda: router.forward()
                                    )
                                    route_label = ui.Text(muted=True, size=12)
                                router = ui.Router(
                                    name="demo_router",
                                    min_height=220,
                                    fill_height=True,
                                    transition="slide",
                                    transition_duration=180,
                                )
                                back_button.bind("enabled", router, "can_back")
                                forward_button.bind("enabled", router, "can_forward")
                                route_label.bind("text", router, "path", transform=lambda path: f"Route: {path}")

                                @router.route("/")
                                def catalogue(params):
                                    ui.Text("Catalog", size=22, weight="bold")
                                    ui.Text("Detail pages are created only when opened.", muted=True)
                                    ui.Input(
                                        name="catalogue_note", placeholder="Catalog note: preserved when you return."
                                    )
                                    with ui.Row(fill_width=True):
                                        ui.Button("Project 42", on_click=lambda: router.go("/projects/42"))
                                        ui.Button(
                                            "Project 7", variant="secondary", on_click=lambda: router.go("/projects/7")
                                        )
                                        ui.Button(
                                            "Without cache", variant="ghost", on_click=lambda: router.go("/fresh")
                                        )

                                @router.route("/projects/:id")
                                def project_detail(params):
                                    ui.Badge("PAGE CREATED WHEN OPENED", tone="info")
                                    ui.Text(f"Project {params['id']}", size=24, weight="bold")
                                    ui.Input(
                                        name="project_note", placeholder="Project notes: preserved in this session."
                                    )
                                    ui.Button("Back to catalog", variant="secondary", on_click=router.back)

                                @router.route("/fresh", cache=False)
                                def temporary_page(params):
                                    ui.Text("A page without caching", size=22, weight="bold")
                                    ui.Text("This field starts empty whenever you return to this page.", muted=True)
                                    ui.Input(placeholder="Temporary text")
                                    ui.Button("Back", variant="secondary", on_click=router.back)

                    with ui.Page(title="Data", fill_height=True):
                        with ui.ToolBar(fill_width=True):
                            ui.Icon("file")
                            ui.Text("Data and windows", size=20, weight="bold")
                            ui.Spacer(fill_height=False)
                            ui.IconButton("file", label="Open paged data", on_click=lambda: paging_window.open())
                            ui.IconButton(
                                "save", label="Export view to CSV", on_click=lambda: inventory_exporter.open()
                            )
                            ui.IconButton("refresh", label="Clear filter", on_click=lambda: clear_inventory_filter())
                            ui.Button("Inspector", icon="window", fill_width=False, on_click=lambda: inspector.open())
                        workspace_note = ui.Input(
                            name="workspace_note", placeholder="Note shared with the inspector window"
                        )
                        with ui.Split(name="workspace_panels", fill_width=True, fill_height=True):
                            with ui.Column(width=225, min_width=150):
                                ui.Text("Explorer", weight="bold")
                                with ui.Row(fill_width=True):
                                    ui.Button(
                                        "Expand", variant="secondary", on_click=lambda: workspace_tree.expand_all()
                                    )
                                    ui.Button(
                                        "Collapse", variant="ghost", on_click=lambda: workspace_tree.collapse_all()
                                    )
                                workspace_tree = ui.Tree(
                                    name="workspace_tree",
                                    editable=True,
                                    fill_height=True,
                                    nodes=[
                                        {
                                            "id": "inventory",
                                            "text": "Inventory",
                                            "children": [
                                                {"id": "all", "text": "All products", "data": {"filter": ""}},
                                                {
                                                    "id": "available",
                                                    "text": "Available",
                                                    "data": {"filter": "Available"},
                                                },
                                                {"id": "restock", "text": "Restock", "data": {"filter": "Restock"}},
                                            ],
                                        },
                                        {
                                            "id": "projects",
                                            "text": "Projects",
                                            "children": [
                                                {
                                                    "id": "project42",
                                                    "text": "Project 42",
                                                    "data": {"filter": "Component 42"},
                                                },
                                                {
                                                    "id": "project7",
                                                    "text": "Project 7",
                                                    "data": {"filter": "Component 7"},
                                                },
                                            ],
                                        },
                                    ],
                                    on_select=lambda node: select_tree_node(node),
                                )
                            with ui.Column(fill_width=True, fill_height=True):
                                with ui.Row(fill_width=True):
                                    inventory_search = ui.Input(
                                        name="inventory_search",
                                        placeholder="Filter records…",
                                        on_input=lambda text: advanced_table.filter(text),
                                    )
                                    ui.Button("+ Record", fill_width=False, on_click=lambda: append_inventory())
                                advanced_table = ui.DataTable(
                                    name="advanced_table",
                                    model=inventory,
                                    editable=True,
                                    multiple=True,
                                    fill_height=True,
                                    column_widths=[150, 210, 95, 110, 150],
                                    on_edit=lambda cell: workspace_status.set(
                                        text=f"Row {cell['row'] + 1} updated in the shared model."
                                    ),
                                )
                                selection_info = ui.Text(size=12, muted=True)
                                selection_info.bind(
                                    "text",
                                    advanced_table,
                                    "selected_rows",
                                    transform=lambda rows: (
                                        f"{len(rows)} row(s) selected. Use Ctrl/Shift for multiple selection."
                                    ),
                                )
                        workspace_status = ui.Text("Resize columns. Double-click a cell to edit.", muted=True, size=12)

        with ui.Window(
            title="Aurora • Data inspector",
            width=800,
            height=600,
            name="inspector",
            on_close=lambda: workspace_status.set(text="Inspector closed; data was preserved."),
        ) as inspector:
            with ui.Column(padding=24, fill_width=True, fill_height=True):
                ui.Text("A second window, the same data", size=23, weight="bold")
                ui.Text("Model edits appear in both tables. Filters and selection are independent.", muted=True)
                inspector_note = ui.Input(
                    name="inspector_note",
                    placeholder="Shared note",
                    on_input=lambda text: workspace_note.set(text=text),
                )
                inspector_note.bind("text", workspace_note, "text")
                ui.DataTable(
                    name="inspector_records",
                    model=inventory,
                    editable=True,
                    fill_height=True,
                    column_widths=[140, 200, 90, 100, 150],
                )
                ui.Button("Close this window", variant="secondary", on_click=inspector.close)

        with ui.Window(
            title="Aurora • Paged data", name="paging", width=1000, height=720, min_width=600, min_height=480
        ) as paging_window:
            with ui.Column(padding=24, fill_width=True, fill_height=True):
                PagedDataDemo(name="paging_demo", fill_height=True)

        with ui.Window(
            title="Aurora • Documents", name="documents", width=1000, height=740, min_width=600, min_height=520
        ) as documents_window:
            with ui.Column(padding=24, fill_width=True, fill_height=True):
                DocumentsDemo(name="documents_demo", fill_height=True)

        with ui.Window(
            title="Aurora • Context menus", name="context_menus", width=1000, height=720, min_width=600, min_height=520
        ) as menus_window:
            with ui.Column(padding=24, fill_width=True, fill_height=True):
                ContextMenusDemo(name="context_demo", fill_height=True)

        with ui.Window(
            title="Aurora • Customizable columns", name="columns", width=1000, height=720, min_width=600, min_height=520
        ) as columns_window:
            with ui.Column(padding=24, fill_width=True, fill_height=True):
                ColumnsDemo(name="columns_demo", fill_height=True)

        with ui.Window(
            title="Aurora • Professional workbench",
            name="workbench",
            width=1200,
            height=820,
            min_width=760,
            min_height=600,
        ) as workbench_window:
            with ui.Column(padding=20, fill_width=True, fill_height=True):
                WorkbenchDemo(name="workbench_demo", fill_height=True)

        create_dialog = ui.Dialog(
            title="New project", message="Give your next project a name.", accept_text="", cancel_text="Close"
        )
        with create_dialog:
            project_form = ui.Form()
            with project_form:
                project_name = ui.Input(name="nome", placeholder="Project name", required=True)
                project_area = ui.Select(name="area", items=["Design", "Development", "Research"])
            project_error = ui.Text("", color="#ed718b", size=12)
            ui.Button("Create project", on_click=lambda: create_named_project())
        about_dialog = ui.Dialog(
            title="Aurora UI Studio",
            message=f"Python API independent of Tkinter.\nQt Quick renders the interface.\nRelease candidate {ui.__version__}.",
            accept_text="Close",
            cancel_text="",
        )
        file_picker = ui.FileDialog(
            on_accept=lambda paths: app.notify("Selected: " + ", ".join(paths)), folder=str(Path.home())
        )
        folder_picker = ui.FolderDialog(
            on_accept=lambda folder: app.notify("Folder: " + folder), folder=str(Path.home())
        )
        color_picker = ui.ColorDialog(on_accept=lambda color: app.set(accent=color))
        export_picker = ui.FileDialog(
            title="Export projects",
            mode="save",
            filters=["CSV (*.csv)"],
            on_accept=lambda paths: export_projects(paths),
        )
        inventory_exporter = ui.FileDialog(
            title="Export current view",
            mode="save",
            filters=["CSV (*.csv)"],
            on_accept=lambda paths: export_inventory(paths),
        )

    def get_preferences():
        nonlocal preferences
        if preferences is None:
            preferences = ui.Settings(preferences_path)
        return preferences

    def save_preferences():
        try:
            app.save_state(get_preferences())
            app.notify("Preferences and layout saved.", kind="success")
        except (OSError, ValueError, RuntimeError) as error:
            app.notify(str(error), kind="error", duration=0)

    def restore_preferences():
        try:
            store = get_preferences().reload()
            restored = app.restore_state(store)
            app.notify("Preferences restored." if restored else "No layout has been saved yet.")
        except (OSError, ValueError, RuntimeError) as error:
            app.notify(str(error), kind="error", duration=0)

    def toggle_autosave(enabled):
        try:
            app.use_settings(get_preferences(), autosave=enabled, restore=False)
        except (OSError, ValueError, RuntimeError) as error:
            autosave_toggle.set(checked=False)
            app.notify(str(error), kind="error", duration=0)

    def clear_inventory_filter():
        inventory_search.set(text="")
        advanced_table.filter("")

    def export_inventory(paths):
        if paths:
            advanced_table.export_csv(paths[0], filtered=True)
            app.notify("View exported to CSV.", kind="success")

    def select_tree_node(node):
        if node and isinstance(node["data"], dict) and "filter" in node["data"]:
            inventory_search.set(text=node["data"]["filter"])
            advanced_table.filter(node["data"]["filter"])
            workspace_status.set(text=f"Selected: {node['text']}")

    def append_inventory():
        index = inventory.rowCount() + 1
        inventory.append_rows([[f"PRD-{index:04}", f"Component {index}", 0, 0.0, "New"]])
        workspace_status.set(text=f"Model with {inventory.rowCount():,} records.")

    def focus_search():
        tabs.set(index=0)
        search.native.forceActiveFocus()

    def edited(cell):
        records[cell["row"]][cell["column"]] = cell["value"]
        status.set(text="Cell updated in this session.")

    def save_form():
        if form.validate():
            form_feedback.set(text=f"Profile for {form.values['nome']} validated in this session.", tone="success")
            app.notify("Form validated.", kind="success")
        else:
            form_feedback.set(text=" · ".join(form.errors.values()), tone="error")

    def create_named_project():
        if not project_form.validate():
            project_error.set(text="Enter the project name.")
            return
        records.append(
            [project_name.get("text"), project_area.get("items")[project_area.get("index")], "Planned", "0%"]
        )
        table.set(rows=records, index=-1)
        project_count.set(text=f"{len(records):02}")
        search.set(text="")
        filter_rows("")
        project_name.set(text="")
        project_error.set(text="")
        create_dialog.close()
        tabs.set(index=0)
        app.notify("Project created in this session.", kind="success")

    def export_projects(paths):
        if paths:
            table.export_csv(paths[0])
            app.notify("Projects exported to CSV.", kind="success")

    def start_task():
        task_button.set(enabled=False)
        task_busy.set(running=True, visible=True)
        task_status.set(text="Calculating… you can keep using the application.")
        app.run_task(lambda: sum(i * i for i in range(2_000_000)), on_success=task_finished, on_error=task_failed)

    def task_finished(result):
        task_button.set(enabled=True)
        task_busy.set(running=False, visible=False)
        task_status.set(text=f"Result: {result:,}")
        app.notify("Calculation finished.", kind="success")

    def task_failed(error):
        task_button.set(enabled=True)
        task_busy.set(running=False, visible=False)
        task_status.set(text=str(error))
        app.notify("Calculation failed.", kind="error")

    def set_theme(theme):
        app.set(theme=theme)

    def filter_rows(value):
        table.filter(value)
        status.set(text="Search updated.")

    def selected(index):
        rows = table.get("rows")
        if 0 <= index < len(rows):
            status.set(text=f"{rows[index][0]} · {rows[index][2]} · {rows[index][3]}")

    def add_project():
        records.append([f"Project {len(records) + 1:02}", "General", "Planned", "0%"])
        project_count.set(text=f"{len(records):02}")
        table.set(rows=records, index=-1)
        filter_rows(search.get("text"))
        tabs.set(index=0)
        status.set(text="Project created in this session.")

    def update_progress(value):
        progress.set(value=value)
        amount.set(text=f"{value:.0f}%")

    if settings_path is not None:
        try:
            app.use_settings(get_preferences())
        except (OSError, ValueError, RuntimeError) as error:
            autosave_toggle.set(checked=False)
            app.notify(str(error), kind="error", duration=0)
    return app


if __name__ == "__main__":
    raise SystemExit(create_app(settings_path="artifacts/showcase-settings.json").run())

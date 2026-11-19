# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Inventory application using only public Aurora UI controls and services."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import sys
import tempfile

import aurora_ui as ui
from .store import InventoryStore, Product, StoreError, checked_values


class InventoryView(ui.View):
    def __init__(self, *, store: InventoryStore, **properties):
        self.store = store
        self.current: Product | None = None
        self.baseline = None
        self.busy = False
        self.pending_close = None
        self._selecting = False
        super().__init__(**properties)

    def compose(self):
        app = self.application
        app.on("close_request", self.request_close)
        with ui.MenuBar(parent=app):
            with ui.Menu("File"):
                self.new_action = ui.Action("New product", shortcut="Ctrl+N", on_trigger=self.new_product)
                self.save_action = ui.Action("Save product", shortcut="Ctrl+S", on_trigger=self.save_product)
                self.delete_action = ui.Action("Delete product…", shortcut="Alt+Delete", on_trigger=self.ask_delete)
                ui.MenuSeparator()
                self.export_action = ui.Action(
                    "Export matching products…", shortcut="Ctrl+E", on_trigger=lambda: self.export_picker.open()
                )
                self.backup_action = ui.Action("Back up database…", on_trigger=lambda: self.backup_picker.open())
                ui.Action("Quit", shortcut="Ctrl+Q", on_trigger=app.close)
            with ui.Menu("View"):
                ui.Action("Focus search", shortcut="Ctrl+F", on_trigger=lambda: self.search.focus())
                ui.Action(
                    "Toggle theme", on_trigger=lambda: app.set(theme="light" if app.get("theme") == "dark" else "dark")
                )
        ui.CommandPalette(parent=app, title="Inventory commands")
        self.export_picker = ui.FileDialog(
            parent=app, title="Export matching products", mode="save", filters=["CSV (*.csv)"], on_accept=self.export
        )
        self.backup_picker = ui.FileDialog(
            parent=app,
            title="Back up inventory database",
            mode="save",
            filters=["SQLite database (*.sqlite3)"],
            on_accept=self.backup,
        )
        self.delete_dialog = ui.Dialog(
            parent=app, title="Delete product?", accept_text="Delete", on_accept=self.confirm_delete
        )
        self.close_dialog = ui.Dialog(
            parent=app,
            title="Unsaved product changes",
            message="Discard the changes and quit?",
            accept_text="Discard and quit",
            cancel_text="Keep editing",
            on_accept=self.discard_and_close,
            on_reject=self.keep_editing,
        )
        ui.Text("Aurora Inventory", size=28, weight="bold")
        ui.Text(
            "Products are stored in a local SQLite database. Save commits a transaction; Reset reloads the saved record.",
            muted=True,
        )
        with ui.ToolBar():
            ui.Button("New", icon="plus", fill_width=False, on_click=self.new_action.trigger)
            ui.Button("Save", icon="save", fill_width=False, on_click=self.save_action.trigger)
            ui.Button("Reset form", variant="secondary", fill_width=False, on_click=self.reset_form)
            ui.Button("Delete…", variant="danger", fill_width=False, on_click=self.delete_action.trigger)
            ui.Spacer(fill_height=False)
            ui.IconButton("file", label="Export all matching products to CSV", on_click=self.export_action.trigger)
            ui.IconButton("folder", label="Back up the database", on_click=self.backup_action.trigger)
        with ui.Row(fill_width=True):
            self.search = ui.Input(
                name="inventory_search",
                placeholder="Search SKU or product name…",
                accessible_name="Search inventory",
                on_submit=lambda text: self.refresh(),
            )
            ui.Button("Search", icon="search", fill_width=False, on_click=self.refresh)

        def load(request):
            products, total = self.store.page(request.offset, request.limit, request.query.get("search", ""))
            return ui.PageResult([product.row() for product in products], total=total)

        self.model = ui.PagedTableModel(
            ["ID", "SKU", "Name", "Quantity", "Unit price", "Active"],
            load,
            app=app,
            page_size=100,
            types=[int, str, str, int, str, bool],
        )
        with ui.Split(name="inventory_layout", fill_width=True, fill_height=True):
            with ui.Column(fill_width=True, fill_height=True, min_width=280):
                self.table = ui.DataTable(
                    name="inventory_products",
                    model=self.model,
                    fill_height=True,
                    accessible_name="Saved products",
                    accessible_description="Select a row to edit its product in the form.",
                    column_widths=[75, 130, 240, 100, 110, 80],
                    hidden_columns=[0],
                    column_cells=[
                        ui.Cell.text(),
                        ui.Cell.text(),
                        ui.Cell.text(),
                        ui.Cell.text(),
                        ui.Cell.text(),
                        ui.Cell.checkbox(),
                    ],
                    on_select=self.select_product,
                )
            with ui.Scroll(width=300, min_width=250, max_width=420, fill_width=False, fill_height=True):
                self.record_title = ui.Text("New product", size=19, weight="bold")
                with ui.Form() as self.form:
                    ui.Text("SKU", size=12, muted=True)
                    self.sku = ui.Input(name="sku", placeholder="SKU", required=True, accessible_name="Product SKU")
                    ui.Text("Product name", size=12, muted=True)
                    self.product_name = ui.Input(
                        name="product_name", placeholder="Product name", required=True, accessible_name="Product name"
                    )
                    ui.Text("Quantity", size=12, muted=True)
                    self.quantity = ui.SpinBox(
                        name="quantity", value=0, minimum=0, maximum=2_000_000_000, accessible_name="Quantity in stock"
                    )
                    ui.Text("Unit price", size=12, muted=True)
                    self.price = ui.Input(
                        name="price",
                        text="0.00",
                        placeholder="0.00",
                        required=True,
                        accessible_name="Unit price",
                        accessible_description="Use a nonnegative decimal amount with at most two decimal places.",
                    )
                    self.active = ui.CheckBox(name="active", text="Active product", checked=True)
                self.form_status = ui.Text(
                    "Complete the form and choose Save to create a product.", size=12, muted=True
                )
        self.status = ui.Text("Ready", size=12, muted=True)
        for field in (self.sku, self.product_name, self.quantity, self.price, self.active):
            field.stateChanged.connect(self.form_changed)
        self.baseline = self.values()
        self.update_actions()

    def values(self):
        return (
            self.sku.get("text"),
            self.product_name.get("text"),
            self.quantity.get("value"),
            self.price.get("text"),
            self.active.get("checked"),
        )

    @property
    def dirty(self):
        return self.baseline is not None and self.values() != self.baseline

    def form_changed(self):
        if not self._removed:
            self.application.cancel_close()
            self.update_actions()

    def update_actions(self):
        ready = not self.busy
        self.save_action.set(enabled=ready)
        self.new_action.set(enabled=ready)
        self.delete_action.set(enabled=ready and self.current is not None and not self.dirty)
        self.export_action.set(enabled=ready)
        self.backup_action.set(enabled=ready)
        self.form.set(enabled=ready)
        self.form_status.set(
            text="Saving or exporting…"
            if self.busy
            else ("Unsaved changes" if self.dirty else "Saved record" if self.current else "New product")
        )

    def show_product(self, product):
        self.current = product
        values = (
            (product.sku, product.name, product.quantity, product.price, product.active)
            if product
            else ("", "", 0, "0.00", True)
        )
        self.baseline = None
        self.sku.set(text=values[0], error="")
        self.product_name.set(text=values[1], error="")
        self.quantity.set(value=values[2])
        self.price.set(text=values[3], error="")
        self.active.set(checked=values[4])
        self.baseline = self.values()
        self.record_title.set(text=f"Product #{product.id}" if product else "New product")
        self.update_actions()

    def guard_draft(self):
        if self.dirty:
            self.application.notify("Save or reset your changes before switching products.", kind="warning")
            return False
        return not self.busy

    def new_product(self):
        if self.guard_draft():
            self.show_product(None)
            self._selecting = True
            try:
                self.table.select_rows([])
            finally:
                self._selecting = False
            self.sku.focus()

    def reset_form(self):
        if self.busy:
            return
        try:
            self.show_product(self.store.get(self.current.id) if self.current else None)
        except StoreError as error:
            self.show_product(None)
            self.application.notify(str(error), kind="error")
            self.refresh()

    def select_product(self, row):
        if self._selecting or row < 0:
            return
        identifier = self.model.row(row)[0]
        if self.current is not None and identifier == self.current.id:
            return
        if not self.guard_draft():
            self._selecting = True
            try:
                previous = next(
                    (i for i, value in enumerate(self.model.rows) if self.current and value[0] == self.current.id), -1
                )
                self.table.select_rows([] if previous < 0 else [previous])
            finally:
                self._selecting = False
            return
        try:
            self.show_product(self.store.get(identifier))
        except StoreError as error:
            self.application.notify(str(error), kind="error")

    def refresh(self):
        self.model.reload(query={"search": self.search.get("text")})

    def work(self, task, on_success):
        if self.busy:
            return
        self.busy = True
        self.update_actions()

        def success(result):
            if self._removed:
                return
            self.busy = False
            on_success(result)
            self.update_actions()

        def failure(error):
            if self._removed:
                return
            self.busy = False
            self.update_actions()
            self.application.notify(str(error), kind="error", duration=0)

        self.application.run_task(task, on_success=success, on_error=failure)

    def save_product(self):
        if self.busy or not self.form.validate():
            return
        values = self.values()
        try:
            checked_values(*values)
        except ValueError as error:
            self.application.notify(str(error), kind="error")
            return
        current = self.current

        def save():
            return self.store.update(current.id, current.revision, *values) if current else self.store.create(*values)

        def saved(product):
            self.show_product(product)
            self.refresh()
            self.status.set(text=f"Saved {product.sku} · revision {product.revision}")

        self.work(save, saved)

    def ask_delete(self):
        if self.current is not None and not self.busy and not self.dirty:
            self._delete_target = self.current
            self.delete_dialog.set(
                message=f"Delete {self.current.sku} — {self.current.name}? This removes the saved record."
            )
            self.delete_dialog.open()

    def confirm_delete(self):
        target = getattr(self, "_delete_target", None)
        if target is None:
            return
        self._delete_target = None

        def deleted(result):
            self.show_product(None)
            self.refresh()
            self.status.set(text=f"Deleted {target.sku}")

        self.work(lambda: self.store.delete(target.id, target.revision), deleted)

    def export(self, paths):
        if paths:
            search = self.search.get("text")
            self.work(
                lambda: self.store.export_csv(paths[0], search), lambda path: self.status.set(text=f"Exported {path}")
            )

    def backup(self, paths):
        if paths:
            self.work(lambda: self.store.backup(paths[0]), lambda path: self.status.set(text=f"Backup saved: {path}"))

    def request_close(self, request):
        if self.busy:
            self.application.notify("Wait for the current operation to finish before quitting.", kind="info")
            request.reject()
        elif not self.dirty:
            request.accept()
        else:
            self.pending_close = request
            request.on_resolved(self.close_resolved)
            self.close_dialog.open()

    def close_resolved(self, request):
        if self.pending_close is request:
            self.pending_close = None
            self.close_dialog.close()

    def discard_and_close(self):
        request = self.pending_close
        if request:
            request.accept()

    def keep_editing(self):
        request = self.pending_close
        if request:
            request.reject()


def create_app(data_dir: str | Path, *, preferences=True):
    directory = Path(data_dir)
    store = InventoryStore(directory / "inventory.sqlite3")
    app = ui.App(title="Aurora Inventory", width=1200, height=820)
    with app:
        with ui.Column(padding=24, fill_width=True, fill_height=True):
            InventoryView(name="inventory_app", store=store, fill_height=True)
    if preferences:
        app.use_settings(ui.Settings(directory / "preferences.json"))
    return app


def main(argv=None):
    parser = argparse.ArgumentParser(description="Aurora Inventory: a persistent SQLite desktop application")
    parser.add_argument("--data-dir", type=Path)
    parser.add_argument("--smoke-test", action="store_true")
    args = parser.parse_args(argv)
    temporary = (
        tempfile.TemporaryDirectory(prefix="aurora-inventory-") if args.smoke_test and args.data_dir is None else None
    )
    directory = args.data_dir or (
        Path(temporary.name)
        if temporary
        else Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "aurora-inventory"
    )
    try:
        app = create_app(directory, preferences=not args.smoke_test)
        if args.smoke_test:
            from PySide6.QtCore import QTimer

            app.build()
            QTimer.singleShot(300, app.close)
        return app.run()
    except (StoreError, OSError) as error:
        print(str(error), file=sys.stderr)
        return 1
    finally:
        if temporary:
            temporary.cleanup()


if __name__ == "__main__":
    raise SystemExit(main())

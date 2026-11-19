# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Transactional SQLite inventory with stable IDs and optimistic concurrency."""

from __future__ import annotations

from contextlib import contextmanager
import csv
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
import os
from pathlib import Path
import sqlite3
import tempfile
from typing import Iterator

APPLICATION_ID = 0x41555249
SCHEMA_VERSION = 1


class StoreError(RuntimeError):
    """Storage failure suitable for presentation without a Python traceback."""


class ConflictError(StoreError):
    """The record was changed or deleted after it was opened."""


@dataclass(frozen=True)
class Product:
    id: int
    sku: str
    name: str
    quantity: int
    price_cents: int
    active: bool
    revision: int

    @property
    def price(self) -> str:
        return f"{self.price_cents // 100}.{self.price_cents % 100:02}"

    def row(self) -> list:
        return [self.id, self.sku, self.name, self.quantity, self.price, self.active]


def checked_values(sku: str, name: str, quantity: int, price: str, active: bool) -> tuple:
    if not isinstance(sku, str) or not sku.strip() or len(sku.strip()) > 80:
        raise ValueError("SKU is required and must contain at most 80 characters.")
    if not isinstance(name, str) or not name.strip() or len(name.strip()) > 200:
        raise ValueError("Product name is required and must contain at most 200 characters.")
    if type(quantity) is not int or not 0 <= quantity <= 2_000_000_000:
        raise ValueError("Quantity must be a nonnegative integer up to 2,000,000,000.")
    if type(active) is not bool:
        raise ValueError("Active must be a boolean.")
    try:
        amount = Decimal(str(price))
        if not amount.is_finite() or amount < 0 or amount > Decimal("999999999.99") or amount.as_tuple().exponent < -2:
            raise ValueError("Price must be nonnegative with at most two decimal places.")
        cents = int(amount * 100)
    except (InvalidOperation, TypeError):
        raise ValueError("Enter a valid decimal price, such as 19.95.") from None
    return sku.strip(), name.strip(), quantity, cents, int(active)


class InventoryStore:
    def __init__(self, path: str | Path):
        self.path = Path(path).expanduser().resolve()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._connection() as db:
            identity = db.execute("PRAGMA application_id").fetchone()[0]
            version = db.execute("PRAGMA user_version").fetchone()[0]
            tables = db.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            ).fetchall()
            if identity not in (0, APPLICATION_ID) or version > SCHEMA_VERSION or identity == 0 and tables:
                raise StoreError("This database is not a supported Aurora Inventory database.")
            if version == 0:
                db.executescript("""
                    BEGIN IMMEDIATE;
                    CREATE TABLE products (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        sku TEXT NOT NULL COLLATE NOCASE UNIQUE CHECK(length(trim(sku)) BETWEEN 1 AND 80),
                        name TEXT NOT NULL CHECK(length(trim(name)) BETWEEN 1 AND 200),
                        quantity INTEGER NOT NULL CHECK(quantity BETWEEN 0 AND 2000000000),
                        price_cents INTEGER NOT NULL CHECK(price_cents BETWEEN 0 AND 99999999999),
                        active INTEGER NOT NULL CHECK(active IN (0,1)),
                        revision INTEGER NOT NULL DEFAULT 1
                    );
                    PRAGMA application_id=1096110665;
                    PRAGMA user_version=1;
                    COMMIT;
                """)
            elif identity != APPLICATION_ID:
                raise StoreError("The database identity is missing or invalid.")

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        connection = None
        try:
            connection = sqlite3.connect(self.path, timeout=5)
            connection.row_factory = sqlite3.Row
            with connection:
                yield connection
        except sqlite3.IntegrityError as error:
            raise ValueError("SKU must be unique. Check the product values.") from error
        except sqlite3.Error as error:
            raise StoreError(f"Database operation failed: {error}") from error
        finally:
            if connection is not None:
                connection.close()

    @staticmethod
    def _product(row: sqlite3.Row) -> Product:
        return Product(
            row["id"],
            row["sku"],
            row["name"],
            row["quantity"],
            row["price_cents"],
            bool(row["active"]),
            row["revision"],
        )

    def get(self, identifier: int) -> Product:
        with self._connection() as db:
            row = db.execute("SELECT * FROM products WHERE id=?", (identifier,)).fetchone()
        if row is None:
            raise ConflictError("This product no longer exists. Reload the inventory.")
        return self._product(row)

    def create(self, sku: str, name: str, quantity: int, price: str, active: bool = True) -> Product:
        values = checked_values(sku, name, quantity, price, active)
        with self._connection() as db:
            cursor = db.execute("INSERT INTO products(sku,name,quantity,price_cents,active) VALUES(?,?,?,?,?)", values)
            row = db.execute("SELECT * FROM products WHERE id=?", (cursor.lastrowid,)).fetchone()
        return self._product(row)

    def update(
        self, identifier: int, revision: int, sku: str, name: str, quantity: int, price: str, active: bool = True
    ) -> Product:
        values = checked_values(sku, name, quantity, price, active)
        with self._connection() as db:
            cursor = db.execute(
                "UPDATE products SET sku=?,name=?,quantity=?,price_cents=?,active=?,revision=revision+1 WHERE id=? AND revision=?",
                (*values, identifier, revision),
            )
            if cursor.rowcount != 1:
                raise ConflictError(
                    "This product changed in another operation. Reset the form and reload it before saving."
                )
            row = db.execute("SELECT * FROM products WHERE id=?", (identifier,)).fetchone()
        return self._product(row)

    def delete(self, identifier: int, revision: int) -> None:
        with self._connection() as db:
            cursor = db.execute("DELETE FROM products WHERE id=? AND revision=?", (identifier, revision))
            if cursor.rowcount != 1:
                raise ConflictError("This product changed or was deleted. Reload it before deleting.")

    @staticmethod
    def _search(search: str) -> tuple[str, ...]:
        escaped = search.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        return (f"%{escaped}%",) * 2

    def page(self, offset: int, limit: int, search: str = "") -> tuple[list[Product], int]:
        if type(offset) is not int or offset < 0 or type(limit) is not int or not 1 <= limit <= 10000:
            raise ValueError("Invalid page range.")
        with self._connection() as db:
            db.execute("BEGIN")
            total = db.execute(
                "SELECT COUNT(*) FROM products WHERE sku LIKE ? ESCAPE '\\' OR name LIKE ? ESCAPE '\\'",
                self._search(search),
            ).fetchone()[0]
            rows = db.execute(
                "SELECT * FROM products WHERE sku LIKE ? ESCAPE '\\' OR name LIKE ? ESCAPE '\\' ORDER BY name COLLATE NOCASE,id LIMIT ? OFFSET ?",
                (*self._search(search), limit, offset),
            ).fetchall()
        return [self._product(row) for row in rows], total

    def export_csv(self, destination: str | Path, search: str = "") -> Path:
        destination = Path(destination).expanduser().resolve()
        if destination == self.path:
            raise ValueError("The export destination cannot replace the database.")
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", newline="", dir=destination.parent, delete=False
            ) as stream:
                temporary = Path(stream.name)
                writer = csv.writer(stream)
                writer.writerow(["ID", "SKU", "Name", "Quantity", "Unit price", "Active"])
                with self._connection() as db:
                    cursor = db.execute(
                        "SELECT * FROM products WHERE sku LIKE ? ESCAPE '' OR name LIKE ? ESCAPE '' ORDER BY name COLLATE NOCASE,id",
                        self._search(search),
                    )
                    for row in cursor:
                        writer.writerow(self._product(row).row())
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, destination)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
        return destination

    def backup(self, destination: str | Path) -> Path:
        destination = Path(destination).expanduser().resolve()
        if destination == self.path:
            raise ValueError("A backup cannot overwrite the open database.")
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(dir=destination.parent, delete=False) as stream:
                temporary = Path(stream.name)
            with self._connection() as source:
                target = sqlite3.connect(temporary)
                try:
                    source.backup(target)
                finally:
                    target.close()
            os.replace(temporary, destination)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
        return destination

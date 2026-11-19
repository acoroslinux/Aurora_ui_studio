# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Explicit JSON preferences with defensive copies and atomic file replacement."""

from copy import deepcopy
import json
import os
from pathlib import Path
from threading import RLock
import tempfile


class SettingsError(ValueError):
    pass


class Settings:
    def __init__(self, path, *, defaults=None):
        self.path = Path(path).expanduser()
        self._lock = RLock()
        self._defaults = self._checked({} if defaults is None else defaults)
        self._values = deepcopy(self._defaults)
        self.reload()

    @staticmethod
    def _checked(values):
        if not isinstance(values, dict) or not all(isinstance(key, str) for key in values):
            raise SettingsError("Settings must be a dictionary with string keys")
        try:
            json.dumps(values, allow_nan=False)
        except (TypeError, ValueError) as error:
            raise SettingsError("Settings must contain finite JSON values") from error
        return deepcopy(values)

    def get(self, key, default=None):
        with self._lock:
            return deepcopy(self._values.get(key, default))

    def set(self, key, value):
        self.update({key: value})
        return self

    def update(self, values):
        values = self._checked(values)
        with self._lock:
            self._values.update(values)
        return self

    def remove(self, key):
        with self._lock:
            self._values.pop(key, None)
        return self

    def reload(self):
        with self._lock:
            if not self.path.exists():
                self._values = deepcopy(self._defaults)
                return self
            try:
                payload = json.loads(self.path.read_text(encoding="utf-8"))
                if not isinstance(payload, dict) or payload.get("version") != 1 or "values" not in payload:
                    raise SettingsError("Unknown settings format")
                values = self._checked(payload["values"])
            except (UnicodeError, json.JSONDecodeError, SettingsError) as error:
                raise SettingsError(f"Invalid settings file: {self.path}") from error
            self._values = {**deepcopy(self._defaults), **values}
        return self

    def save(self):
        with self._lock:
            payload = json.dumps({"version": 1, "values": self._values}, ensure_ascii=False, allow_nan=False, indent=2)
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temporary = None
            try:
                with tempfile.NamedTemporaryFile(
                    mode="w",
                    encoding="utf-8",
                    dir=self.path.parent,
                    prefix=f".{self.path.name}.",
                    suffix=".tmp",
                    delete=False,
                ) as stream:
                    temporary = Path(stream.name)
                    stream.write(payload + "\n")
                    stream.flush()
                    os.fsync(stream.fileno())
                os.replace(temporary, self.path)
            finally:
                if temporary is not None:
                    temporary.unlink(missing_ok=True)
        return self

# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Lazy route factories, parameterized paths and per-visit navigation history."""

from copy import deepcopy
import json
import re

from .components import Column


class Router(Column):
    """A layout that activates one lazy route view at a time.

    @router.route('/items/:id') registers a function receiving a params dict.
    Build controls inside that function; Router supplies their parent layout.
    """

    defaults = {
        "path": "",
        "params": {},
        "can_back": False,
        "can_forward": False,
        "transition": "none",
        "transition_duration": 180,
    }
    events = ("navigate",)

    def __init__(self, *, initial="/", **properties):
        self._routes = []
        self._cache = {}
        self._current = None
        self._current_key = None
        self._current_cached = False
        self._history = []
        self._cursor = -1
        self._navigating = False
        self.initial = initial
        super().__init__(**properties)

    def _validate(self, properties):
        super()._validate(properties)
        if "transition" in properties and properties["transition"] not in {"none", "fade", "slide"}:
            raise ValueError("Unknown transition")
        if "transition_duration" in properties and (
            type(properties["transition_duration"]) is not int or not 0 <= properties["transition_duration"] < 2**31
        ):
            raise ValueError("transition_duration must be a nonnegative integer")

    @staticmethod
    def _path(path):
        if not isinstance(path, str) or not path.startswith("/") or "?" in path or "#" in path:
            raise ValueError("Use a route path starting with /, without a query or fragment")
        path = path.rstrip("/") or "/"
        if "//" in path:
            raise ValueError("Invalid route path")
        return path

    def route(self, path, *, cache=True):
        path = self._path(path)
        if any(route[0] == path for route in self._routes):
            raise ValueError(f"Route already registered: {path}")
        names, parts = [], []
        for part in path.split("/"):
            if part.startswith(":"):
                name = part[1:]
                if not name.isidentifier() or name in names:
                    raise ValueError("Invalid or duplicate parameter name")
                names.append(name)
                parts.append(f"(?P<{name}>[^/]+)")
            else:
                parts.append(re.escape(part))
        pattern = re.compile("/".join(parts))

        def register(factory):
            if not callable(factory):
                raise TypeError("The page factory must be callable")
            if any(route[0] == path for route in self._routes):
                raise ValueError(f"Route already registered: {path}")
            self._routes.append((path, pattern, factory, bool(cache), len(names)))
            return factory

        return register

    def _resolve(self, path, params):
        path = self._path(path)
        for _, pattern, factory, cached, _ in sorted(self._routes, key=lambda route: route[4]):
            match = pattern.fullmatch(path)
            if match:
                captures = match.groupdict()
                for name, value in captures.items():
                    if name in params and str(params[name]) != value:
                        raise ValueError(f"The parameter {name} conflicts with the path")
                values = {**captures, **deepcopy(params)}
                key = (path, json.dumps(values, sort_keys=True, allow_nan=False))
                return path, values, key, factory, cached
        raise KeyError(f"Route not found: {path}")

    @property
    def current(self):
        return self._current

    @property
    def history(self):
        return [{"path": path, "params": deepcopy(params)} for path, params in self._history]

    def _activate(self, resolved):
        if self._navigating:
            raise RuntimeError("Do not navigate from a page factory")
        path, params, key, factory, cached = resolved
        page = self._cache.get(key)
        if page is None:
            self._navigating = True
            page = Column(parent=self, fill_width=True, fill_height=True)
            try:
                with page:
                    factory(deepcopy(params))
                if self._built:
                    self.application.flush()
            except Exception:
                page.remove()
                raise
            finally:
                self._navigating = False
        old = self._current
        if old is not None and old is not page:
            old.stop_animations()
            if self._current_cached:
                old.set(visible=False, opacity=1.0, offset_x=0.0)
            else:
                old.remove()
        page.set(visible=True)
        app = self.application
        transition = self.get("transition")
        if (
            self._built
            and old is not None
            and old is not page
            and transition != "none"
            and not app.get("reduced_motion")
        ):
            page.set(opacity=0.0, offset_x=18.0 if transition == "slide" else 0.0)
            page.animate(opacity=1.0, offset_x=0.0, duration=self.get("transition_duration"))
        else:
            page.set(opacity=1.0, offset_x=0.0)
        if cached:
            self._cache[key] = page
        self._current = page
        self._current_key = key
        self._current_cached = cached
        return path, params

    def _publish(self, path, params):
        self.set(path=path, params=params, can_back=self._cursor > 0, can_forward=self._cursor < len(self._history) - 1)
        self._call_callback("navigate", {"path": path, "params": deepcopy(params)})

    def go(self, path, *, replace=False, **params):
        if self._removed:
            raise RuntimeError("The Router has been removed")
        app = self.application
        if app is not None and app.engine is not None:
            app._runtime.assert_thread()
        resolved = self._resolve(path, params)
        if resolved[2] == self._current_key:
            return self.current
        path, values = self._activate(resolved)
        entry = (path, deepcopy(values))
        if replace and self._cursor >= 0:
            self._history[self._cursor] = entry
        else:
            del self._history[self._cursor + 1 :]
            self._history.append(entry)
            self._cursor = len(self._history) - 1
        self._publish(path, values)
        return self.current

    def back(self):
        if self._cursor <= 0:
            return False
        path, params = self._history[self._cursor - 1]
        path, values = self._activate(self._resolve(path, params))
        self._cursor -= 1
        self._publish(path, values)
        return True

    def forward(self):
        if self._cursor >= len(self._history) - 1:
            return False
        path, params = self._history[self._cursor + 1]
        path, values = self._activate(self._resolve(path, params))
        self._cursor += 1
        self._publish(path, values)
        return True

    def clear_cache(self):
        """Release inactive cached views; history remains and can recreate them."""
        for key, page in list(self._cache.items()):
            if page is not self.current:
                page.remove()
                del self._cache[key]

    def _prepare(self):
        if self.current is None and self.initial is not None:
            self.go(self.initial)

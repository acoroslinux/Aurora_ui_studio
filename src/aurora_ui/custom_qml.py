# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Trusted, application-registered QML component instances."""

from copy import deepcopy
import json

from .core import Component, _AUTO_PARENT, _parent


class QMLComponent(Component):
    """An instance of a component registered with ``App.register_qml_component``."""

    kind = "qml_component"

    def __init__(self, type_name, parent=_AUTO_PARENT, **properties):
        owner = _parent.get() if parent is _AUTO_PARENT else parent
        if owner is not None and not isinstance(owner, Component):
            raise TypeError("parent must be a Component or None")
        app = owner
        while app is not None and app.kind != "app":
            app = app.owner
        if app is None:
            raise ValueError("QMLComponent must be created inside a registered App tree")
        if not isinstance(type_name, str) or type_name not in app._qml_components:
            raise ValueError(f"QML component is not registered: {type_name!r}")
        self.qml_type = type_name
        self._qml_spec = app._qml_components[type_name]
        self.events = ()
        initial = deepcopy(self._qml_spec["properties"])
        initial.update(properties)
        super().__init__(parent, **initial)

    def _validate(self, properties):
        common = properties.keys() & (self.common | self._defaults.keys())
        custom = properties.keys() & self._qml_spec["properties"].keys()
        unknown = properties.keys() - common - custom
        if unknown:
            raise TypeError(f"QMLComponent: unknown properties: {', '.join(sorted(unknown))}")
        Component._validate(self, {key: properties[key] for key in common})
        for key in custom:
            default = self._qml_spec["properties"][key]
            value = properties[key]
            if default is not None and type(value) is not type(default):
                raise TypeError(f"{key} must have the same JSON type as its registered default")
        try:
            json.dumps(properties, allow_nan=False)
        except (TypeError, ValueError) as error:
            raise TypeError("QML component properties must contain finite JSON values") from error

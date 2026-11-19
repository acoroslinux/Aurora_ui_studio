# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Reusable Python components composed from the same public controls."""

from .components import Column


class View(Column):
    """Subclass compose(), defaults and events to define a reusable component.

    compose() runs once, with this View as the implicit parent. Bind child
    properties to this View's state to keep them live after .set().
    """

    def __init__(self, **properties):
        super().__init__(**properties)
        try:
            with self:
                self.compose()
        except Exception:
            if self.owner is not None:
                self.remove()
            raise

    def compose(self):
        pass

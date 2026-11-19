# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""JSON cell configurations, indexed by original model column."""

import math


class Cell:
    @staticmethod
    def text():
        return {"type": "text"}

    @staticmethod
    def checkbox():
        return {"type": "checkbox"}

    @staticmethod
    def select(items):
        if not isinstance(items, (list, tuple)):
            raise TypeError("items must be a list or tuple of strings")
        result = {"type": "select", "items": list(items)}
        validate_cell(result)
        return result

    @staticmethod
    def progress(minimum=0, maximum=100):
        result = {"type": "progress", "minimum": minimum, "maximum": maximum}
        validate_cell(result)
        return result

    @staticmethod
    def image():
        return {"type": "image"}

    @staticmethod
    def button(text="Open"):
        result = {"type": "button", "text": text}
        validate_cell(result)
        return result


def validate_cell(config):
    if not isinstance(config, dict):
        raise TypeError("Each cell configuration must be a dictionary")
    kind = config.get("type", "text")
    fields = {
        "text": set(),
        "checkbox": set(),
        "select": {"items"},
        "progress": {"minimum", "maximum"},
        "image": set(),
        "button": {"text"},
    }
    if not isinstance(kind, str) or kind not in fields or config.keys() - ({"type"} | fields[kind]):
        raise ValueError("Invalid cell type or options")
    if kind == "select" and (
        not isinstance(config.get("items"), list)
        or not config["items"]
        or any(not isinstance(item, str) for item in config["items"])
        or len(set(config["items"])) != len(config["items"])
    ):
        raise ValueError("select requires a nonempty list of unique text options")
    if kind == "progress":
        low, high = config.get("minimum", 0), config.get("maximum", 100)
        if any(type(x) not in (int, float) or not math.isfinite(x) for x in (low, high)) or low >= high:
            raise ValueError("Invalid progress range")
    if kind == "button" and (not isinstance(config.get("text", "Open"), str) or not config.get("text", "Open")):
        raise ValueError("The button requires a text label")

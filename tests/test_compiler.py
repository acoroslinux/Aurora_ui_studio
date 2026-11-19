# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Compiler safety checks that run even on a machine without Qt installed."""

from dataclasses import dataclass, field
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location(
    "aurora_renderer", Path(__file__).parents[1] / "src/aurora_ui/renderer.py"
)
renderer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(renderer)


@dataclass
class Node:
    kind: str
    _state: dict = field(default_factory=dict)
    children: list = field(default_factory=list)

    def walk(self):
        yield self
        for child in self.children:
            yield from child.walk()


class CompilerTests(unittest.TestCase):
    def test_user_text_never_becomes_executable_qml(self):
        malicious = '"; Component.onCompleted: Qt.quit(); //\nHello \\ world café 世界'
        app = Node("app", children=[Node("column", children=[Node("text", {"text": malicious})])])
        source = renderer.render(app)
        self.assertNotIn(malicious, source)
        self.assertIn("text: n2.state.text", source)
        self.assertIn("textFormat: Text.PlainText", source)

    def test_layout_and_accessibility_properties_remain_live_when_unset(self):
        source = renderer.render(Node("app", children=[Node("column", children=[Node("button")])]))
        self.assertIn("enabled: n2.state.enabled ?? true", source)
        self.assertIn("Layout.preferredWidth: n2.state.width ?? -1", source)
        self.assertIn("Accessible.name: n2.state.accessible_name", source)

    def test_tabs_reject_non_pages(self):
        app = Node("app", children=[Node("tabs", children=[Node("button")])])
        with self.assertRaisesRegex(TypeError, "Page"):
            renderer.render(app)

    def test_invalid_root_and_unknown_components_fail_early(self):
        for children in ([], [Node("column"), Node("row")]):
            with self.assertRaises(ValueError):
                renderer.render(Node("app", children=children))
        with self.assertRaisesRegex(ValueError, "renderer"):
            renderer.render(Node("app", children=[Node("unsupported")]))

    def test_every_supported_component_compiles_in_a_tree(self):
        leaves = [
            Node(k)
            for k in (
                "text",
                "button",
                "input",
                "textarea",
                "checkbox",
                "switch",
                "select",
                "slider",
                "spinbox",
                "progress",
                "image",
                "separator",
                "spacer",
                "table",
            )
        ]
        app = Node(
            "app",
            children=[
                Node(
                    "row",
                    children=[
                        Node(
                            "scroll",
                            children=[
                                Node("grid", children=[Node("card", children=leaves)]),
                                Node("tabs", children=[Node("page", children=[Node("column")])]),
                                Node("context_area", children=[Node("text")]),
                            ],
                        )
                    ],
                ),
                Node("context_menu"),
            ],
        )
        source = renderer.render(app)
        for i, _ in enumerate(app.walk()):
            self.assertIn(f'objectName: "node_{i}"', source)
        self.assertIn('n6.dispatch("click", null)', source)


if __name__ == "__main__":
    unittest.main()

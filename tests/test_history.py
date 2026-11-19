# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""History branches, failure semantics and shared-model edits."""

import pytest
import aurora_ui as ui


def test_history_failure_does_not_move_cursor_or_drop_redo(qt):
    stack = ui.UndoStack()
    values = []
    stack.execute("A", lambda: values.append("A"), lambda: values.pop())
    stack.undo()

    def fail():
        raise ValueError("failure")

    with pytest.raises(ValueError):
        stack.execute("B", fail, lambda: None)
    assert values == [] and stack.can_redo and stack.redo_text == "A"
    stack.redo()
    assert values == ["A"]
    stack.execute("Undo error", lambda: None, fail)
    before = stack.state
    with pytest.raises(ValueError):
        stack.undo()
    assert stack.state == before


def test_history_limits_clean_marker_and_branches(qt):
    stack = ui.UndoStack(limit=2)
    values = []
    for text in ("A", "B", "C"):
        stack.execute(text, lambda t=text: values.append(t), lambda: values.pop())
    assert stack.state["count"] == 2 and not stack.is_clean
    stack.mark_clean()
    stack.undo()
    assert not stack.is_clean and stack.redo_text == "C"
    stack.redo()
    assert stack.is_clean
    stack.undo()
    stack.execute("D", lambda: values.append("D"), lambda: values.pop())
    assert not stack.can_redo and values == ["A", "B", "D"] and not stack.is_clean


def test_model_validation_shared_history_and_structural_invalidation(qt):
    stack = ui.UndoStack()
    model = ui.TableModel(
        ["A"], [[1], [2]], types=[int], undo_stack=stack, validators={0: lambda v: "negative" if v < 0 else None}
    )
    assert model.setData(model.index(1, 0), "8")
    assert not model.setData(model.index(1, 0), -1)
    assert stack.state["count"] == 1
    stack.undo()
    assert model.row(1) == [2]
    stack.redo()
    assert model.row(1) == [8]
    with pytest.raises(ValueError):
        model.set_rows([["invalid"]])
    assert stack.can_undo
    model.remove_rows(0)
    assert not stack.can_undo and not stack.can_redo
    assert model.row(0) == [8]


def test_action_labels_and_reentrancy(qt):
    app = ui.App()
    stack = ui.UndoStack(parent=app)
    with app:
        undo, redo = stack.create_actions(app)
        with ui.Column():
            ui.Text("History")
    assert not undo.get("enabled") and not redo.get("enabled")
    values = []
    stack.execute("Edit", lambda: values.append(1), lambda: values.pop())
    assert undo.get("text") == "Undo: Edit" and undo.get("enabled")
    undo.trigger()
    assert values == [] and redo.get("enabled")
    redo.trigger()
    assert values == [1]

    def nested():
        stack.execute("Inside", lambda: None, lambda: None)

    with pytest.raises(RuntimeError):
        stack.execute("Outside", nested, lambda: None)
    assert stack.state["count"] == 1
    app.dispose()

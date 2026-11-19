# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Animation clocks are tested deterministically, with real Qt frames for completion."""

import pytest

pytest.importorskip("PySide6")
from PySide6.QtCore import QEventLoop, QTimer, qInstallMessageHandler
import aurora_ui as ui


def pump(ms=50):
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


@pytest.fixture
def scene(qt):
    logs = []
    previous = qInstallMessageHandler(lambda kind, context, message: logs.append(message))
    app = ui.App()
    with app:
        with ui.Column(fill_height=True) as layout:
            tile = ui.Card()
            with tile:
                ui.Text("Move")
            progress = ui.Progress(value=0)
    app.build()
    yield app, layout, tile, progress
    app.dispose()
    qInstallMessageHandler(previous)
    assert not [m for m in logs if "qrc:/aurora/" in m or "ReferenceError" in m]


def test_tween_clock_pause_resume_finish_and_callback(scene):
    app, _, tile, progress = scene
    done = []
    animation = tile.animate(
        opacity=0.2, offset_x=100, duration=1000, easing="linear", on_finished=lambda: done.append(True)
    )
    assert animation.pause()
    animation.seek(500)
    assert tile.get("opacity") == pytest.approx(0.6)
    assert tile.get("offset_x") == pytest.approx(50)
    assert animation.status == "paused"
    assert animation.resume()
    animation.finish()
    assert animation.status == "finished"
    assert tile.get("opacity") == 0.2 and tile.get("offset_x") == 100
    assert not app._motion_handles
    assert not done
    pump()
    assert done == [True]
    assert not animation.finish()


def test_sequences_start_from_previous_stage_and_parallel(scene):
    app, _, tile, progress = scene
    animation = ui.Sequence(
        ui.Tween(tile, offset_x=100, duration=100, easing="linear"),
        ui.Parallel(
            ui.Tween(tile, offset_x=200, duration=100, easing="linear"),
            ui.Tween(progress, value=100, duration=100, easing="linear"),
        ),
    ).play()
    animation.pause()
    animation.seek(150)
    assert tile.get("offset_x") == pytest.approx(150)
    assert progress.get("value") == pytest.approx(50)
    animation.finish()
    assert tile.get("offset_x") == 200 and progress.get("value") == 100
    with pytest.raises(ValueError):
        ui.Parallel(ui.Tween(tile, opacity=0), ui.Tween(tile, opacity=1)).play()


def test_manual_changes_replacement_removal_and_dispose_cancel(scene):
    app, _, tile, progress = scene
    done = []
    first = tile.animate(opacity=0, duration=1000, on_finished=lambda: done.append(True))
    second = tile.animate(opacity=0.5, duration=1000)
    assert first.status == "cancelled"
    tile.set(opacity=0.8)
    assert second.status == "cancelled"
    third = tile.animate(offset_y=20, duration=1000)
    tile.remove()
    assert third.status == "cancelled"
    other = progress.animate(value=100, duration=1000)
    app.dispose()
    assert other.status == "cancelled"
    assert not done


def test_reduced_motion_finishes_active_and_new_animations(scene):
    app, _, tile, progress = scene
    first = tile.animate(opacity=0.3, duration=1000)
    app.set(reduced_motion=True)
    assert first.status == "finished" and tile.get("opacity") == 0.3
    done = []
    other = ui.Sequence(ui.Tween(progress, value=50), ui.Tween(progress, value=100)).play(
        on_finished=lambda: done.append(True)
    )
    assert other.status == "finished"
    assert progress.get("value") == 100
    pump()
    assert done == [True]
    assert not app._motion_handles


def test_colors_and_natural_completion(scene):
    app, layout, tile, progress = scene
    with layout:
        text = ui.Text("Color")
    app.flush()
    animation = text.animate(color="#ff0000", duration=30)
    pump(100)
    assert animation.status == "finished"
    assert text.get("color") == "#ff0000"
    theme = app.animate(accent="#123456", duration=100)
    theme.finish()
    assert app.get("accent") == "#123456"
    with pytest.raises(ValueError):
        tile.animate(opacity=2)
    with pytest.raises(ValueError):
        tile.animate(offset_x=float("nan"))
    with pytest.raises(ValueError):
        tile.animate(text="no")


def test_collapsible_preserves_fields_and_reduced_motion(scene):
    app, layout, _, _ = scene
    with layout:
        with ui.Collapsible(title="Details", duration=30) as fold:
            field = ui.Input(text="Preserved")
    app.flush()
    fold.expand()
    pump(100)
    native = field.native
    assert fold.get("expanded")
    fold.collapse()
    pump(100)
    fold.expand()
    pump(100)
    assert field.native is native and field.get("text") == "Preserved"
    app.set(reduced_motion=True)
    fold.collapse()
    pump()
    assert not fold.get("expanded")


def test_router_transition_can_be_interrupted_without_losing_state(scene):
    app, layout, _, _ = scene
    with layout:
        router = ui.Router(transition="slide", transition_duration=100)

        @router.route("/")
        def home(params):
            ui.Input(text="Home")

        @router.route("/next")
        def next_page(params):
            ui.Text("Next")

    app.flush()
    original = router.current
    router.go("/next")
    assert router.current._animations
    assert router.back()
    pump(180)
    assert router.current is original
    assert router.current.get("opacity") == 1
    assert router.current.get("offset_x") == 0


def test_validation_does_not_cancel_a_valid_running_animation(scene):
    app, _, tile, _ = scene
    existing = tile.animate(opacity=0.5, duration=1000)
    with pytest.raises(ValueError):
        ui.Sequence(ui.Tween(tile, opacity=0.2), ui.Tween(tile, opacity=2)).play()
    assert existing.running
    with pytest.raises(TypeError):
        ui.Tween("not a component", opacity=0)
    existing.cancel()


def test_theme_animation_does_not_stack_hover_color_behaviors(scene):
    app, layout, _, _ = scene
    with layout:
        button = ui.Button("Theme")
    app.flush()
    handle = app.animate(accent="#ff0000", duration=1000, easing="linear")
    handle.pause()
    handle.seek(500)
    color = button.native.property("background").property("color").name()
    assert color == app.get("accent")
    handle.finish()
    assert button.native.property("background").property("color").name() == "#ff0000"

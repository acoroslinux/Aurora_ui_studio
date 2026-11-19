# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Cancellable Qt-driven tweens over Python component state."""

import math
import sys
from PySide6.QtCore import (
    QAbstractAnimation,
    QEasingCurve,
    QParallelAnimationGroup,
    QSequentialAnimationGroup,
    QVariantAnimation,
)
from PySide6.QtGui import QColor

EASINGS = {
    "linear": QEasingCurve.Type.Linear,
    "in_quad": QEasingCurve.Type.InQuad,
    "out_quad": QEasingCurve.Type.OutQuad,
    "in_out_quad": QEasingCurve.Type.InOutQuad,
    "out_cubic": QEasingCurve.Type.OutCubic,
    "in_out_cubic": QEasingCurve.Type.InOutCubic,
}
NUMERIC = {
    "opacity",
    "scale",
    "rotation",
    "offset_x",
    "offset_y",
    "width",
    "height",
    "gap",
    "padding",
    "radius",
    "size",
    "value",
    "icon_size",
}
COLORS = {"color", "accent"}


class Tween:
    def __init__(self, component, *, duration=250, easing="out_cubic", **targets):
        from .core import Component

        if not isinstance(component, Component):
            raise TypeError("Tween requires a component")
        if type(duration) is not int or not 0 <= duration < 2**31:
            raise ValueError("duration must be a nonnegative integer in milliseconds")
        if easing not in EASINGS:
            raise ValueError("Unknown easing curve")
        if not targets or any(name not in NUMERIC | COLORS for name in targets):
            raise ValueError("Specify animatable properties")
        self.component, self.duration, self.easing = component, duration, easing
        self._targets = dict(targets)

    @property
    def targets(self):
        return dict(self._targets)

    def play(self, *, on_finished=None):
        return Animation(self, on_finished=on_finished)


class _Composition:
    def __init__(self, *steps):
        if not steps or any(not isinstance(step, (Tween, _Composition)) for step in steps):
            raise TypeError("Use Tween, Sequence or Parallel")
        self.steps = tuple(steps)

    def play(self, *, on_finished=None):
        return Animation(self, on_finished=on_finished)


class Sequence(_Composition):
    pass


class Parallel(_Composition):
    pass


def _tweens(plan):
    if isinstance(plan, Tween):
        yield plan
    else:
        for step in plan.steps:
            yield from _tweens(step)


def _channels(plan):
    if isinstance(plan, Tween):
        return {(plan.component, name) for name in plan.targets}
    result = set()
    for step in plan.steps:
        channels = _channels(step)
        if isinstance(plan, Parallel) and result & channels:
            raise ValueError("Parallel branches cannot animate the same property")
        result |= channels
    return result


def _read(component, name):
    value = component.get(name)
    if name in COLORS:
        if not value and name == "color":
            native = component.native.property("color")
            if isinstance(native, QColor) and native.isValid():
                return native
            app = component.application
            value = app.get("colors").get("text", "#f0f1fa" if app.get("theme") == "dark" else "#202438")
        return QColor(value)
    if name in {"width", "height"} and (value is None or value < 0):
        value = component.native.property(name)
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError(f"{name} does not have an initial numeric value")
    return int(value) if component.kind == "spinbox" and name == "value" else float(value)


def _write(component, name, value):
    if isinstance(value, QColor):
        value = value.name(QColor.NameFormat.HexArgb) if value.alpha() != 255 else value.name()
    component._animation_write += 1
    try:
        component.set(**{name: value})
    finally:
        component._animation_write -= 1


class _PropertyTween(QVariantAnimation):
    def __init__(self, handle, tween, name, parent):
        super().__init__(parent)
        self.handle, self.tween, self.name = handle, tween, name
        self.setDuration(tween.duration)
        self.setEasingCurve(EASINGS[tween.easing])

    def updateState(self, new_state, old_state):
        if (
            new_state in {QAbstractAnimation.State.Running, QAbstractAnimation.State.Paused}
            and old_state == QAbstractAnimation.State.Stopped
        ):
            value = _read(self.tween.component, self.name)
            target = self.tween.targets[self.name]
            end = (
                QColor(target)
                if self.name in COLORS
                else (int(target) if self.tween.component.kind == "spinbox" and self.name == "value" else float(target))
            )
            self.setStartValue(value)
            self.setEndValue(end)
        super().updateState(new_state, old_state)

    def updateCurrentValue(self, value):
        if value is not None and self.handle.status in {"running", "paused"} and not self.tween.component._removed:
            try:
                _write(self.tween.component, self.name, value)
            except Exception as error:
                self.handle.cancel()
                self.handle.app.callbackFailed.emit(str(error))
                sys.excepthook(type(error), error, error.__traceback__)


class Animation:
    """A Python handle; Qt groups are owned and released on the App's UI thread."""

    def __init__(self, plan, *, on_finished=None):
        if not isinstance(plan, (Tween, _Composition)):
            raise TypeError("Use Tween, Sequence or Parallel")

        def duration_of(step):
            if isinstance(step, Tween):
                return step.duration
            values = [duration_of(child) for child in step.steps]
            return sum(values) if isinstance(step, Sequence) else max(values)

        if duration_of(plan) >= 2**31:
            raise ValueError("The composition exceeds the duration supported by Qt")
        if on_finished is not None and not callable(on_finished):
            raise TypeError("on_finished must be callable")
        self.plan, self._callback = plan, on_finished
        self._status, self._elapsed = "new", 0
        self._channels = _channels(plan)
        tweens = list(_tweens(plan))
        self.app = tweens[0].component.application
        if self.app is None:
            raise RuntimeError("Animation requires a built application")
        self.app._runtime.assert_thread()
        from PySide6.QtQuick import QQuickItem

        for tween in tweens:
            component = tween.component
            if component._removed or component.application is not self.app or component.native is None:
                raise RuntimeError("Components must belong to the same application and already be built")
            if not isinstance(component.native, QQuickItem) and not (
                component is self.app and set(tween.targets) == {"accent"}
            ):
                raise ValueError("Animation requires a visual component; App only supports accent")
            component._validate(tween.targets)
            for name, value in tween.targets.items():
                if component.kind == "spinbox" and name == "value" and type(value) is not int:
                    raise ValueError("SpinBox requires an integer target")
                if name in COLORS:
                    if not isinstance(value, str) or not QColor(value).isValid():
                        raise ValueError("Invalid animation color")
                elif type(value) not in (int, float) or not math.isfinite(value):
                    raise ValueError("The animation target must be numeric and finite")
                if name in {"width", "height"} and value < 0:
                    raise ValueError("Animate explicit nonnegative dimensions")
                _read(component, name)
        # Validation is complete before stopping another animation.
        for component, name in self._channels:
            previous = component._animations.get(name)
            if previous is not None:
                previous.cancel()
        self._group = self._build(plan, self.app)
        self.duration = self._group.totalDuration()
        for component, name in self._channels:
            component._animations[name] = self
        self.app._motion_handles.add(self)
        for component in {component for component, _ in self._channels}:
            component.motionChanged.emit()
        self._group.finished.connect(self._complete)
        self._status = "running"
        if self.app.get("reduced_motion"):
            self.finish()
        else:
            self._group.start()

    def _build(self, plan, parent):
        group = QSequentialAnimationGroup(parent) if isinstance(plan, Sequence) else QParallelAnimationGroup(parent)
        if isinstance(plan, Tween):
            for name in plan.targets:
                group.addAnimation(_PropertyTween(self, plan, name, group))
        else:
            for child in plan.steps:
                group.addAnimation(self._build(child, group))
        return group

    @property
    def status(self):
        return self._status

    @property
    def running(self):
        return self._status == "running"

    @property
    def current_time(self):
        return self._group.currentTime() if self._group is not None else self._elapsed

    def _release(self):
        for component, name in self._channels:
            if component._animations.get(name) is self:
                del component._animations[name]
        self.app._motion_handles.discard(self)
        for component in {component for component, _ in self._channels}:
            if not component._removed:
                component.motionChanged.emit()
        if self._group is not None:
            self._group.deleteLater()
            self._group = None

    def _complete(self):
        if self._status in {"finished", "cancelled"}:
            return
        self._status, self._elapsed = "finished", self.duration
        self._release()
        callback, self._callback = self._callback, None
        if callback:

            def deliver():
                if not any(component._removed for component, _ in self._channels):
                    callback()

            self.app.call_soon(deliver)

    def pause(self):
        self.app._runtime.assert_thread()
        if self._status != "running":
            return False
        self._status = "paused"
        self._group.pause()
        return True

    def resume(self):
        self.app._runtime.assert_thread()
        if self._status != "paused":
            return False
        self._status = "running"
        self._group.resume()
        return True

    def seek(self, milliseconds):
        self.app._runtime.assert_thread()
        if type(milliseconds) is not int or not 0 <= milliseconds <= self.duration:
            raise ValueError("Time outside the animation duration")
        if self._group is None:
            raise RuntimeError("The animation has already finished")
        self._group.setCurrentTime(milliseconds)
        return self

    def cancel(self):
        if self._status in {"finished", "cancelled"}:
            return False
        self.app._runtime.assert_thread()
        self._elapsed = self.current_time
        self._status = "cancelled"
        self._group.stop()
        self._callback = None
        self._release()
        return True

    def finish(self):
        if self._status in {"finished", "cancelled"}:
            return False
        self.app._runtime.assert_thread()
        self._status = "finishing"
        self._group.stop()
        for tween in _tweens(self.plan):
            for name, value in tween.targets.items():
                if not tween.component._removed:
                    _write(tween.component, name, value)
        self._complete()
        return True

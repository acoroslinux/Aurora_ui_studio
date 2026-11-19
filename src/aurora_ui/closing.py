# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Deferred close decisions and coordinated application exit on the UI thread."""

import sys
import weakref
import shiboken6


class CloseRequest:
    """A one-shot decision. Accepting an exit guard waits for the other guards."""

    def __init__(self, coordinator, attempt, window):
        self._coordinator = weakref.ref(coordinator)
        self._attempt = weakref.ref(attempt)
        self.window = window
        self.reason = "application" if attempt.target.kind == "app" else "window"
        self._status = "pending"
        self._callbacks = []

    @property
    def status(self):
        return self._status

    def accept(self):
        return self._resolve(True)

    def reject(self):
        return self._resolve(False)

    def _resolve(self, accepted):
        coordinator, attempt = self._coordinator(), self._attempt()
        if self._status != "pending" or coordinator is None or attempt is None or not coordinator.active(attempt):
            return False
        coordinator.assert_thread()
        coordinator.resolve(attempt, self, accepted)
        return True

    def on_resolved(self, callback):
        if not callable(callback):
            raise TypeError("callback must be callable")
        coordinator = self._coordinator()
        if coordinator is not None:
            coordinator.assert_thread()
        if self._status == "pending":
            self._callbacks.append(callback)
        elif coordinator is not None and not coordinator.disposed:
            coordinator.call(self.window, callback, self)
        return self

    def _finish(self, status):
        if self._status != "pending":
            return
        self._status = status
        callbacks, self._callbacks = self._callbacks, []
        coordinator = self._coordinator()
        if coordinator is not None:
            for callback in callbacks:
                coordinator.call(self.window, callback, self)


class _Attempt:
    def __init__(self, target, participants, topology):
        self.target = target
        self.participants = participants
        self.topology = topology
        self.handlers = {host: host._callbacks.get("close_request") for host in participants}
        self.requests = []
        self.evaluating = True
        self.scheduled = False


class CloseCoordinator:
    def __init__(self, app):
        self._app_ref = weakref.ref(app)
        self.attempts = {}
        self.bypass = set()
        self.disposed = False

    def assert_thread(self):
        app = self._app_ref()
        if app is None or self.disposed:
            raise RuntimeError("The application has already been disposed")
        app._runtime.assert_thread()

    def active(self, attempt):
        return not self.disposed and self.attempts.get(attempt.target) is attempt

    def call(self, host, callback, request):
        try:
            callback(request)
            return True
        except Exception as error:
            if shiboken6.isValid(host):
                host.callbackFailed.emit(str(error))
            sys.excepthook(type(error), error, error.__traceback__)
            return False

    def _flags(self, attempt, pending):
        from .core import Component

        for host in attempt.participants:
            if shiboken6.isValid(host) and not host._removed:
                # A host may also have a separate pending close attempt.
                value = pending or any(host in other.participants for other in self.attempts.values())
                Component.set(host, close_pending=value)

    def _valid(self, attempt):
        app = self._app_ref()
        return (
            app is not None
            and not app._disposed
            and (attempt.topology is None or tuple(app.windows) == attempt.topology)
            and all(
                shiboken6.isValid(host) and not host._removed and host._callbacks.get("close_request") is callback
                for host, callback in attempt.handlers.items()
            )
        )

    def _drop(self, attempt):
        if self.attempts.get(attempt.target) is attempt:
            del self.attempts[attempt.target]
        self._flags(attempt, False)

    def _invalidate(self, attempt):
        self._drop(attempt)
        for request in attempt.requests:
            request._finish("invalidated")

    def cancel(self, host=None):
        if self.disposed:
            return False
        self.assert_thread()
        matches = [attempt for attempt in self.attempts.values() if host is None or host in attempt.participants]
        for attempt in matches:
            self._invalidate(attempt)
        return bool(matches)

    def topology_changed(self):
        app = self._app_ref()
        attempt = self.attempts.get(app)
        if attempt is not None and not self._valid(attempt):
            self._invalidate(attempt)

    def request(self, target):
        self.assert_thread()
        app = self._app_ref()
        if target in self.bypass or app._closing:
            return True
        global_attempt = self.attempts.get(app)
        if target is not app and global_attempt is not None:
            return False  # Do not close individual windows halfway through exit.
        existing = self.attempts.get(target)
        if existing is not None:
            if not existing.evaluating and all(r.status == "accepted" for r in existing.requests):
                if self._valid(existing):
                    self._drop(existing)
                    return True
                self._invalidate(existing)
            return False
        if target is app:
            self.cancel()  # Exit supersedes pending individual window requests.
        participants = (app, *app.windows) if target is app else (target,)
        attempt = _Attempt(target, participants, tuple(app.windows) if target is app else None)
        attempt.requests = [
            CloseRequest(self, attempt, host) for host in participants if attempt.handlers[host] is not None
        ]
        self.attempts[target] = attempt
        self._flags(attempt, True)
        for request in attempt.requests:
            if not self.active(attempt):
                break
            if not self.call(request.window, attempt.handlers[request.window], request) and self.active(attempt):
                self._invalidate(attempt)
        attempt.evaluating = False
        if not self.active(attempt):
            return False
        if all(r.status == "accepted" for r in attempt.requests):
            if self._valid(attempt):
                self._drop(attempt)
                return True
            self._invalidate(attempt)
        return False

    def resolve(self, attempt, request, accepted):
        if not accepted:
            # Remove the attempt before callbacks can create another one.
            self._drop(attempt)
            request._finish("rejected")
            for other in attempt.requests:
                other._finish("invalidated")
            return
        request._finish("accepted")
        if not self.active(attempt) or attempt.evaluating or attempt.scheduled:
            return
        if all(r.status == "accepted" for r in attempt.requests):
            attempt.scheduled = True
            app = self._app_ref()

            def commit():
                if not self.active(attempt):
                    return
                if not self._valid(attempt):
                    self._invalidate(attempt)
                    return
                target = attempt.target
                if target.native is None or not target.native.isVisible():
                    self._invalidate(attempt)
                    return
                # The second native event consumes the ready attempt without callbacks.
                target.native.close()
                if self.active(attempt):
                    self._invalidate(attempt)

            app.call_soon(commit)

    def force_close(self, window):
        self.bypass.add(window)
        try:
            return window.close()
        finally:
            self.bypass.discard(window)

    def dispose(self):
        if self.disposed:
            return
        self.disposed = True
        for attempt in list(self.attempts.values()):
            self._invalidate(attempt)
        self.bypass.clear()

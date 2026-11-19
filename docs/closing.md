# Deferred window closing and application exit

Available since experimental version 0.10. Examples use `import aurora_ui as ui`.

## Accept or reject closing

App and Window accept `on_close_request`. The handler receives a `CloseRequest` and makes an explicit decision:

```python
def check_close(request):
    if can_close():
        request.accept()
    else:
        request.reject()

app = ui.App(on_close_request=check_close)
# Or window.on("close_request", check_close)
```

Without a handler, closing stays immediate. With one, the request remains pending until accepted/rejected; return values are ignored. This covers native Qt close buttons, `app.close()`, `window.close()` and menu actions invoking them. A handler may decide immediately, open a confirmation or await background work.

## Nonblocking confirmation

```python
pending = None

def check_close(request):
    global pending
    if not has_unsaved_changes():
        request.accept()
        return
    pending = request
    request.on_resolved(clear_confirmation)
    confirmation.open()

def clear_confirmation(request):
    global pending
    if pending is request:
        pending = None
        confirmation.close()

def discard_and_close():
    if pending is not None:
        pending.accept()

def keep_editing():
    if pending is not None:
        pending.reject()

confirmation = ui.Dialog(
    parent=app, title="Close without saving?",
    message="There are unsaved changes.",
    accept_text="Close without saving", cancel_text="Keep editing",
    on_accept=discard_and_close, on_reject=keep_editing,
)
app.on("close_request", check_close)
```

Declare the dialog before building. `on_resolved` lets you close obsolete confirmations, for example when another participant rejects global exit. The full example keeps documents in memory. Tab-close handlers receive a `Page`; App/Window handlers receive `CloseRequest`.

## CloseRequest contract

| Member | Meaning |
| --- | --- |
| `window` | App/Window whose guard received this request |
| `reason` | `"window"` for an individual close, `"application"` for global exit |
| `status` | `pending`, `accepted`, `rejected` or `invalidated` |
| `accept()` | Approve this participant; `True` on its first valid decision |
| `reject()` | Reject the attempt; `True` on its first valid decision |
| `on_resolved(callback)` | Receive this request when resolved; returns the request |

Decisions are one-shot. Repeated/stale responses return `False`. Deferred closing commits on the next UI tick, avoiding destruction inside a confirmation callback.

Resolution callbacks run once when a request leaves pending state. Registering after resolution invokes immediately while the App is active. An accepted participant can still be waiting for others during global exit. Callback failures reach `callbackFailed` and `sys.excepthook`; a guard exception cancels the attempt and preserves open windows.

## Exit with multiple windows

Closing the main window consults App and every managed secondary guard, including hidden windows that may retain data. Nothing closes before all decisions. One rejection cancels the whole exit and invalidates unresolved requests.

```python
def check_secondary(request):
    if not has_unsaved_changes():
        request.accept()
        return
    editor_window.open()
    show_confirmation_for(request)
```

Open a hidden host if its confirmation needs to be visible. Individual window-close attempts can coexist; global exit replaces them with one coordinated attempt. Repeated close gestures are coalesced without duplicating callbacks.

`Window.on_close` and exit autosave happen only after acceptance. Rejection does not save exit preferences or close windows.

## Changes during a pending attempt

```python
def document_changed(text):
    editor_window.cancel_close()
    update_document(text)
```

The application knows when approvals are stale. `window.cancel_close()` cancels its attempt and any participating global exit; `app.cancel_close()` cancels all attempts. Both report whether one existed, including an accepted close still queued for commitment.

Creating/removing a window during global exit invalidates it. Replacing a guard with `.on()` cancels affected decisions. The user can request closing again against current state. `get("close_pending")` is library-managed status; writing it does not accept a request.

## Threads and lifetime

Decide/cancel on the UI thread. Task completion callbacks already run there:

```python
app.run_task(save_document,
    on_success=lambda result: request.accept(),
    on_error=lambda error: request.reject())
```

Stale responses cannot close a window. Cancelling a close does not automatically interrupt a save Future; the application owns task effects.

`close()` returns `True` for an immediately accepted close or an already-hidden secondary window, and `False` for pending/rejected closing. Secondary controls survive for reopening. Accepted exit from `run()` ends with disposal.

`Window.remove()` and `App.dispose()` are explicit final cleanup and do not ask for confirmation; associated requests are invalidated. `set(opened=False)` only hides a secondary. Direct `QGuiApplication.quit()` does not use this close protocol.

## Examples

```bash
/usr/bin/python3 examples/closing.py
/usr/bin/python3 examples/showcase.py
```

Edit a document and use Ctrl+Q or native closing. In the showcase, open **Composition → Open document workspace**, edit text and close that window or choose **File → Quit**. Keep editing preserves fields; Close without saving approves the requested operation. Documents remain session-only.

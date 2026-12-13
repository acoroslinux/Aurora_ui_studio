# CloseRequest

Accept, reject or defer a one-shot coordinated close decision on the UI thread.

**Import:** `from aurora_ui import CloseRequest`  
**Feature guide:** [Read the guide](../closing.md)

## Constructor

```text
CloseRequest(coordinator, attempt, window)
```

| Parameter | Notes |
| --- | --- |
| `coordinator` | Library-managed close coordinator; receive CloseRequest in a guard instead of constructing it. |
| `attempt` | Library-managed close attempt; receive CloseRequest in a guard instead of constructing it. |
| `window` | Host participating in a coordinated close decision. |

## Usage example

Examples use `import aurora_ui as ui`. Names such as `app`, `layout`, `model` and workflow callbacks are supplied by your application; see the complete runnable recipes for a full program.

```python
def confirm_close(request):
    if document_is_saved():
        request.accept()
    else:
        request.reject()

app.on("close_request", confirm_close)
```


## Methods

### accept

```text
accept(self)
```

Resolve this still-current CloseRequest as accepted; global exit still waits for all participating guards.

### on_resolved

```text
on_resolved(self, callback)
```

Observe the one-shot close decision, including invalidation; use it to clean up deferred confirmation UI.

### reject

```text
reject(self)
```

Resolve this still-current CloseRequest as rejected, preserving the workspace.


## Readable properties

Read these as Python attributes rather than through `.get()`. Component state keys in the earlier table still use `.get("key")`.

| Attribute | Notes |
| --- | --- |
| `status` | See the feature guide for this attribute's semantics. |

## Receive rather than construct

CloseRequest is created by the close coordinator and passed to an App/Window guard. Keep the request pending while awaiting a user decision, then call accept() or reject(). There is no defer() method; leaving it unresolved is the deferral. Read `window`, `reason` and `status`; see the closing guide for stale-decision rules.

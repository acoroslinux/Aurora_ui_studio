# Background tasks and error handling

Keep I/O and long-running work outside the Qt event thread. Apply UI changes only on the main thread.

## Start a task

```python
def read_report():
    # File/network/database work; return ordinary Python data.
    return {"processed": 250}

future = app.run_task(
    read_report,
    on_success=lambda result: label.set(text=f"Processed {result['processed']} records"),
    on_error=lambda error: app.notify(str(error), kind="error"),
)
```

The task is a zero-argument callable. Success receives its return value; failure receives the exception. Completion callbacks are scheduled on the UI thread. Aurora lazily creates a `ThreadPoolExecutor` with up to four workers per App.

Threads are useful for blocking I/O and work that releases the Python GIL. They do not guarantee parallel execution of CPU-heavy Python loops. Use a separately managed process/service for that workload and marshal results back to the application.

## Task state belongs to the application

Disable duplicate actions before starting and restore them on success **and** failure. A Busy indicator is presentation; it does not manage a Future. Capture text/selection/query values before entering the worker rather than accessing controls there.

A Python Future can cancel work that has not started. Running tasks finish cooperatively; Aurora does not forcibly stop a database query or network request. Use provider timeouts and cancellation tokens where needed.

## Deliver from another thread

```python
app.call_soon(lambda: status.set(text="Worker finished"))
```

`call_soon()` queues a zero-argument callable. It can be called from a worker. Do not call `.set()`, mutate a Qt model or touch native UI objects from that worker.

## Stale results and disposal

Disposal cancels queued executor tasks and suppresses late UI delivery. Running tasks can still complete and have external effects. Removing a particular view does not automatically cancel tasks that captured it: keep an application-owned generation/token or check that the workflow is still current before applying its result.

Paged models add their own stale-request protection. Calling `cancel()` or `reload()` invalidates pending page delivery, while source work may still run. See [paging](paging.md).

## Expected and unexpected failures

Catch expected filesystem, validation or service errors around the operation and display a clear recovery path. Handle save errors without pretending the document is saved. Avoid catching every exception and silently continuing.

Exceptions from UI callbacks are forwarded to `sys.excepthook` and emitted through `component.callbackFailed`. A task failure with no `on_error` handler is also reported through the App. Install application logging if you need a persistent diagnostic record; the library does not provide a complete log viewer or crash-reporting service.

```python
app.callbackFailed.connect(lambda message: logger.error("UI callback: %s", message))
```

Here `logger` is an application-configured Python logger. There is no guarantee that every low-level Qt warning becomes a Python exception; check QML output during development and automated smoke tests.

## See it working

Run `examples/recipes/background_tasks.py`, or open its [complete source](recipes/background_tasks.md). The recipe updates busy state, disables duplicate starts and handles both delivery paths.

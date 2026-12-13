# Dynamic tabs and deferred page closing

Available since experimental version 0.9. Examples use `import aurora_ui as ui`.

## Add pages at runtime

```python
with ui.Tabs(parent=layout, fill_height=True) as tabs:
    with ui.Page(title="Home"):
        ui.Text("Always available")

with tabs.add_page("Notes", closable=True) as notes:
    editor = ui.TextArea(text="This text stays", fill_height=True)
app.flush()  # Only needed for immediate native access
```

Tabs accepts Page children only. Existing pages retain native controls, values and focus when another page is added. Python metadata updates immediately; new content mounts on the next UI tick. `add_page(title="", select=True, **properties)` returns the page. `select=False` retains the current page; `parent=None` plus `tabs.add(page, index=...)` supports detached insertion.

The first page is selected automatically when needed. `index=-1` clears selection. A nonnegative initial index must be valid when the group is prepared. Build a new page's contents before ending the callback or flushing.

## Identity and selection

```python
tabs.set(index=1)
print(tabs.current)
print(tabs.pages)
page.set(title="Updated title", closable=True, enabled=True)
```

`current` is the active Page or `None`. `pages` returns copied header metadata (`uid`, `title`, `enabled`, `closable`, `tooltip`); `pagesChanged` and `currentChanged` report changes. Pages remain mounted while inactive. Headers track title, closable, visible and enabled metadata. Selection follows page identity when indices shift. `on_select` receives the current zero-based index; library-driven changes may update selection as pages change.

Programmatic `.set(index=...)` is not a user event. Disabled pages are skipped by header interaction. `visible=False` affects page content rather than removing its header. Use the group API rather than mutating its child list directly.

## Reorder, remove and replace

```python
tabs.move_page(notes, 0)  # Final position in this group
notes.remove()          # Permanent removal
replacement = old_page.replace(ui.Page(parent=None, title="Replacement"))
tabs.clear()
```

Reordering preserves page/control identity and active-page focus. `move_page()` accepts a Page and final position; `request_close()` accepts an index. Removing an inactive page preserves the active page; removing the active one selects a remaining neighbor, or `-1` when empty. Replacing the active page activates the replacement. Removed components cannot be reattached.

These operations use the incremental runtime, including groups created in an earlier dynamic fragment. Changes belong on the UI thread; use `app.call_soon()` from workers.

## Request closing

```python
def check_page(page):
    if has_unsaved_changes(page):
        show_confirmation(page)
    else:
        page.remove()

tabs.on("close_request", check_page)
tabs.request_close(tabs.children.index(notes))
```

Only closable pages show a close button. `request_close()` routes an eligible request through the handler. Without one, the page is removed. With one, the application decides whether/when to remove it; returning a value does not supply a decision. A later confirmation can keep a Page reference and call `.remove()` after checking it is still active/alive.

This is distinct from `CloseRequest` used by App/Window: a tab handler receives the Page directly. Programmatic `.remove()`/`.clear()` are definitive and bypass close confirmation. Call `request_close()` for user-facing close commands.

## Keyboard behavior

Arrow keys navigate enabled/visible headers. `close_shortcut="Ctrl+W"` is the default; set `""` to disable it. Nested tab groups route closing to the nearest group containing the focused control, avoiding duplicate closes. Header lists scroll horizontally when needed.

Focus is preserved when unrelated pages are added/reordered. Closing the active page can naturally move focus with selection. Keyboard behavior uses Qt controls rather than manually recreated input widgets.

## Document workspace example

```bash
/usr/bin/python3 examples/tabs.py
/usr/bin/python3 examples/showcase.py
```

In the showcase, open **Composition → Open document workspace**. Create documents, edit, rename and move tabs. Save in session clears the dirty marker without writing a file. Dirty-page close requests open a dialog; Keep editing preserves the document, while Close without saving removes it.

The same workspace also protects window/global exit through [close guards](closing.md). An unrelated edit cancels obsolete close approvals. Documents and undo-like dirty markers are in-memory only; tabs are not restored from preference snapshots.

## Limits

Pages cannot be dragged or transferred between arbitrary tab groups/windows. `move_page()` reorders within one group. There is no automatic document storage or general mounted-component reparenting. Provide application-level persistence and record identity where needed.

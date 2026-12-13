# Animations and transitions

Available since experimental version 0.6. Examples use `import aurora_ui as ui`.

## Animate a component

After building, start an animation from a callback:

```python
animation = card.animate(
    opacity=0.5, offset_x=24, scale=0.95,
    duration=400, easing="out_cubic",
    on_finished=lambda: app.notify("Animation finished"),
)
```

The call starts and returns an `Animation`; `Tween(card, ...).play()` is equivalent. Targets must be mounted. After dynamic insertion, call `flush()` before animating.

Opacity ranges from 0 to 1, scale is nonnegative, rotation uses degrees and offsets use Qt logical units. Transforms preserve reserved layout space. Width/height are preferences constrained by layouts.

Supported properties are `opacity`, `scale`, `rotation`, `offset_x`, `offset_y`, `width`, `height`, `gap`, `padding`, `radius`, `size`, `value`, `icon_size`, `color` and `accent` where applicable. Colors use Qt strings. App supports only accent animation; SpinBox values need integer targets. Numeric targets must be finite, and target dimensions explicit/nonnegative.

Duration is a nonnegative integer in milliseconds, defaulting to 250. Easing curves: `linear`, `in_quad`, `out_quad`, `in_out_quad`, `out_cubic` (default) and `in_out_cubic`.

## Sequences and parallel groups

```python
plan = ui.Sequence(
    ui.Parallel(
        ui.Tween(card, opacity=0.4, duration=200),
        ui.Tween(title, color="#70d5b0", duration=300),
    ),
    ui.Tween(card, opacity=1, offset_x=0, duration=250),
)
animation = plan.play(on_finished=lambda: print("Finished"))
```

Plans are reusable. Each step reads its start value when it begins. Targets must belong to the same App. Parallel branches cannot animate the same component/property, including through nested sequences; sequential steps can reuse a property.

## Control and cancellation

```python
animation.pause()
animation.seek(150)  # Absolute time between zero and duration
animation.resume()
animation.finish()  # Apply final targets and complete
# Or animation.cancel(): preserve current values
```

Read `status` (`running`, `paused`, `finished`, `cancelled`), `running`, `current_time` and `duration`. Times are milliseconds. `seek()` requires an active animation and works while paused.

A new animation on an occupied property cancels the previous whole composition. Manual `.set()` also cancels it. Bindings remain active; `.unbind()` if you need sole control. `stop_animations()` cancels groups using a component; `finish=True` completes them.

Removing a target or disposing its App cancels related animations. Cancellation does not call `on_finished`. Natural completion/finish queues that callback for the next UI tick, suppressing it if a target is removed or App disposed first. Control methods belong on the UI thread.

## Routes and collapsible panels

```python
router = ui.Router(transition="slide", transition_duration=180)
with ui.Collapsible(title="Advanced options", expanded=False, duration=180) as options:
    ui.Input(name="note", placeholder="Text is preserved")
options.expand()
options.collapse()
options.on("toggle", lambda expanded: print(expanded))
```

Router supports `none` (default), `fade` and `slide`, animating page entry after the first mount while preserving cache/history/state. Navigating mid-transition cancels the previous one.

`Collapsible` accepts Column children/properties plus title, expanded and duration. Collapsing clips content and disables interaction without unmounting it. Programmatic state changes do not simulate user toggle events.

## Reduced motion

```python
app.set(reduced_motion=True)
```

This completes active animations and applies future plans immediately; completion callbacks are still queued. Built-in button, switch, dialog, panel and Router transitions are disabled, as is busy-indicator motion.

The preference is explicit rather than automatically read from the OS. Appearance snapshots include it. Turning it off enables future animations without resuming completed ones.

## Example and limits

Run `/usr/bin/python3 examples/animations.py`, or use Resources and Settings in the showcase. Interpolation currently updates Python state each frame; measure performance before animating hundreds of components. Keyframes, motion paths, infinite loops and automatic layout-reordering transitions are not implemented. Dimension animation can trigger layout work; transforms are preferable for purely visual motion.

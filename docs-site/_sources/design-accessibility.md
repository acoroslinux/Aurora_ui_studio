# Design and accessibility

Use semantic colors and consistent dimensions, then validate the interface with keyboard navigation, larger text and the assistive technologies your users need. Aurora's built-in checks cover only part of that work.

## Theme and color tokens

```python
app = ui.App(theme="dark", accent="#8b7cf8", font_family="Sans Serif")
app.set(theme="light")
app.configure_theme(surface="#ffffff", border="#cbd2e2")
app.set(colors={})  # Restore automatic palette colors.
```

Themes are `dark` and `light`. Palette overrides apply to both themes until cleared.

| Token | Intended use |
| --- | --- |
| `bg` | Window background |
| `surface` | Cards and panels |
| `raised` | Raised or highlighted surfaces |
| `field` | Editable field surfaces |
| `border` | Dividers and control outlines |
| `text`, `muted` | Primary and secondary text |
| `success`, `warning`, `danger` | Semantic status colors |

Read `app.themeColors` for the effective palette, including computed `accent`, `on_accent`, `on_danger`, `focus`, `link`, `info_text`, `success_text`, `warning_text` and `danger_text`. The computed tokens are not accepted by `configure_theme()`. Foreground colors are selected for the accent/danger backgrounds; the link token is adjusted towards a contrasting color. Badge/Alert text uses derived semantic foregrounds adjusted against the default surfaces and their 13% tinted backgrounds. Custom overrides can still create poor contrast elsewhere.

## Density and text scaling

```python
app.set(density="compact", text_scale=1.25,
        high_contrast=True, reduced_motion=True)
app.configure_design(control_height=48, row_height=48, font_size=15)
app.set(design_tokens={})  # Remove explicit dimension overrides.
```

`density` is `comfortable` or `compact`. `text_scale` accepts finite numbers from **0.75 to 2.5**. `high_contrast` and `reduced_motion` are booleans. Design overrides accept finite numbers from **1 to 256**, with unknown token names rejected.

| Design token | Default |
| --- | --- |
| `control_height`, `input_height`, `row_height` | 44, 46, 42 |
| `radius`, `small_radius`, `large_radius` | 10, 6, 16 |
| `font_size`, `small_font_size`, `caption_size` | 14, 12, 11 |
| `title_size`, `heading_size` | 22, 28 |
| `icon_size`, `gap`, `padding`, `focus_width` | 18, 12, 24, 2 |

Compact density changes the base control/input/row heights to 36/38/36. Explicit overrides apply afterward; font tokens then receive `text_scale`. `app.design` returns the resulting metrics. Renderer coverage varies: not every component uses every shared metric, and explicit component properties such as `Card(radius=...)` or layout padding remain independent. Review actual controls at your target size instead of treating the token map as a complete CSS-style cascade.

## Accessible names and descriptions

```python
search = ui.Input(placeholder="Search…", accessible_name="Search products",
                  accessible_description="Searches the currently loaded records")
ui.IconButton("save", label="Save document", on_click=save_document)
```

Controls derive fallback names from available text, placeholder, title, name or label. Prefer explicit meaningful labels for icon-only and context-dependent controls. Data tables and trees have named accessible roles; table cells expose their column and value, while tree cells use the column heading in their name. An input's current validation error is exposed as its accessible description. Avoid relying on color alone for status: add text or an icon with an appropriate label.

For `QMLComponent`, set `accessible_name` on the Python component and add the appropriate `Accessible.role`, name, description and keyboard handling to the QML item in the registered component source. Aurora cannot infer the semantics of arbitrary QML.

## Keyboard operation

Supported interactive controls participate in Tab traversal by default. Tables and trees accept focus and use arrow keys to navigate; focus and current-row indicators remain visible. Dialogs keep keyboard focus within the modal surface and close with Escape. Use `tab_focus=False` to exclude a component deliberately. `component.focus()` requests keyboard focus after mounting and returns whether it was obtained; hidden, disabled or unmounted content may not accept it. Calling it on a nonvisual component raises `TypeError`.

Chart focus supports Left/Right point navigation and Enter/Space activation. DataTable headers support keyboard sorting; table cells expose column/value descriptions. Tabs and command search have dedicated keyboard controls described in their guides. Native focus order follows the visual structure; there is no general public API for an arbitrary tab-order graph.

## Built-in checks

```python
for issue in app.audit_accessibility():
    print(issue)
```

The audit reports missing authored names for controls, tables, trees, dialogs and custom QML components, plus text/muted/link palette contrast below 4.5 against bg/surface/field. Custom QML components need an explicit `accessible_name`. The audit does **not** inspect every rendered state, icon, chart color, custom image, control geometry or screen-reader announcement, and it does not certify WCAG conformance.

## A practical review

1. Complete the main workflow using the keyboard alone, with visible focus at every step.
2. Check both themes, larger text and small windows for clipped labels and unreachable actions.
3. Test error, disabled, hover, pressed and selected states; do not rely on the palette audit alone.
4. Use the target platform's screen reader and confirm names, values, roles and error descriptions.
5. Enable reduced motion and confirm that workflows do not depend on animation completing visibly.

`tools/platform_probe.py` can generate platform/scale screenshots and reports; it does not replace a real assistive-technology or physical multi-monitor session. See [testing](testing.md) for commands and the distinction between automated and manual checks.

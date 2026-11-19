# Examples and recipes

Start with a focused recipe, then explore the larger demonstration windows. Complete recipes use public Aurora APIs and keep example records in memory.

## Complete runnable recipes

| Recipe | What you learn | Source command |
| --- | --- | --- |
| [Modern project dashboard](recipes/project_dashboard.md) | Responsive cards, search icons, clearing and selection popups | `examples/recipes/project_dashboard.py` |
| [First application](recipes/hello.md) | State, events, binding and theme | `examples/recipes/hello.py` |
| [Validated form](recipes/forms.md) | Required fields and custom validation | `examples/recipes/forms.py` |
| [Editable table](recipes/data_table.md) | Typed records, search and undo | `examples/recipes/data_table.py` |
| [Background work](recipes/background_tasks.md) | Workers and result delivery | `examples/recipes/background_tasks.py` |
| [Views and routes](recipes/navigation.md) | Reuse and cached navigation | `examples/recipes/navigation.py` |
| [Appearance](recipes/appearance.md) | Theme, density, text scale and settings | `examples/recipes/appearance.py` |
| [Charts](recipes/charts.md) | Chart types, callbacks and PNG export | `examples/recipes/charts.py` |
| [Paged catalog](recipes/paging.md) | Batches and source-side search | `examples/recipes/paging.py` |

From the repository root:

```bash
/usr/bin/python3 examples/recipes/forms.py
/usr/bin/python3 examples/recipes/forms.py --smoke-test
/usr/bin/python3 examples/recipes/forms.py --screenshot /tmp/form.png
```

From the Debian installation, replace `examples/recipes/` with `/usr/share/aurora-ui/examples/recipes/`. These programs use the installed API when no source checkout is present.

## Download the recipe collection

In the HTML portal, download [all recipes](downloads/aurora-recipes.zip), extract the archive and run a Python file with the interpreter that owns your Aurora installation. Keep `_support.py` alongside the recipe files; it supplies CLI smoke checks and screenshots. Aurora itself is not bundled in the recipe ZIP.

Each recipe page provides its complete source and an individual download. Download the shared runner too when downloading individual files. You can remove its import and replace `launch(build_app)` with `build_app().run()` when adapting a recipe into your own ordinary application.

## Larger demonstrations

| Program | Focus |
| --- | --- |
| `examples/showcase.py` | General components, forms, settings, commands, navigation and windows |
| `examples/workbench.py` | Cells, filters, charts, docks and undo/redo |
| `examples/data_windows.py` | Shared models, trees and inspectors |
| `examples/navigation.py` | Reusable components and lazy routes |
| `examples/animations.py` | Tween sequences, parallel motion and reduced motion |
| `examples/paging.py` | Paging, pause/retry and query changes |
| `examples/tabs.py` | Dynamic document pages and close behavior |
| `examples/closing.py` | Unsaved-work guards and coordinated exit |
| `examples/commands.py` | Shared actions and command search |
| `examples/context_menus.py` | Context sources and deferred command delivery |
| `examples/columns.py` | Reordering, visibility and CSV layout |

Use `aurora-ui-studio` for the installed workbench and `aurora-ui-studio --demo showcase` for the complete component showcase.

## Side effects

Recipes keep example records in memory. Chart export writes only after an explicit save selection. The appearance recipe saves layout/appearance under `$XDG_CONFIG_HOME/aurora-recipes/` (or `~/.config/aurora-recipes/`) during ordinary interactive use; smoke/screenshot mode disables preference loading/saving. The larger showcase/workbench have their own documented preference files.

The inventory application remains an optional source-only reference. It is not part of the library's Debian/wheel package or these downloadable recipe files.

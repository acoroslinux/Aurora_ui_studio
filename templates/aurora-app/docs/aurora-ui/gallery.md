# A look at Aurora

Real screenshots from the repository's rendered showcase/workbench previews. These illustrate implemented controls; they are not concept mockups. Their appearance reflects the version and rendering environment in which each preview was captured.

## Project dashboard

![A light Aurora project dashboard with metric cards, a clearable search field and a themed selection popup](assets/project-dashboard.png)

Run `examples/recipes/project_dashboard.py` for responsive cards, local filtering, optional input icons/clearing and the styled selection popup. Its [complete recipe](recipes/project_dashboard.md) uses only public API components.

## Professional workbench

![A dark Aurora workbench with a product table, filters, chart and docked panels](assets/workbench.png)

The workbench combines specialized table cells, source-coordinate filters, edit history, charts and dock panels. Run it from the source checkout with:

```bash
/usr/bin/python3 examples/workbench.py
```

Or use the installed `aurora-ui-studio` command. See [professional features](professional.md) for the data and docking contracts.

## Small, focused examples

Start with the [recipe gallery](examples.md) to see the full Python behind forms, data tables, charts and navigation. Each recipe supports `--screenshot /tmp/preview.png` for a software-rendered image.

## Regenerate application previews

```bash
/usr/bin/python3 tools/render_preview.py
/usr/bin/python3 tools/render_workbench.py
```

Preview tools write under `artifacts/`. Physical dragging, window-manager decorations and assistive technology need separate graphical-session testing.

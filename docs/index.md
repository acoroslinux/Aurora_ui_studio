# Aurora UI Studio for Qt Quick

A Python-first API for modern Qt Quick desktop interfaces. Aurora generates the QML; you build your application in Python.

<div class="hero-actions"><a class="primary-link" href="getting-started.md">Start building</a><a class="secondary-link" href="examples.md">Explore the examples</a></div>

<div class="feature-grid"><a class="feature-card" href="getting-started.md"><span class="card-number">GET STARTED</span><strong>From an empty folder to a window.</strong><span>Install Aurora, create your first controls and understand the application lifecycle.</span></a><a class="feature-card" href="reference.md"><span class="card-number">THE API</span><strong>Every public building block.</strong><span>Explore components, constructor signatures, state defaults, methods and events.</span></a><a class="feature-card" href="examples.md"><span class="card-number">LEARN BY DOING</span><strong>Working code you can make your own.</strong><span>Run recipes for forms, tables, background tasks, navigation, appearance and charts.</span></a><a class="feature-card" href="application-guide.md"><span class="card-number">GO FURTHER</span><strong>Give your application a solid foundation.</strong><span>Separate data from views, handle failures and package a standalone project.</span></a></div>

## A small API. A real desktop interface.

Aurora UI Studio is a Python library for Qt Quick, independent of Tkinter. It generates QML internally, so you compose desktop interfaces with Python components and callbacks, without writing HTML, CSS or QML in your application.

```python
import aurora_ui as ui

app = ui.App(title="My workspace", width=900, height=600)
with app:
    with ui.Column(padding=32, gap=16, fill_width=True, fill_height=True):
        ui.Text("Welcome to your workspace", size=28, weight="bold")
        name = ui.Input(placeholder="Your name", accessible_name="Your name")
        ui.Text().bind("text", name, "text",
                       transform=lambda value: f"Hello, {value or 'visitor'}!")
        ui.Button("Get started", on_click=lambda: app.notify("Ready!", kind="success"))
        ui.Spacer()
app.run()
```

## Find your path

| You want to… | Start here |
| --- | --- |
| Install on Debian or in a virtual environment | [Getting started](getting-started.md) |
| Understand state, events and layout | [Core concepts](concepts.md) |
| Find a control or its exact defaults | [Component reference](reference.md) |
| Build a form with validation | [Forms recipe](recipes/forms.md) |
| Display or edit structured data | [Models and tables](data-windows.md) |
| Query a larger data source | [Paging](paging.md) |
| Change appearance and improve accessibility | [Design and accessibility](design-accessibility.md) |
| Create a separate application project | [Application guide](application-guide.md) |
| Fix an import or rendering issue | [Troubleshooting](troubleshooting.md) |
| Distribute the library or read offline | [Distribution](distribution.md) and [HTML documentation](documentation.md) |

## What is included

Layouts and forms; tables, trees and paging; routes and dynamic tabs; actions, menus and command search; dialogs and notifications; background tasks; settings; animation; undo/redo; charts; and five-region dock workspaces.

Browse the [visual gallery](gallery.md) for the showcase and workbench. The inventory reference application is a separate, optional source example. It is excluded from the library's Debian and Python wheel packages.

## Status and scope

These documents describe **Aurora UI Studio 1.0.0**, the first stable release of its public API. Examples and built-in interface text use English. Qt/PySide6 6.8 or later is required. Debian 13 x86-64 is the validated support target; see [compatibility and limits](compatibility.md) for tested environments and platform boundaries.

The HTML portal runs from local files, works without a network connection and has no third-party scripts or fonts. Use the search button or **Ctrl+K / ⌘K** to search the documentation.

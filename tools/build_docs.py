# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Build a self-contained HTML reference and ZIP without network access."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from html import escape
from html.parser import HTMLParser
import inspect
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
from urllib.parse import urlsplit, urlunsplit
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))
from tools.docs_catalog import (
    EVENTS,
    GROUPS,
    GUIDES,
    METHOD_HELP,
    NAVIGATION,
    PARAMETER_HELP,
    PROPERTY_HELP,
    RECIPES,
    SUMMARIES,
    USAGE,
)
from tools.api_contract import signature


@dataclass
class Page:
    path: str
    title: str
    section: str
    source: str


class PlainText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)


def plain(html):
    parser = PlainText()
    parser.feed(html)
    return re.sub(r"\s+", " ", " ".join(parser.parts)).strip()


def table(headers, rows):
    def cell(value):
        return str(value).replace("|", "&#124;").replace("\n", " ")

    return (
        "\n".join(
            ["| " + " | ".join(headers) + " |", "| " + " | ".join("---" for _ in headers) + " |"]
            + ["| " + " | ".join(cell(value) for value in row) + " |" for row in rows]
        )
        + "\n"
    )


def defaults_for(cls):
    result = {}
    for base in reversed(cls.__mro__):
        result.update(base.__dict__.get("defaults", {}))
    return result


def member_rows(cls):
    methods, properties, hooks = {}, {}, {}
    # These public names bridge QML notifications or implement Qt's model protocol.
    # They are listed separately so application examples favor stable high-level calls.
    qt_hooks = {
        "dispatch",
        "layoutSize",
        "iconPaths",
        "queueGeometry",
        "walk",
        "rowCount",
        "columnCount",
        "data",
        "headerData",
        "roleNames",
        "flags",
        "index",
        "parent",
        "canFetchMore",
        "fetchMore",
    }
    for base in reversed(cls.__mro__):
        if not base.__module__.startswith("aurora_ui"):
            continue
        # Shared base methods are explained once and linked on each visual class.
        if base.__name__ == "Component" and cls.__name__ != "Component":
            continue
        for name, value in base.__dict__.items():
            if name.startswith("_"):
                continue
            if isinstance(value, property) or type(value).__name__ == "Property":
                properties[name] = (
                    inspect.getdoc(value.fget) if isinstance(value, property) else "Qt-observable property."
                )
            elif inspect.isfunction(value) or isinstance(value, (staticmethod, classmethod)):
                try:
                    member = getattr(cls, name)
                    sig = signature(member)
                except (ValueError, TypeError):
                    continue
                description = inspect.getdoc(member) or METHOD_HELP.get(
                    name, "See the linked feature guide for this operation's contract."
                )
                target = hooks if name in qt_hooks or any(char.isupper() for char in name) else methods
                target[name] = (sig, description)
    return methods, properties, hooks


def reference_page(name, obj):
    guide = GUIDES.get(name, "api")
    text = f"# {name}\n\n{SUMMARIES[name]}\n\n"
    text += f"**Import:** `from aurora_ui import {name}`  \n**Feature guide:** [Read the guide](../{guide}.md)\n\n"
    try:
        text += f"## Constructor\n\n```text\n{name}{signature(obj)}\n```\n\n"
    except (TypeError, ValueError):
        text += "## Construction\n\nThis exception/type uses the inherited Python/Qt construction contract.\n\n"
    try:
        parameters = list(inspect.signature(obj).parameters.values())
    except (ValueError, TypeError):
        parameters = []
    if parameters:
        text += (
            table(
                ["Parameter", "Notes"],
                [
                    (
                        f"`{parameter.name}`",
                        PARAMETER_HELP.get(
                            parameter.name,
                            PROPERTY_HELP.get(
                                parameter.name, "See the linked feature guide and constructor signature."
                            ),
                        ),
                    )
                    for parameter in parameters
                ],
            )
            + "\n"
        )
    if name in USAGE:
        text += (
            "## Usage example\n\nExamples use `import aurora_ui as ui`. Names such as `app`, `layout`, `model` and workflow callbacks are supplied by your application; see the complete runnable recipes for a full program.\n\n```python\n"
            + USAGE[name]
            + "\n```\n\n"
        )
    if not inspect.isclass(obj):
        if name == "available_icons":
            text += (
                "## Usage\n\n```python\nimport aurora_ui as ui\nprint(ui.available_icons())\n```\n\nAvailable names:\n\n"
                + ", ".join(f"`{icon}`" for icon in obj())
                + ".\n"
            )
        return text
    import aurora_ui as ui

    if issubclass(obj, ui.Component):
        text += "State properties and callbacks are accepted as keyword arguments. Unknown keys are rejected. "
        text += "Common layout/accessibility properties are described in [core concepts](../concepts.md#logical-dimensions-and-layouts).\n\n"
        if name != "Component":
            text += "Inherits `.get()`, `.set()`, `.on()`, `.bind()`, `.unbind()`, `.focus()`, tree operations and `.native` from [Component](component.md).\n\n"
    defaults = defaults_for(obj)
    if defaults:
        text += "## Default state\n\nDefaults below include inherited component state. Values are read from the current implementation when this documentation is built.\n\n"
        text += table(
            ["Property", "Default", "Notes"],
            [
                (
                    f"`{key}`",
                    f"`{json.dumps(value, ensure_ascii=False)}`",
                    PROPERTY_HELP.get(key, "See the feature guide for supported values and interaction details."),
                )
                for key, value in sorted(defaults.items())
            ],
        )
    events = list(getattr(obj, "events", ()))
    if events:
        text += '\n## Events\n\nUse the constructor callback below or register later with `.on("event", callback)`. Callback state updates precede delivery; ordinary `.set()` does not simulate user interaction.\n\n'
        rows = []
        for event in sorted(set(events)):
            description = EVENTS.get(event, "See the feature guide for the callback payload.")
            if event == "select" and name == "Tree":
                description = "Dictionary containing id, text and data, or None for no selection."
            if event == "edit" and name == "Tree":
                description = "The renamed node dictionary containing id, text and data."
            if event == "open" and name == "ContextMenu":
                description = "MenuContext used to prepare actions/data before opening; see the context-menu guide."
            rows.append((f"`on_{event}`", description))
        text += table(["Callback", "Payload"], rows)
    methods, properties, hooks = member_rows(obj)
    if methods:
        text += "\n## Methods\n\n"
        for member, (sig, description) in sorted(methods.items()):
            text += f"### {member}\n\n```text\n{member}{sig}\n```\n\n{description}\n\n"
    if properties:
        text += '\n## Readable properties\n\nRead these as Python attributes rather than through `.get()`. Component state keys in the earlier table still use `.get("key")`.\n\n'
        text += table(
            ["Attribute", "Notes"],
            [
                (f"`{key}`", value or "See the feature guide for this attribute's semantics.")
                for key, value in sorted(properties.items())
            ],
        )
    if hooks:
        text += "\n## Qt integration and renderer hooks\n\nThese Aurora-defined members support Qt model protocols, QML delivery or lower-level integration. Prefer the high-level operations above for ordinary application code. Their presence does not mean a native interaction should be simulated by calling them.\n\n"
        text += table(
            ["Member", "Notes"],
            [(f"`{member}{sig}`", description) for member, (sig, description) in sorted(hooks.items())],
        )
    from PySide6.QtCore import Signal

    signals = {}
    for base in reversed(obj.__mro__):
        if base.__module__.startswith("aurora_ui"):
            for member, value in base.__dict__.items():
                if not member.startswith("_") and isinstance(value, Signal):
                    signals[member] = str(value)
    if signals:
        text += "\n## Qt signals\n\nConnect through `instance.signal_name.connect(callback)`. Signals provide Qt observation and differ from the constructor's on_event callbacks. Most components inherit `stateChanged`, `motionChanged` and `callbackFailed`.\n\n"
        text += table(
            ["Signal", "Declaration"],
            [(f"`{member}`", f"`{declaration}`") for member, declaration in sorted(signals.items())],
        )
    if name == "CloseRequest":
        text += "\n## Receive rather than construct\n\nCloseRequest is created by the close coordinator and passed to an App/Window guard. Keep the request pending while awaiting a user decision, then call accept() or reject(). There is no defer() method; leaving it unresolved is the deferral. Read `window`, `reason` and `status`; see the closing guide for stale-decision rules.\n"
    if name == "PageRequest":
        text += "\n## Fields\n\n`offset`: accepted source-row count; `limit`: maximum requested batch size; `query`: copied JSON query parameters. Requests are provider input; do not mutate UI from the worker.\n"
    if name == "PageResult":
        text += "\n## Fields\n\n`rows`: materialized row sequences; `total`: full-query count or None; `has_more`: explicit continuation flag or None. Empty pages cannot advertise more data. See the paging guide for consistency rules.\n"
    return text


def collect_pages():
    import aurora_ui as ui

    named = [name for names in GROUPS.values() for name in names]
    if len(named) != len(set(named)) or set(named) != set(ui.__all__) or set(SUMMARIES) != set(ui.__all__):
        raise ValueError("Documentation catalog must cover each public export exactly once")
    pages = []
    for section, entries in NAVIGATION:
        for path, title in entries:
            source = (ROOT / "docs" / f"{path}.md").read_text(encoding="utf-8")
            if path == "reference":
                for group, names in GROUPS.items():
                    source += f"\n## {group}\n\n"
                    source += table(
                        ["API", "Purpose"],
                        [(f"[{name}](reference/{name.lower()}.md)", SUMMARIES[name]) for name in names],
                    )
            pages.append(Page(path, title, section, source))
    # Include future standalone guides even if the navigation catalog was not updated.
    known = {page.path for page in pages}
    for file in sorted((ROOT / "docs").glob("*.md")):
        if file.stem not in known:
            source = file.read_text(encoding="utf-8")
            pages.append(Page(file.stem, source.splitlines()[0].lstrip("# "), "Additional guides", source))
    for group, names in GROUPS.items():
        for name in names:
            pages.append(Page(f"reference/{name.lower()}", name, group, reference_page(name, getattr(ui, name))))
    for slug, title, summary in RECIPES:
        code = (ROOT / "examples" / "recipes" / f"{slug}.py").read_text(encoding="utf-8")
        source = f"# {title}\n\n{summary}\n\n## Run this example\n\n"
        source += f"```bash\n/usr/bin/python3 examples/recipes/{slug}.py\n/usr/bin/python3 examples/recipes/{slug}.py --smoke-test\n```\n\n"
        source += "The commands above run from the source checkout. Installed Debian recipes are under `/usr/share/aurora-ui/examples/recipes/`.\n\n"
        source += f"[Download this file](../downloads/recipes/{slug}.py) · [Download shared runner](../downloads/recipes/_support.py) · [Download all recipes](../downloads/aurora-recipes.zip)\n\n"
        source += "Keep `_support.py` beside the downloaded example. It handles the smoke/screenshot CLI and source-checkout imports. Aurora/PySide6 must be installed separately.\n\n"
        if slug == "appearance":
            source += "Ordinary use saves appearance/layout under the XDG configuration directory. Smoke and screenshot mode do not read/write preferences.\n\n"
        source += f"## Complete source\n\n```python\n{code.rstrip()}\n```\n\n"
        source += "## Adapt it\n\nReplace the example's data and callbacks with your application services. Keep Qt mutations on the main thread and handle expected storage errors. "
        source += "For a normal application without the recipe runner, remove its import and call `build_app().run()` from your entry point. See the [application guide](../application-guide.md).\n"
        pages.append(Page(f"recipes/{slug}", title, "Runnable recipes", source))
    return pages


def rewrite_links(html):
    def replace(match):
        attr, value = match.groups()
        parts = urlsplit(value)
        if not parts.scheme and not parts.netloc and parts.path.endswith(".md"):
            value = urlunsplit(parts._replace(path=parts.path[:-3] + ".html"))
        return f'{attr}="{value}"'

    return re.sub(r'(href|src)="([^"]+)"', replace, html)


def relative(path, current):
    return os.path.relpath(path, str(Path(current).parent)).replace(os.sep, "/")


def shell(page, body, toc, version, pages):
    def link(path):
        return relative(path, page.path + ".html")

    sidebar = []
    for group, entries in NAVIGATION:
        sidebar.append(f'<div class="nav-group"><p>{escape(group)}</p>')
        for path, title in entries:
            active = (
                page.path == path
                or (path == "reference" and page.path.startswith("reference/"))
                or (path == "examples" and page.path.startswith("recipes/"))
            )
            sidebar.append(
                f'<a href="{link(path + ".html")}"'
                + (' class="active" aria-current="page"' if active else "")
                + f">{escape(title)}</a>"
            )
        sidebar.append("</div>")
    ordered = [p for p in pages if "/" not in p.path]
    pager = ""
    if page in ordered:
        index = ordered.index(page)
        for label, offset in (("Previous", -1), ("Next", 1)):
            if 0 <= index + offset < len(ordered):
                other = ordered[index + offset]
                pager += f'<a href="{link(other.path + ".html")}"><span>{label}</span><strong>{escape(other.title)} {"→" if offset == 1 else ""}</strong></a>'
    else:
        parent = "examples" if page.path.startswith("recipes/") else "reference"
        pager = f'<a href="{link(parent + ".html")}"><span>Explore more</span><strong>Back to {parent}</strong></a>'
    description = plain(body)[:180]
    return f'''<!doctype html>
<html lang="en" data-theme="dark"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="{escape(description, quote=True)}"><meta name="color-scheme" content="dark light">
<title>{escape(page.title)} · Aurora UI Studio</title><link rel="icon" href="{link("assets/favicon.svg")}" type="image/svg+xml">
<link rel="stylesheet" href="{link("assets/style.css")}"><link rel="stylesheet" href="{link("assets/highlight.css")}">
<script src="{link("assets/theme.js")}"></script></head>
<body class="{"home-page" if page.path == "index" else "article-page"}"><a class="skip-link" href="#main">Skip to content</a>
<header class="topbar"><button class="menu-toggle icon-button" aria-label="Open navigation" aria-expanded="false" aria-controls="sidebar">☰</button>
<a class="brand" href="{link("index.html")}"><span class="brand-mark" aria-hidden="true">A</span><span>Aurora<span class="brand-ui"> UI Studio</span></span><span class="docs-label">Docs</span></a>
<span class="version">v{version}<span class="version-dot" aria-hidden="true"></span></span>
<button class="search-trigger" aria-haspopup="dialog"><span aria-hidden="true">⌕</span><span>Search documentation…</span><kbd>Ctrl K</kbd></button>
<button class="theme-toggle icon-button" aria-label="Switch color theme" title="Switch color theme">◐</button><a class="header-start" href="{link("getting-started.html")}">Get started</a></header>
<div class="layout"><aside id="sidebar" class="sidebar" aria-label="Documentation navigation"><div class="sidebar-intro"><span class="eyebrow">THE PYTHON DESKTOP TOOLKIT</span><p>Ideas into interfaces.</p></div><nav>{"".join(sidebar)}</nav><div class="sidebar-footer"><span class="status-dot"></span> Offline ready · Experimental API</div></aside>
<div class="page-content"><main id="main" tabindex="-1"><div class="breadcrumb"><a href="{link("index.html")}">Documentation</a><span aria-hidden="true">/</span><span>{escape(page.section)}</span></div>
<article>{body}</article><nav class="page-pager" aria-label="Adjacent pages">{pager}</nav><footer class="article-footer"><span>© 2026 Manuel Rosa · Aurora UI Studio {version}</span><a href="{link("license.html")}">GPL-3.0-only</a><a href="{link("_sources/" + page.path + ".md")}" download>Markdown source</a></footer></main>
<aside class="page-toc" aria-label="On this page"><p>ON THIS PAGE</p>{toc}<div class="toc-note"><span class="status-dot"></span><strong>Built for your next idea.</strong><span>Python at the surface.<br>Qt Quick underneath.</span></div></aside></div></div>
<dialog id="search-dialog" aria-labelledby="search-title"><div class="search-heading"><h2 id="search-title">Search the documentation</h2><button class="close-search icon-button" aria-label="Close search">×</button></div><label class="sr-only" for="search-input">Search by component, topic or method</label><input id="search-input" type="search" autocomplete="off" placeholder="Try DataTable, validation, background tasks…"><p id="search-status" role="status" aria-live="polite">Type to search guides, components and examples.</p><div id="search-results"></div><div class="search-footer">↑ ↓ Navigate <span>Enter Open</span><span>Esc Close</span></div></dialog>
<script src="{link("assets/search-index.js")}"></script><script src="{link("assets/app.js")}" data-root="{link(".")}" defer></script></body></html>'''


def build(output=None, *, archive=True):
    try:
        import markdown
        from pygments.formatters import HtmlFormatter
    except ImportError as error:
        raise RuntimeError(
            "Install documentation build dependencies: pip install -r requirements-docs.txt (or Debian python3-markdown python3-pygments)"
        ) from error
    import aurora_ui as ui

    output = Path(output or ROOT / "dist" / "docs").resolve()
    # Never erase an arbitrary output directory. Existing generated portals carry a marker.
    if output in (ROOT, ROOT / "docs") or ROOT.is_relative_to(output):
        raise ValueError("Choose a generated-output directory, not the project or documentation source")
    if output.exists() and any(output.iterdir()) and not (output / ".aurora-docs-output").is_file():
        raise ValueError(f"Refusing to replace an unrecognized nonempty directory: {output}")
    pages = collect_pages()
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="aurora-docs-", dir=output.parent) as temporary:
        stage = Path(temporary) / "site"
        stage.mkdir()
        shutil.copytree(ROOT / "docs" / "assets", stage / "assets")
        (stage / ".aurora-docs-output").write_text("Generated by tools/build_docs.py\n")
        (stage / "assets" / "highlight.css").write_text(
            HtmlFormatter(style="github-dark").get_style_defs(".codehilite"), encoding="utf-8"
        )
        recipes = stage / "downloads" / "recipes"
        shutil.copytree(ROOT / "examples" / "recipes", recipes, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        with zipfile.ZipFile(stage / "downloads" / "aurora-recipes.zip", "w", zipfile.ZIP_DEFLATED) as bundle:
            for path in sorted(recipes.rglob("*")):
                if path.is_file():
                    bundle.write(path, path.relative_to(recipes))
        shutil.copyfile(ROOT / "LICENSE", stage / "downloads/LICENSE")
        shutil.copyfile(ROOT / "COPYRIGHT", stage / "downloads/COPYRIGHT")
        search = []
        for page in pages:
            converter = markdown.Markdown(
                extensions=["extra", "toc", "codehilite", "sane_lists", "admonition"],
                extension_configs={"toc": {"permalink": "¶", "toc_depth": "2-3"}, "codehilite": {"guess_lang": False}},
            )
            body = rewrite_links(converter.convert(page.source))
            # Responsive wrappers keep wide API tables from overflowing the document.
            body = body.replace("<table>", '<div class="table-scroll"><table>').replace("</table>", "</table></div>")
            dest = stage / (page.path + ".html")
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(shell(page, body, converter.toc, ui.__version__, pages), encoding="utf-8")
            source = stage / "_sources" / (page.path + ".md")
            source.parent.mkdir(parents=True, exist_ok=True)
            source.write_text(page.source, encoding="utf-8")
            search.append(dict(title=page.title, section=page.section, url=page.path + ".html", text=plain(body)))
        (stage / "assets" / "search-index.js").write_text(
            "window.AURORA_SEARCH = " + json.dumps(search, ensure_ascii=True).replace("<", "\\u003c") + ";\n",
            encoding="utf-8",
        )
        (stage / "build-info.json").write_text(
            json.dumps(
                {
                    "version": ui.__version__,
                    "pages": len(pages),
                    "exports": sorted(ui.__all__),
                    "recipes": [slug for slug, _, _ in RECIPES],
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        if output.exists():
            shutil.rmtree(output)
        shutil.move(str(stage), output)
    if archive:
        bundle_path = output.parent / f"aurora-ui-docs-{ui.__version__}.zip"
        with zipfile.ZipFile(bundle_path, "w", zipfile.ZIP_DEFLATED) as bundle:
            for path in sorted(output.rglob("*")):
                if path.is_file():
                    bundle.write(path, path.relative_to(output))
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Generated portal directory (default: dist/docs)")
    parser.add_argument("--no-archive", action="store_true")
    args = parser.parse_args()
    output = build(args.output, archive=not args.no_archive)
    print(f"Built documentation: {output / 'index.html'}")
    return 0


if __name__ == "__main__":
    # Running tools/file.py directly does not put the repository root on sys.path.
    sys.path.insert(0, str(ROOT))
    raise SystemExit(main())

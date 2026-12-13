# Build and use the HTML documentation

The documentation portal is a static, offline-capable website generated from the Markdown guides and the current Python API. No hosting account or JavaScript build tool is required.

## Build dependencies

Use a Python environment that can import Aurora/PySide6 and install the documentation build requirements from the source checkout:

```bash
python -m pip install -r requirements-docs.txt
```

On the Debian system interpreter used by the project, the equivalent build tools are `python3-markdown` and `python3-pygments`. These are documentation-build dependencies, not runtime dependencies of Aurora applications.

## Generate the portal

```bash
/usr/bin/python3 tools/build_docs.py
/usr/bin/python3 tools/check_docs.py
```

Outputs:

```text
dist/docs/index.html
dist/aurora-ui-docs-1.0.0rc4.zip
```

Open `dist/docs/index.html` in a browser. Alternatively serve it locally:

```bash
/usr/bin/python3 -m http.server 8000 --directory dist/docs --bind 127.0.0.1
```

Then visit `http://127.0.0.1:8000`. The same files work with `file://`; search uses a local JavaScript index rather than fetch requests. Copy buttons may require clipboard permission in some browsers and include a fallback for local-file viewing.

## Included features

- Responsive sidebar, section navigation and per-page table of contents.
- Search across guide text, component names, signatures and recipe pages, opened with Ctrl+K or ⌘K.
- Light/dark appearance, saved locally when browser storage is available.
- Syntax-highlighted Python/shell snippets with copy buttons.
- Complete recipe source, download links and a ZIP of recipes with their shared runner.
- Generated pages for every exported public API name, showing real constructor signatures, default state and available methods/properties/events.
- Local screenshots, print styling and Markdown source downloads.

All assets are included locally: no external font, analytics, CDN or network connection is needed. Without JavaScript, articles and ordinary navigation remain available; search, theme switching and copy buttons are enhancements.

## Debian package

`tools/build_deb.py` generates the HTML portal while building the package. Run `aurora-ui-studio --docs` to open it in your browser, or use the desktop entry's Documentation action. The installed entry page is:

```text
/usr/share/doc/aurora-ui-studio/html/index.html
```

Markdown guides remain under `/usr/share/doc/aurora-ui-studio/docs/`. Inventory application source remains excluded from the package. HTML includes references to its optional/source-only status without bundling its application files.

## Maintaining the reference

Edit guides in `docs/*.md`, presentation assets in `docs/assets/`, recipe programs in `examples/recipes/`, and navigation/component explanations in `tools/docs_catalog.py`. `build_docs.py` imports the current library for signatures/defaults instead of copying those values into hand-written HTML.

Rebuild after API or documentation changes. The generated HTML/ZIP live in `dist/`, which is ignored by version control. Treat repository documentation sources as trusted input: Markdown can contain intentional raw HTML.

## Publish on GitHub Pages

The repository includes a GitHub Actions workflow that deploys the checked-in portal snapshot from `docs-site/`. Enable it once in the repository's **Settings → Pages → Build and deployment → Source → GitHub Actions**. The project site is then available at `https://acoroslinux.github.io/Aurora_ui_studio/`. Use **Actions → Publish documentation → Run workflow** to republish manually.

To update the published snapshot, build and check the portal locally with `python tools/build_docs.py` and `python tools/check_docs.py`, then copy `dist/docs/` into `docs-site/` and commit the result. A change to `docs-site/` automatically starts the deployment workflow. The published portal is public according to the GitHub repository's visibility and Pages settings.

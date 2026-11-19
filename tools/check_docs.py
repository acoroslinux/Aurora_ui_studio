# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Check generated documentation links, fragments, export coverage and snippets."""

import argparse
import ast
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.targets = []
        self.ids = set()
        self.duplicates = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            key = attrs["id"]
            if key in self.ids:
                self.duplicates.append(key)
            self.ids.add(key)
        if tag in ("a", "link") and attrs.get("href"):
            self.targets.append(attrs["href"])
        if tag in ("script", "img") and attrs.get("src"):
            self.targets.append(attrs["src"])


def check(output=None):
    import aurora_ui as ui
    from tools.build_docs import collect_pages

    output = Path(output or ROOT / "dist/docs").resolve()
    errors = []
    files = sorted(output.rglob("*.html"))
    if not files:
        return ["No HTML files found; run tools/build_docs.py first."]
    parsed = {}
    for file in files:
        parser = Links()
        parser.feed(file.read_text(encoding="utf-8"))
        parsed[file] = parser
        errors.extend(f"{file.relative_to(output)}: duplicate ID {key}" for key in parser.duplicates)
    for file, parser in parsed.items():
        for link in parser.targets:
            parts = urlsplit(link)
            if parts.scheme or parts.netloc:
                if parts.scheme in ("http", "https") and link in [
                    target for target in parser.targets if "/assets/" in target
                ]:
                    errors.append(f"{file.name}: remote asset {link}")
                continue
            target = (file.parent / unquote(parts.path)).resolve() if parts.path else file
            if not target.is_relative_to(output):
                errors.append(f"{file.relative_to(output)}: link escapes portal: {link}")
            elif not target.exists():
                errors.append(f"{file.relative_to(output)}: missing link {link}")
            elif parts.fragment and target in parsed and unquote(parts.fragment) not in parsed[target].ids:
                errors.append(f"{file.relative_to(output)}: missing fragment {link}")
    metadata = json.loads((output / "build-info.json").read_text())
    if metadata["exports"] != sorted(ui.__all__) or metadata["version"] != ui.__version__:
        errors.append("Generated API reference does not match the current library exports/version.")
    for name in ui.__all__:
        if not (output / "reference" / f"{name.lower()}.html").is_file():
            errors.append(f"Missing public reference page: {name}")
    snippets = 0
    for page in collect_pages():
        for index, code in enumerate(re.findall(r"^```python\s*\n(.*?)^```", page.source, re.M | re.S), 1):
            snippets += 1
            try:
                ast.parse(code)
            except SyntaxError as error:
                errors.append(f"{page.path}: Python snippet {index}: {error}")
    if not errors:
        print(
            f"Checked {len(files)} HTML pages, {len(ui.__all__)} public exports and {snippets} Python snippets; all local links and fragments resolve."
        )
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    errors = check(args.output)
    for error in errors:
        print(error, file=sys.stderr)
    return bool(errors)


if __name__ == "__main__":
    raise SystemExit(main())

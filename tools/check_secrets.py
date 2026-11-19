# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Check distributable text for private keys and common credential patterns."""

from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
EXCLUDED = {
    ".git",
    ".aws",
    ".codex",
    ".agents",
    ".venv",
    "dist",
    "build",
    "artifacts",
    "__pycache__",
    ".pytest_cache",
    ".ruff_cache",
    ".mypy_cache",
    "website",
}
PATTERNS = {
    "private key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"),
    "AWS access key": re.compile(r"\bAKIA[A-Z0-9]{16}\b"),
    "GitHub token": re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b"),
    "GitLab token": re.compile(r"\bglpat-[A-Za-z0-9_-]{20,}\b"),
    "credential assignment": re.compile(
        r"""(?i)\b(?:api_key|access_token|client_secret|password)\s*=\s*["']([A-Za-z0-9_+/=-]{24,})["']"""
    ),
}


def scan(root=ROOT):
    findings = []
    for path in sorted(Path(root).rglob("*")):
        if (
            not path.is_file()
            or path.is_symlink()
            or any(part in EXCLUDED or part.endswith(".egg-info") for part in path.relative_to(root).parts)
        ):
            continue
        try:
            source = path.read_text(encoding="utf-8")
        except (UnicodeError, OSError):
            continue
        for number, line in enumerate(source.splitlines(), 1):
            for label, pattern in PATTERNS.items():
                if pattern.search(line):
                    # Report location and pattern only, never the candidate secret.
                    findings.append({"file": str(path.relative_to(root)), "line": number, "pattern": label})
    return findings


if __name__ == "__main__":
    import json

    results = scan()
    print(json.dumps({"findings": results}, indent=2))
    raise SystemExit(bool(results))

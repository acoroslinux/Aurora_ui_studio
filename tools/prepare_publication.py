# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Prepare the existing Site's static source; does not claim or perform deployment."""

from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main():
    from tools.build_docs import build
    from tools.check_docs import check

    output = build()
    errors = check(output)
    if errors:
        raise RuntimeError("\n".join(errors))
    website = ROOT / "website"
    manifest = website / ".openai/hosting.json"
    if not manifest.is_file():
        registered = ROOT / "packaging/documentation-site.json"
        if not registered.is_file():
            raise RuntimeError("No existing Site identity; register before preparing publication")
        manifest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(registered, manifest)
    public = website / "public"
    if public.exists() and not (public / ".aurora-docs-output").is_file():
        raise RuntimeError("Refusing to replace an unrecognized Site source directory")
    if public.exists():
        shutil.rmtree(public)
    shutil.copytree(output, public)
    shutil.copyfile(ROOT / "LICENSE", website / "LICENSE")
    shutil.copyfile(ROOT / "COPYRIGHT", website / "COPYRIGHT")
    print(
        "Prepared website/public. Deployment still requires successful Git synchronization and a Sites deployment result."
    )


if __name__ == "__main__":
    main()

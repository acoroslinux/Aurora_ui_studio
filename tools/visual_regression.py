# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Compare reviewed, environment-matched Qt component-gallery screenshots."""

import argparse
import json
from pathlib import Path
import shutil
import subprocess  # nosec B404 -- project-owned probe command.
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main():
    from tools.compare_visual import compare

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--update", action="store_true", help="Explicitly accept screenshots after reviewing them")
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts/quality/visual")
    args = parser.parse_args()
    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "tools/platform_probe.py"),
            "--backend",
            "offscreen",
            "--scales",
            "1",
            "--output",
            str(args.output / "current"),
        ],
        check=False,
        timeout=90,
    )  # nosec B603 -- fixed project source, no shell.
    if result.returncode:
        return result.returncode
    current = args.output / "current/offscreen/1"
    dark = json.loads((current / "dark.json").read_text())
    metadata = {key: dark[key] for key in ("platform", "qt", "scale", "font")}
    baseline = ROOT / "tests/visual" / f"qt-{dark['qt']}-linux-offscreen"
    if args.update:
        baseline.mkdir(parents=True, exist_ok=True)
        for theme in ("dark", "light"):
            shutil.copyfile(current / f"{theme}.png", baseline / f"{theme}.png")
        (baseline / "environment.json").write_text(json.dumps(metadata, indent=2) + "\n")
        print(f"Updated baseline: {baseline}. Review both images before committing.")
        return 0
    if not (baseline / "environment.json").is_file():
        print("No reviewed baseline for this exact Qt environment; visual gate not executed.", file=sys.stderr)
        return 2
    if json.loads((baseline / "environment.json").read_text()) != metadata:
        print("Baseline font/platform/scale does not match; visual gate not executed.", file=sys.stderr)
        return 2
    results = {theme: compare(baseline / f"{theme}.png", current / f"{theme}.png") for theme in ("dark", "light")}
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "comparison.json").write_text(json.dumps(results, indent=2) + "\n")
    print(json.dumps(results, indent=2))
    return not all(result["passed"] for result in results.values())


if __name__ == "__main__":
    raise SystemExit(main())

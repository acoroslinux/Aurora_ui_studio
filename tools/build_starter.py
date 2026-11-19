# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Export an independent application starter with current offline documentation."""

from pathlib import Path
import shutil
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))


def build(output=None):
    from tools.build_docs import build as build_docs
    import aurora_ui as ui

    output = Path(output or ROOT / "dist/aurora-app-starter.zip").resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="aurora-starter-") as directory:
        stage = Path(directory) / "aurora-app"
        shutil.copytree(
            ROOT / "templates/aurora-app", stage, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "docs")
        )
        reference = stage / "docs/aurora-ui"
        shutil.copytree(ROOT / "docs", reference)
        build_docs(reference / "html", archive=False)
        shutil.copyfile(ROOT / "LICENSE", stage / "LICENSE")
        shutil.copyfile(ROOT / "COPYRIGHT", stage / "COPYRIGHT")
        (stage / "AURORA_VERSION").write_text(ui.__version__ + "\n")
        with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
            for file in sorted(stage.rglob("*")):
                if file.is_file():
                    archive.write(file, file.relative_to(stage.parent))
    print(output)
    return output


if __name__ == "__main__":
    build()

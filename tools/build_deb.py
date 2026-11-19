# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Build an architecture-independent Debian package without root or network."""

import argparse
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import tomllib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
DEPENDENCIES = [
    "python3 (>= 3.10)",
    "python3-typing-extensions",
    "python3-pyside6.qtcore (>= 6.8)",
    "python3-pyside6.qtgui (>= 6.8)",
    "python3-pyside6.qtqml (>= 6.8)",
    "python3-pyside6.qtquick (>= 6.8)",
    "python3-pyside6.qtquickcontrols2 (>= 6.8)",
    "qml6-module-qtquick",
    "qml6-module-qtquick-controls",
    "qml6-module-qtquick-layouts",
    "qml6-module-qtquick-window",
    "qml6-module-qtquick-dialogs",
    "qml6-module-qtquick-templates",
    "qml6-module-qtqml-workerscript",
    "libqt6svg6",
]


def build(output=None):
    if shutil.which("dpkg-deb") is None:
        raise RuntimeError("Install dpkg to get dpkg-deb")
    python_version = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]
    version = re.sub(r"(a|b|rc)([0-9]+)$", r"~\1\2", python_version)
    output = Path(output or ROOT / "dist" / f"aurora-ui-studio_{version}_all.deb").resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="aurora-deb-") as temporary:
        stage = Path(temporary)
        library = stage / "usr/lib/python3/dist-packages/aurora_ui"
        shutil.copytree(ROOT / "src/aurora_ui", library, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        data = stage / "usr/share/aurora-ui"
        shutil.copytree(
            ROOT / "examples", data / "examples", ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "inventory.py")
        )
        for directory in (
            "usr/bin",
            "usr/share/applications",
            "usr/share/icons/hicolor/scalable/apps",
            "usr/share/doc/aurora-ui-studio",
            "DEBIAN",
        ):
            (stage / directory).mkdir(parents=True, exist_ok=True)
        launcher = stage / "usr/bin/aurora-ui-studio"
        shutil.copyfile(ROOT / "packaging/aurora-ui-studio", launcher)
        launcher.chmod(0o755)
        shutil.copyfile(
            ROOT / "packaging/aurora-ui-studio.desktop", stage / "usr/share/applications/aurora-ui-studio.desktop"
        )
        shutil.copyfile(
            ROOT / "packaging/aurora-ui-studio.svg",
            stage / "usr/share/icons/hicolor/scalable/apps/aurora-ui-studio.svg",
        )
        docs = stage / "usr/share/doc/aurora-ui-studio"
        for name in ("README.md", "CHANGELOG.md", "LICENSE", "COPYRIGHT", "SECURITY.md"):
            shutil.copyfile(ROOT / name, docs / name)
        shutil.copyfile(ROOT / "packaging/copyright", docs / "copyright")
        shutil.copytree(ROOT / "docs", docs / "docs")
        from tools.build_docs import build as build_documentation

        with tempfile.TemporaryDirectory(prefix="aurora-deb-docs-") as documentation_temp:
            html = build_documentation(Path(documentation_temp) / "html", archive=False)
            shutil.copytree(html, docs / "html")
        size = sum(file.stat().st_size for file in stage.rglob("*") if file.is_file())
        control = f"""Package: aurora-ui-studio
Version: {version}
Section: devel
Priority: optional
Architecture: all
Maintainer: Manuel Rosa <manuelsilvarosa@gmail.com>
Installed-Size: {(size + 1023) // 1024}
Depends: {", ".join(DEPENDENCIES)}
Recommends: qt6-wayland
Description: Python Qt Quick interface kit and component laboratory
 Independent Python API for modern desktop interfaces, with data tables,
 charts, dockable panels and undo/redo. Includes runnable demonstrations.
"""
        (stage / "DEBIAN/control").write_text(control)
        stage.chmod(0o755)
        for path in stage.rglob("*"):
            path.chmod(0o755 if path.is_dir() or path == launcher else 0o644)
        subprocess.run(["dpkg-deb", "--build", "--root-owner-group", str(stage), str(output)], check=True)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    print(build(args.output))


if __name__ == "__main__":
    main()

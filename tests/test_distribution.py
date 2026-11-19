# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Build/extract a real .deb and run its installed entry points offscreen."""

import os
import shutil
import subprocess
import pytest


@pytest.mark.debian
def test_debian_package_metadata_contents_and_launchers(tmp_path):
    if not shutil.which("dpkg-deb"):
        pytest.skip("dpkg-deb unavailable")
    from tools.build_deb import build

    package = build(tmp_path / "studio.deb")
    metadata = subprocess.check_output(["dpkg-deb", "--field", str(package)], text=True)
    assert "Architecture: all" in metadata and "python3-pyside6.qtquick (>= 6.8)" in metadata
    assert "Recommends: qt6-wayland" in metadata
    stage = tmp_path / "extracted"
    subprocess.run(["dpkg-deb", "--extract", str(package), str(stage)], check=True)
    packaged_paths = [path.relative_to(stage).as_posix().lower() for path in stage.rglob("*")]
    assert not any("inventory" in path for path in packaged_paths), "Inventory must remain a source-only application"
    assert (stage / "usr/lib/python3/dist-packages/aurora_ui/charts.py").is_file()
    assert not (stage / "usr/lib/python3/dist-packages/aurora_inventory").exists()
    assert not (stage / "usr/share/aurora-ui/examples/inventory.py").exists()
    assert not (stage / "usr/bin/aurora-inventory").exists()
    assert (stage / "usr/share/aurora-ui/examples/assets/product.svg").is_file()
    assert (stage / "usr/share/applications/aurora-ui-studio.desktop").is_file()
    assert (stage / "usr/share/doc/aurora-ui-studio/html/index.html").is_file()
    assert (stage / "usr/share/doc/aurora-ui-studio/html/reference/datatable.html").is_file()
    assert (stage / "usr/share/doc/aurora-ui-studio/html/assets/search-index.js").is_file()
    assert (stage / "usr/share/aurora-ui/examples/recipes/forms.py").is_file()
    assert (stage / "usr/share/aurora-ui/examples/recipes/_support.py").is_file()
    env = dict(
        os.environ,
        QT_QPA_PLATFORM="offscreen",
        QT_QUICK_BACKEND="software",
        PYTHONDONTWRITEBYTECODE="1",
        PYTHONPATH=str(stage / "usr/lib/python3/dist-packages"),
        XDG_CONFIG_HOME=str(tmp_path / "config"),
    )
    for demo in ("workbench", "showcase"):
        result = subprocess.run(
            [str(stage / "usr/bin/aurora-ui-studio"), "--demo", demo, "--smoke-test"],
            cwd=tmp_path,
            env=env,
            text=True,
            capture_output=True,
            timeout=30,
        )
        assert result.returncode == 0, result.stderr
        assert not any(
            text in result.stderr for text in ("TypeError", "ReferenceError", "failed to load", "Error incubating")
        )
    documentation = subprocess.run(
        [str(stage / "usr/bin/aurora-ui-studio"), "--docs"],
        cwd=tmp_path,
        env=dict(env, BROWSER="/bin/true"),
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert documentation.returncode == 0, documentation.stderr
    assert not (tmp_path / "config").exists()


def test_wheel_license_author_typing_and_inventory_exclusion(tmp_path):
    import sys
    import zipfile
    from email.parser import Parser

    pytest.importorskip("build")
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    subprocess.run(
        [sys.executable, "-m", "build", "--wheel", "--no-isolation", "--outdir", str(tmp_path)],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
        timeout=90,
    )
    wheel = next(tmp_path.glob("*.whl"))
    with zipfile.ZipFile(wheel) as archive:
        paths = archive.namelist()
        assert not any("inventory" in path.lower() for path in paths)
        assert "aurora_ui/py.typed" in paths and "aurora_ui/__init__.pyi" in paths
        metadata = Parser().parsestr(
            archive.read(next(name for name in paths if name.endswith(".dist-info/METADATA"))).decode()
        )
        assert metadata["License-Expression"] == "GPL-3.0-only"
        assert "Manuel Rosa" in metadata["Author-email"]
        assert "manuelsilvarosa@gmail.com" in metadata["Author-email"]
        assert any(name.endswith("/licenses/LICENSE") for name in paths)


def test_debian_release_candidate_sorts_before_stable():
    if not shutil.which("dpkg"):
        pytest.skip("dpkg unavailable")
    subprocess.run(["dpkg", "--compare-versions", "1.0.0~rc1", "lt", "1.0.0"], check=True)

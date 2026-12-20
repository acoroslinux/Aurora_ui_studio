# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Install/upgrade/purge checks for an explicitly disposable Debian container."""

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess  # nosec B404 -- intentional package management in a disposable container.
import tempfile


def command(argv, *, env=None, cwd=None):
    return subprocess.run(argv, check=True, env=env, cwd=cwd, text=True, capture_output=True, timeout=300)  # nosec B603 -- fixed argv and explicit package paths, no shell.


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", type=Path, required=True)
    parser.add_argument("--previous", type=Path, help="An actual previous release artifact for a real upgrade check")
    parser.add_argument("--output", type=Path, default=Path("/tmp/aurora-lifecycle.json"))
    args = parser.parse_args()
    if os.environ.get("AURORA_DISPOSABLE_CONTAINER") != "1" or not Path("/.dockerenv").exists() or os.geteuid() != 0:
        parser.error(
            "Run only as root in a disposable Docker container with AURORA_DISPOSABLE_CONTAINER=1; never on your workstation"
        )
    package = args.package.resolve(strict=True)
    previous = args.previous.resolve(strict=True) if args.previous else None
    apt = shutil.which("apt-get")
    if apt is None:
        parser.error("apt-get is required")
    report = {"install": "not_run", "reinstall": "not_run", "upgrade": "not_run", "purge": "not_run"}
    with tempfile.TemporaryDirectory(prefix="aurora-installed-") as directory:
        work = Path(directory)
        env = dict(
            os.environ,
            QT_QPA_PLATFORM="offscreen",
            QT_QUICK_BACKEND="software",
            PYTHONDONTWRITEBYTECODE="1",
            XDG_CONFIG_HOME=str(work / "config"),
            DEBIAN_FRONTEND="noninteractive",
        )
        env.pop("PYTHONPATH", None)
        try:
            if previous:
                command([apt, "install", "-y", str(previous)], env=env, cwd=work)
                report["previous_version"] = command(["dpkg-query", "-W", "-f=${Version}", "aurora-ui-studio"]).stdout
            command([apt, "install", "-y", str(package)], env=env, cwd=work)
            report["version"] = command(["dpkg-query", "-W", "-f=${Version}", "aurora-ui-studio"]).stdout
            if previous:
                command(["dpkg", "--compare-versions", report["previous_version"], "lt", report["version"]])
                report["upgrade"] = "passed"
            command(["/usr/bin/python3", "-c", "import aurora_ui; print(aurora_ui.__version__)"], env=env, cwd=work)
            for demo in ("workbench", "showcase"):
                command(["/usr/bin/aurora-ui-studio", "--demo", demo, "--smoke-test"], env=env, cwd=work)
            installed = command(["dpkg-query", "-L", "aurora-ui-studio"]).stdout
            if "inventory" in installed.lower():
                raise RuntimeError("Inventory leaked into the library package")
            if not Path("/usr/share/doc/aurora-ui-studio/html/index.html").is_file():
                raise RuntimeError("Offline documentation was not installed")
            report["install"] = "passed"
            command([apt, "install", "--reinstall", "-y", str(package)], env=env, cwd=work)
            report["reinstall"] = "passed"
            command([apt, "purge", "-y", "aurora-ui-studio"], env=env, cwd=work)
            if Path("/usr/lib/python3/dist-packages/aurora_ui").exists() or Path("/usr/bin/aurora-ui-studio").exists():
                raise RuntimeError("Package files remained after purge")
            report["purge"] = "passed"
        finally:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

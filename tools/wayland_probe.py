# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Start a headless Weston compositor and run the real Qt Wayland plugin."""

import os
from pathlib import Path
import shutil
import subprocess  # nosec B404 -- fixed compositor/probe commands.
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]


def main():
    weston = shutil.which("weston")
    if not weston:
        print("Weston unavailable: the Wayland gate was not executed.", file=sys.stderr)
        return 2
    with tempfile.TemporaryDirectory(prefix="aurora-wayland-") as directory:
        runtime = Path(directory)
        runtime.chmod(0o700)
        env = dict(os.environ, XDG_RUNTIME_DIR=str(runtime), WAYLAND_DISPLAY="wayland-aurora")
        log = ROOT / "artifacts/quality/weston.log"
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open("w") as stream:
            process = subprocess.Popen(
                [weston, "--backend=headless-backend.so", "--socket=wayland-aurora", "--idle-time=0"],
                env=env,
                stdout=stream,
                stderr=stream,
            )  # nosec B603 -- absolute executable and fixed options.
            try:
                deadline = time.monotonic() + 10
                while not (runtime / "wayland-aurora").exists():
                    if process.poll() is not None or time.monotonic() > deadline:
                        print(f"Weston failed to start; see {log}", file=sys.stderr)
                        return 2
                    time.sleep(0.05)
                return subprocess.run(
                    [sys.executable, str(ROOT / "tools/platform_probe.py"), "--backend", "wayland"],
                    env=env,
                    check=False,
                    timeout=180,
                ).returncode  # nosec B603 -- project-owned probe, no shell.
            finally:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)


if __name__ == "__main__":
    raise SystemExit(main())

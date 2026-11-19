# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Persistent inventory reference application: /usr/bin/python3 examples/inventory.py."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from aurora_inventory.app import main

if __name__ == "__main__":
    raise SystemExit(main())

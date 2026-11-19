# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Compatibility snapshots must be stable across interpreter processes."""

import json
import os
from pathlib import Path
import subprocess
import sys

from tools.api_contract import manifest


def test_snapshot_matches_actual_api():
    baseline = json.loads((Path(__file__).resolve().parents[1] / "api/public.json").read_text())
    assert manifest() == baseline


def test_independent_processes_have_identical_contracts():
    code = "import json; from tools.api_contract import manifest; print(json.dumps(manifest(), sort_keys=True))"
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    first = subprocess.check_output([sys.executable, "-c", code], env=env, text=True)
    second = subprocess.check_output([sys.executable, "-c", code], env=env, text=True)
    assert first == second
    assert " at 0x" not in first
    contract = json.loads(first)
    assert contract["TextArea"]["events"] == ["input"]
    assert "themeColors" in contract["App"]["properties"]

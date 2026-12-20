# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Run reproducible checks and explicitly record unavailable release gates."""

import argparse
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess  # nosec B404 -- fixed developer-tool commands, never shell input.
import sys
import time

ROOT = Path(__file__).resolve().parents[1]


def executable(name):
    """Find tools in the active interpreter's environment even if it is not activated."""
    scripts = "Scripts" if os.name == "nt" else "bin"
    candidate = Path(sys.prefix) / scripts / name
    if candidate.is_file():
        return str(candidate)
    return shutil.which(name)


def run_checks(*, tests=False, output=None):
    output = Path(output or ROOT / "artifacts/quality")
    output.mkdir(parents=True, exist_ok=True)
    checks = []

    def execute(name, command, *, expected=0, timeout=300):
        started = time.monotonic()
        try:
            result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=timeout)  # nosec B603 -- argv from trusted check definitions.
            detail = result.stdout + result.stderr
            (output / f"{name}.log").write_text(detail, encoding="utf-8")
            passed = result.returncode == expected
            checks.append(
                dict(
                    name=name,
                    status="passed" if passed else "failed",
                    exit_code=result.returncode,
                    seconds=round(time.monotonic() - started, 3),
                    log=f"{name}.log",
                )
            )
            print(f"{name}: {checks[-1]['status']}", flush=True)
            return result
        except (OSError, subprocess.TimeoutExpired) as error:
            checks.append(dict(name=name, status="blocked", reason=str(error)))
            print(f"{name}: blocked", flush=True)
            return None

    def blocked(name, reason):
        checks.append(dict(name=name, status="blocked", reason=reason))
        print(f"{name}: blocked ({reason})", flush=True)

    ruff = os.environ.get("AURORA_RUFF_BIN") or executable("ruff")
    if ruff:
        execute("lint", [ruff, "check", "src", "tools", "examples", "tests"])
        execute("format", [ruff, "format", "--check", "--exclude", "*.pyi", "src", "tools", "examples", "tests"])
    else:
        blocked("lint", "Install Ruff from requirements-quality.txt")
    if importlib.util.find_spec("bandit"):
        execute(
            "bandit", [sys.executable, "-m", "bandit", "-r", "src", "-f", "json", "-o", str(output / "bandit.json")]
        )
    else:
        blocked("bandit", "Install Bandit from requirements-quality.txt")
    if importlib.util.find_spec("pylint"):
        execute(
            "pylint",
            [
                sys.executable,
                "-m",
                "pylint",
                "--errors-only",
                "--ignore-patterns",
                r".*\.pyi$",
                "--disable=no-name-in-module,no-member,not-an-iterable",
                "src/aurora_ui",
            ],
        )
    else:
        blocked("pylint", "Install Pylint from requirements-quality.txt")
    execute("secrets", [sys.executable, "tools/check_secrets.py"])
    execute("api-contract", [sys.executable, "tools/api_contract.py"])
    pyright = executable("pyright")
    if pyright:
        execute("typing-valid", [pyright, "--pythonpath", sys.executable, "--outputjson"])
        invalid = execute(
            "typing-invalid",
            [pyright, "--pythonpath", sys.executable, "tests/typing/invalid.py", "--outputjson"],
            expected=1,
        )
        if invalid is not None and invalid.returncode == 1:
            try:
                diagnostics = json.loads(invalid.stdout)["generalDiagnostics"]
                lines = {item["range"]["start"]["line"] + 1 for item in diagnostics if item["severity"] == "error"}
                expected_lines = {
                    number
                    for number, line in enumerate((ROOT / "tests/typing/invalid.py").read_text().splitlines(), 1)
                    if "# expected-type-error" in line
                }
                if not expected_lines <= lines:
                    checks[-1]["status"] = "failed"
                    checks[-1]["reason"] = "Expected invalid scalar/handler calls were not rejected"
            except (KeyError, ValueError):
                checks[-1]["status"] = "failed"
    else:
        blocked("typing", "Install Pyright from requirements-quality.txt")
    docs_output = output / "docs"
    execute("docs-build", [sys.executable, "tools/build_docs.py", "--output", str(docs_output)])
    execute("docs-links", [sys.executable, "tools/check_docs.py", "--output", str(docs_output)])
    if tests:
        execute("tests", [sys.executable, "-m", "pytest", "-q"], timeout=900)
    else:
        checks.append(dict(name="tests", status="not_run", reason="Use --tests for the complete release check"))
    if importlib.util.find_spec("pip_audit"):
        # Audit project-resolved Python dependencies; native OS libraries require distro updates.
        execute(
            "dependency-audit",
            [
                sys.executable,
                "-m",
                "pip_audit",
                str(ROOT),
                "--cache-dir",
                str(output / "pip-audit-cache"),
                "--format",
                "json",
                "--output",
                str(output / "dependencies.json"),
            ],
            timeout=180,
        )
    else:
        blocked("dependency-audit", "pip-audit is unavailable; no online vulnerability audit was performed")
    report = dict(
        checks=checks,
        all_requested_checks_passed=all(item["status"] == "passed" for item in checks if item["status"] != "not_run"),
        release_approved=False,
        note="Platform/manual/install-lifecycle gates in docs/production-readiness.md must also pass. This report does not approve a stable release.",
    )
    (output / "checks.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return (
        1
        if any(item["status"] == "failed" for item in checks)
        else 2
        if any(item["status"] == "blocked" for item in checks)
        else 0
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tests", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    return run_checks(tests=args.tests, output=args.output)


if __name__ == "__main__":
    raise SystemExit(main())

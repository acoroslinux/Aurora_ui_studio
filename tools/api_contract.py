# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Snapshot public names, signatures, properties and events for compatibility review."""

import argparse
import inspect
import json
from pathlib import Path
import sys
from PySide6.QtCore import QModelIndex, Property

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def manifest():
    import aurora_ui as ui

    result = {}
    for name in sorted(ui.__all__):
        obj = getattr(ui, name)
        entry = {"kind": "class" if inspect.isclass(obj) else "function"}
        try:
            entry["signature"] = signature(obj)
        except (ValueError, TypeError):
            pass
        if inspect.isclass(obj):
            entry["methods"] = {}
            entry["properties"] = []
            entry["defaults"] = {}
            events = set(getattr(obj, "events", ()))
            for base in reversed(obj.__mro__):
                if not base.__module__.startswith("aurora_ui"):
                    continue
                entry["defaults"].update(getattr(base, "defaults", {}))
                for member, value in base.__dict__.items():
                    if member.startswith("_"):
                        continue
                    if isinstance(value, (property, Property)):
                        entry["properties"].append(member)
                    elif inspect.isfunction(value) or isinstance(value, (staticmethod, classmethod)):
                        try:
                            entry["methods"][member] = signature(getattr(obj, member))
                        except (ValueError, TypeError):
                            pass
            entry["properties"] = sorted(set(entry["properties"]))
            entry["events"] = sorted(events)
        result[name] = entry
    return result


def signature(obj):
    value = inspect.signature(obj)

    # The implicit-parent sentinel is intentionally an opaque object, not an API value.
    def stable_default(parameter):
        default = parameter.default
        if default is inspect.Parameter.empty:
            return parameter
        if type(default) is object:
            return parameter.replace(default=_Display("<implicit parent>"))
        if isinstance(default, QModelIndex):
            if default.isValid():
                raise ValueError("Public defaults must not retain a live model index")
            return parameter.replace(default=_Display("QModelIndex()"))
        return parameter

    params = [stable_default(p) for p in value.parameters.values()]
    return str(value.replace(parameters=params))


class _Display:
    def __init__(self, value):
        self.value = value

    def __repr__(self):
        return self.value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--update", action="store_true")
    parser.add_argument("--path", type=Path, default=ROOT / "api/public.json")
    args = parser.parse_args()
    current = manifest()
    if args.update:
        args.path.parent.mkdir(parents=True, exist_ok=True)
        args.path.write_text(json.dumps(current, indent=2, sort_keys=True) + "\n")
        print(f"Updated {args.path}")
        return 0
    baseline = json.loads(args.path.read_text())
    changes = [key for key in sorted(set(baseline) | set(current)) if baseline.get(key) != current.get(key)]
    if changes:
        print("Public API changed: " + ", ".join(changes), file=sys.stderr)
        print("Review compatibility and release notes before explicitly updating the contract.", file=sys.stderr)
        return 1
    print(f"Public contract matches {len(current)} exports.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

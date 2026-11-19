# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Compare software-rendered PNGs with explicit pixel tolerances."""

import argparse
import json
from pathlib import Path
from PySide6.QtGui import QImage


def compare(reference, candidate, *, channel_delta=8, max_changed_ratio=0.01):
    first, second = QImage(str(reference)), QImage(str(candidate))
    if first.isNull() or second.isNull():
        raise ValueError("Both images must be readable")
    if first.size() != second.size():
        return dict(
            passed=False,
            reason="dimensions differ",
            reference=[first.width(), first.height()],
            candidate=[second.width(), second.height()],
        )
    first = first.convertToFormat(QImage.Format.Format_RGBA8888)
    second = second.convertToFormat(QImage.Format.Format_RGBA8888)
    a, b = bytes(first.constBits()), bytes(second.constBits())
    changed = 0
    for row in range(first.height()):
        start = row * first.bytesPerLine()
        for col in range(first.width()):
            offset = start + col * 4
            changed += any(abs(a[offset + c] - b[offset + c]) > channel_delta for c in range(4))
    ratio = changed / (first.width() * first.height())
    return dict(
        passed=ratio <= max_changed_ratio,
        changed_ratio=ratio,
        changed_pixels=changed,
        channel_delta=channel_delta,
        max_changed_ratio=max_changed_ratio,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--channel-delta", type=int, default=8)
    parser.add_argument("--max-changed-ratio", type=float, default=0.01)
    args = parser.parse_args()
    if not 0 <= args.channel_delta <= 255 or not 0 <= args.max_changed_ratio <= 1:
        parser.error("Invalid image tolerance")
    result = compare(
        args.reference, args.candidate, channel_delta=args.channel_delta, max_changed_ratio=args.max_changed_ratio
    )
    print(json.dumps(result, indent=2))
    return not result["passed"]


if __name__ == "__main__":
    raise SystemExit(main())

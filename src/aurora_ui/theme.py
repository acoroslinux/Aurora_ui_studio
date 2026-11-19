# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Shared design tokens and contrast-aware semantic colors."""

import math
from PySide6.QtGui import QColor

PALETTES = {
    "dark": dict(
        bg="#10131b",
        surface="#191e2a",
        raised="#2a3044",
        field="#141923",
        border="#30374a",
        text="#f0f1fa",
        muted="#9ca7bf",
        success="#65d5aa",
        warning="#edc16b",
        danger="#ed718b",
    ),
    "light": dict(
        bg="#f2f4f9",
        surface="#ffffff",
        raised="#e9e6ff",
        field="#f8f9fd",
        border="#dce0eb",
        text="#202438",
        muted="#63708b",
        success="#167b59",
        warning="#8c6011",
        danger="#c63353",
    ),
}
TOKENS = dict(
    control_height=44,
    input_height=46,
    row_height=42,
    radius=10,
    small_radius=6,
    large_radius=16,
    font_size=14,
    small_font_size=12,
    caption_size=11,
    title_size=22,
    heading_size=28,
    icon_size=18,
    gap=12,
    padding=24,
    focus_width=2,
)


def contrast_ratio(first: str, second: str) -> float:
    def luminance(value):
        color = QColor(value)
        if not color.isValid():
            raise ValueError("Invalid contrast color")

        def linear(v):
            return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4

        return sum(
            weight * linear(value)
            for weight, value in zip((0.2126, 0.7152, 0.0722), (color.redF(), color.greenF(), color.blueF()))
        )

    low, high = sorted((luminance(first), luminance(second)))
    return (high + 0.05) / (low + 0.05)


def foreground(background: str) -> str:
    return max(("#000000", "#ffffff"), key=lambda color: contrast_ratio(color, background))


def _tinted(background, color, opacity=0.13):
    base, tint = QColor(background), QColor(color)
    alpha = opacity * tint.alphaF()
    return QColor.fromRgbF(
        *(a * (1 - alpha) + b * alpha for a, b in zip(base.getRgbF()[:3], tint.getRgbF()[:3]))
    ).name()


def _readable(color, backgrounds, theme):
    value = QColor(color)
    target = QColor("#ffffff" if theme == "dark" else "#000000")
    best, score = value.name(), -1.0
    for _ in range(100):
        ratio = min(contrast_ratio(value.name(), background) for background in backgrounds)
        if ratio > score:
            best, score = value.name(), ratio
        if ratio >= 4.5:
            break
        value = QColor.fromRgbF(*(a * 0.94 + b * 0.06 for a, b in zip(value.getRgbF()[:3], target.getRgbF()[:3])))
    return best


def palette(theme="dark", accent="#8b7cf8", overrides=None, high_contrast=False):
    result = dict(PALETTES[theme])
    if high_contrast:
        result.update(
            dict(
                bg="#000000",
                surface="#080808",
                field="#101010",
                raised="#202020",
                text="#ffffff",
                muted="#dddddd",
                border="#999999",
            )
            if theme == "dark"
            else dict(
                bg="#ffffff",
                surface="#ffffff",
                field="#ffffff",
                raised="#eeeeee",
                text="#000000",
                muted="#303030",
                border="#606060",
            )
        )
    result.update(overrides or {})
    result["accent"] = accent
    result["on_accent"] = foreground(accent)
    result["on_danger"] = foreground(result["danger"])
    result["focus"] = result["text"]
    backgrounds = [result[key] for key in ("bg", "surface", "field", "raised")]
    result["link"] = _readable(accent, backgrounds, theme)
    for tone, color in (
        ("info", accent),
        ("success", result["success"]),
        ("warning", result["warning"]),
        ("danger", result["danger"]),
    ):
        result[tone + "_text"] = _readable(color, backgrounds + [_tinted(base, color) for base in backgrounds], theme)
    return result


def validate_design(state):
    if state.get("density", "comfortable") not in ("comfortable", "compact"):
        raise ValueError("density must be comfortable or compact")
    if type(state.get("high_contrast", False)) is not bool:
        raise TypeError("high_contrast must be bool")
    scale = state.get("text_scale", 1.0)
    if type(scale) not in (int, float) or not math.isfinite(scale) or not 0.75 <= scale <= 2.5:
        raise ValueError("text_scale must be between 0.75 and 2.5")
    values = state.get("design_tokens", {})
    if not isinstance(values, dict) or values.keys() - TOKENS.keys():
        raise ValueError("Unknown design token")
    if any(type(v) not in (int, float) or not math.isfinite(v) or not 1 <= v <= 256 for v in values.values()):
        raise ValueError("Design tokens must be finite numbers between 1 and 256")


def metrics(state):
    result = dict(TOKENS)
    if state.get("density") == "compact":
        result.update(control_height=36, input_height=38, row_height=36)
    result.update(state.get("design_tokens", {}))
    for key in ("font_size", "small_font_size", "caption_size", "title_size", "heading_size"):
        result[key] = round(result[key] * state.get("text_scale", 1), 2)
    return result

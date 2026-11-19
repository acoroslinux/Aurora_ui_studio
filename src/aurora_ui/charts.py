# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Qt-painted charts with the same renderer for the scene and PNG export."""

from copy import deepcopy
import math
from pathlib import Path
from PySide6.QtCore import QObject, Property, QRectF, Qt, Slot
from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPainterPath, QPen
from PySide6.QtQuick import QQuickPaintedItem
from PySide6.QtQml import qmlRegisterType
from .core import Component
from .models import ui_thread
from .theme import palette

COLORS = ["#8b7cf8", "#38bfa8", "#f2b45b", "#6ba8ff", "#ed718b", "#b992f2"]
PALETTES = {
    "dark": {"text": "#e8eaf3", "muted": "#a1abc2", "border": "#30384a", "surface": "#191e2a"},
    "light": {"text": "#202638", "muted": "#667087", "border": "#d9ddeb", "surface": "#ffffff"},
}


class Chart(Component):
    kind = "chart"
    defaults = {
        "chart_type": "line",
        "title": "",
        "series": [],
        "categories": [],
        "show_legend": True,
        "height": 280,
        "point_index": -1,
        "point_series": 0,
    }
    events = ("point", "hover")

    def _validate(self, properties):
        super()._validate(properties)
        state = {**self._state, **properties}
        kind = state["chart_type"]
        if kind not in ("line", "bar", "pie"):
            raise ValueError("chart_type must be line, bar or pie")
        series, categories = state["series"], state["categories"]
        if (
            not isinstance(series, list)
            or not isinstance(categories, list)
            or any(not isinstance(c, str) for c in categories)
        ):
            raise TypeError("series and categories must be lists")
        if (
            type(state["point_index"]) is not int
            or state["point_index"] < -1
            or type(state["point_series"]) is not int
            or state["point_series"] < 0
        ):
            raise ValueError("Chart point indices must be integers with point_index >= -1 and point_series >= 0")
        if type(state["show_legend"]) is not bool:
            raise TypeError("show_legend must be bool")
        lengths = set()
        for entry in series:
            if not isinstance(entry, dict) or entry.keys() - {"name", "values", "color"}:
                raise ValueError("Invalid series")
            if not isinstance(entry.get("name", ""), str) or not isinstance(entry.get("values"), list):
                raise TypeError("A series requires values and accepts name/color")
            if "color" in entry and (not isinstance(entry["color"], str) or not QColor(entry["color"]).isValid()):
                raise ValueError("Invalid series color")
            values = entry["values"]
            if any(type(v) not in (int, float) or not math.isfinite(v) or abs(v) > 1e100 for v in values):
                raise ValueError("Use finite numeric values with a magnitude up to 1e100")
            if kind == "pie" and any(v < 0 for v in values):
                raise ValueError("A pie chart requires nonnegative values")
            lengths.add(len(values))
        if len(lengths) > 1 or categories and lengths and len(categories) not in lengths:
            raise ValueError("Series and categories must have the same number of points")
        if kind == "pie" and len(series) > 1:
            raise ValueError("A pie chart uses a single series")

    @Slot(result=str)
    def describe(self):
        parts = [self.get("title") or "Chart", self.get("chart_type") + " chart"]
        categories = self.get("categories")
        for si, series in enumerate(self.get("series")):
            samples = [
                f"{categories[i] if categories else i + 1}: {value}" for i, value in enumerate(series["values"][:20])
            ]
            parts.append((series.get("name") or f"Series {si + 1}") + ": " + ", ".join(samples))
        return ". ".join(parts)

    @Slot(int, result=bool)
    def movePoint(self, step):
        if type(step) is not int or step not in (-1, 1):
            raise ValueError("step must be -1 or 1")
        points = [(si, i) for si, series in enumerate(self.get("series")) for i in range(len(series["values"]))]
        if not points:
            return False
        current = (self.get("point_series"), self.get("point_index"))
        position = points.index(current) if current in points else (-1 if step == 1 else 0)
        si, index = points[(position + step) % len(points)]
        self.set(point_series=si, point_index=index)
        return True

    @Slot()
    def activateSelectedPoint(self):
        si, index = self.get("point_series"), self.get("point_index")
        if 0 <= si < len(self.get("series")) and 0 <= index < len(self.get("series")[si]["values"]):
            self.activatePoint(si, index)

    def point(self, series, index):
        values = self.get("series")
        if (
            type(series) is not int
            or type(index) is not int
            or not 0 <= series < len(values)
            or not 0 <= index < len(values[series]["values"])
        ):
            raise IndexError("Point out of range")
        categories = self.get("categories")
        return {
            "series": series,
            "index": index,
            "name": values[series].get("name", ""),
            "category": categories[index] if categories else str(index + 1),
            "value": values[series]["values"][index],
        }

    @Slot(int, int)
    def activatePoint(self, series, index):
        if not self._removed and self.get("enabled", True):
            self._call_callback("point", self.point(series, index))

    def export_png(self, path, *, width=1000, height=560, theme=None):
        ui_thread(self)
        if any(type(v) is not int or not 64 <= v <= 8192 for v in (width, height)):
            raise ValueError("Use integer dimensions between 64 and 8192")
        app = self.application
        theme = theme or (app.get("theme") if app else "dark")
        if theme not in PALETTES:
            raise ValueError("Invalid theme")
        colors = palette(
            theme,
            app.get("accent") if app else "#8b7cf8",
            app.get("colors") if app else None,
            app.get("high_contrast") if app else False,
        )
        image = QImage(width, height, QImage.Format.Format_ARGB32_Premultiplied)
        image.fill(QColor(colors["surface"]))
        painter = QPainter(image)
        try:
            paint_chart(painter, QRectF(0, 0, width, height), self.state, colors, app.get("text_scale") if app else 1.0)
        finally:
            painter.end()
        if not image.save(str(Path(path)), "PNG"):
            raise OSError(f"Could not save the chart: {path}")
        return Path(path)


def _font(size=11, bold=False):
    font = QFont()
    font.setPixelSize(size)
    font.setBold(bold)
    return font


def paint_chart(painter, bounds, state, colors, text_scale=1.0):
    """Return hit paths with original series/point coordinates."""

    def font(size=11, bold=False):
        return _font(max(1, round(size * text_scale)), bold)

    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    text = QColor(colors.get("text", "#eeeeee"))
    muted = QColor(colors.get("muted", "#9ba5bc"))
    border = QColor(colors.get("border", "#30384a"))
    width, height = bounds.width(), bounds.height()
    painter.setFont(font(15, True))
    painter.setPen(text)
    title = state["title"]
    if title:
        painter.drawText(
            QRectF(16, 8, max(0, width - 32), 25 * text_scale),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            title,
        )
    series, categories = state["series"], state["categories"]
    values = [v for entry in series for v in entry["values"]]
    if not values or state["chart_type"] == "pie" and sum(values) == 0:
        painter.setFont(font(13))
        painter.setPen(muted)
        painter.drawText(bounds, Qt.AlignmentFlag.AlignCenter, "No data")
        return []
    count = len(series[0]["values"])
    categories = categories or [str(i + 1) for i in range(count)]
    top = 18 + 25 * text_scale if title else 18
    # A compact legend wraps onto rows and reserves its own space.
    legend = (
        [(categories[i], COLORS[i % len(COLORS)]) for i in range(count)]
        if state["chart_type"] == "pie"
        else [
            (entry.get("name", "") or f"Series {i + 1}", entry.get("color", COLORS[i % len(COLORS)]))
            for i, entry in enumerate(series)
        ]
    )
    legend_height = 0
    if state["show_legend"]:
        per_row = max(1, int((width - 32) / (155 * text_scale)))
        legend_height = math.ceil(len(legend) / per_row) * 22 * text_scale + 8
        # Keep a plot area even with many series; extra legend entries are clipped.
        legend_height = min(legend_height, max(22 * text_scale, height * 0.3))
        painter.setFont(font())
        for i, (name, color) in enumerate(legend):
            x, y = 16 + i % per_row * 155 * text_scale, height - legend_height + i // per_row * 22 * text_scale
            if y > height - 18:
                break
            painter.fillRect(QRectF(x, y + 5, 10, 10), QColor(color))
            painter.setPen(muted)
            label = painter.fontMetrics().elidedText(name, Qt.TextElideMode.ElideRight, 130)
            painter.drawText(QRectF(x + 17, y, 133 * text_scale, 21 * text_scale), Qt.AlignmentFlag.AlignVCenter, label)
    plot = QRectF(
        58 * text_scale,
        top,
        max(1, width - 58 * text_scale - 20),
        max(1, height - top - legend_height - 36 * text_scale),
    )
    hits = []
    if state["chart_type"] == "pie":
        diameter = min(max(1, width - 40), plot.height())
        circle = QRectF((width - diameter) / 2, top, diameter, diameter)
        start, total = 90.0, sum(values)
        for index, value in enumerate(values):
            span = -360 * value / total
            if value:
                path = QPainterPath()
                path.moveTo(circle.center())
                path.arcTo(circle, start, span)
                path.closeSubpath()
                painter.setPen(QPen(border, 1))
                painter.setBrush(QColor(COLORS[index % len(COLORS)]))
                painter.drawPath(path)
                hits.append((path, 0, index))
            start += span
        return hits
    low, high = min(0, min(values)), max(0, max(values))
    if high == low:
        high = low + 1
    spread = high - low

    def yvalue(v):
        return plot.bottom() - (v - low) / spread * plot.height()

    painter.setFont(font())
    for tick in range(5):
        value = low + spread * tick / 4
        y = yvalue(value)
        painter.setPen(QPen(border, 1))
        painter.drawLine(plot.left(), y, plot.right(), y)
        painter.setPen(muted)
        label = f"{value:.3g}"
        painter.drawText(
            QRectF(0, y - 10 * text_scale, 50 * text_scale, 20 * text_scale),
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
            label,
        )
    stride = max(1, math.ceil(count / max(1, int(plot.width() / 78))))
    group = plot.width() / count
    for index in range(0, count, stride):
        x = plot.left() + (index + 0.5) * group
        label = painter.fontMetrics().elidedText(
            categories[index], Qt.TextElideMode.ElideRight, max(20, int(group * stride - 6))
        )
        painter.drawText(
            QRectF(x - group * stride / 2, plot.bottom() + 6, group * stride, 22 * text_scale),
            Qt.AlignmentFlag.AlignHCenter,
            label,
        )
    for si, entry in enumerate(series):
        color = QColor(entry.get("color", COLORS[si % len(COLORS)]))
        if state["chart_type"] == "bar":
            bar_width = group * 0.76 / len(series)
            for index, value in enumerate(entry["values"]):
                x = plot.left() + group * index + group * 0.12 + si * bar_width
                y, zero = yvalue(value), yvalue(0)
                rect = QRectF(x + 1, min(y, zero), max(1, bar_width - 2), max(1, abs(y - zero)))
                painter.fillRect(rect, color)
                path = QPainterPath()
                path.addRect(rect.adjusted(-2, -3, 2, 3))
                hits.append((path, si, index))
        else:
            line = QPainterPath()
            for index, value in enumerate(entry["values"]):
                x = plot.left() + group * (index + 0.5)
                y = yvalue(value)
                if index:
                    line.lineTo(x, y)
                else:
                    line.moveTo(x, y)
                path = QPainterPath()
                path.addEllipse(QRectF(x - 7, y - 7, 14, 14))
                hits.append((path, si, index))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(color, 2.5))
            painter.drawPath(line)
            painter.setBrush(color)
            for path, series_index, index in hits:
                if series_index == si:
                    center = path.boundingRect().center()
                    painter.drawEllipse(center, 3, 3)
    return hits


class ChartSurface(QQuickPaintedItem):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._node, self._colors, self._hits, self._hover = None, dict(PALETTES["dark"]), [], None
        self._text_scale = 1.0
        self.setAcceptHoverEvents(True)
        self.setAcceptedMouseButtons(Qt.MouseButton.LeftButton)

    def _get_text_scale(self):
        return getattr(self, "_text_scale", 1.0)

    def _set_text_scale(self, value):
        self._text_scale = float(value)
        self.update()

    textScale = Property(float, _get_text_scale, _set_text_scale)

    def _get_node(self):
        return self._node

    def _set_node(self, node):
        if self._node is node:
            return
        if self._node is not None:
            self._node.stateChanged.disconnect(self.update)
        self._node = node
        if node is not None:
            node.stateChanged.connect(self.update)
        self.update()

    node = Property(QObject, _get_node, _set_node)

    def _get_colors(self):
        return deepcopy(self._colors)

    def _set_colors(self, colors):
        self._colors = dict(colors)
        self.update()

    colors = Property("QVariantMap", _get_colors, _set_colors)

    def paint(self, painter):
        if self._node is not None and not self._node._removed:
            self._hits = paint_chart(painter, self.boundingRect(), self._node.state, self._colors, self._text_scale)
            selected = (self._node.get("point_series"), self._node.get("point_index"))
            for path, si, index in self._hits:
                if (si, index) == selected:
                    painter.setPen(QPen(QColor(self._colors.get("text", "#ffffff")), 2))
                    painter.setBrush(Qt.BrushStyle.NoBrush)
                    painter.drawRoundedRect(path.boundingRect().adjusted(-3, -3, 3, 3), 3, 3)

    def _hit(self, point):
        return next(((si, index) for path, si, index in reversed(self._hits) if path.contains(point)), None)

    def hoverMoveEvent(self, event):
        hit = self._hit(event.position())
        if hit != self._hover and self._node is not None and not self._node._removed:
            self._hover = hit
            self._node._call_callback("hover", self._node.point(*hit) if hit else None)
        super().hoverMoveEvent(event)

    def hoverLeaveEvent(self, event):
        if self._hover is not None and self._node is not None and not self._node._removed:
            self._hover = None
            self._node._call_callback("hover", None)
        super().hoverLeaveEvent(event)

    def mousePressEvent(self, event):
        hit = self._hit(event.position())
        if hit and self._node is not None:
            self._node.activatePoint(*hit)
            event.accept()
        else:
            event.ignore()


qmlRegisterType(ChartSurface, "AuroraUI", 1, 0, "ChartSurface")

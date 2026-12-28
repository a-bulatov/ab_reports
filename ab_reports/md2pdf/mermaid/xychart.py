"""Диаграммы XY (``xychart-beta`` / ``xychart``).

Отображает категориальные столбчатые и линейные диаграммы с необязательным
заголовком, числовой осью Y с линиями сетки и делениями, а также подписями
категорий на оси X.
"""
from __future__ import annotations

import math
import re

from . import Diagram, NODE_FONT, TEXT_COLOR, measure

_BAR_COLORS = [
    (79, 129, 189), (192, 80, 77), (155, 187, 89), (128, 100, 162),
    (247, 150, 70), (75, 172, 198),
]

_TITLE_RE = re.compile(r'^title\s+(?:"([^"]*)"|\'([^\']*)\'|(.+?))\s*$', re.I)
_XAXIS_RE = re.compile(
    r'^x-axis(?:\s+(?:"([^"]*)"|\'([^\']*)\'))?\s*\[(.*)\]$', re.I)
_YAXIS_RE = re.compile(
    r'^y-axis(?:\s+(?:"([^"]*)"|\'([^\']*)\'))?\s*'
    r'([-+]?\d*\.?\d+)\s*-->\s*([-+]?\d*\.?\d+)\s*$', re.I)
_SERIES_RE = re.compile(
    r'^(bar|line)(?:\s+(?:"([^"]*)"|\'([^\']*)\'|([^\[\s]+)))?\s*\[(.*)\]$', re.I)

_VALUE_RE = re.compile(r'^([-+]?\d*\.?\d+)\s*(?:"([^"]*)"|\'([^\']*)\')?\s*$')


def _split_quoted(text: str, sep: str = ",") -> list[str]:
    """Разбивает по ``sep``, игнорируя разделители внутри кавычек."""
    parts = []
    cur = []
    quote = None
    for ch in text:
        if ch in ('"', "'"):
            if quote == ch:
                quote = None
            elif quote is None:
                quote = ch
            cur.append(ch)
        elif ch == sep and quote is None:
            parts.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
    if cur:
        parts.append("".join(cur))
    return parts


def _parse_values(text: str) -> tuple[list[float], list[str]]:
    """Разбирает тело серии вида ``10, 20 "label", 8`` на значения и подписи."""
    values: list[float] = []
    labels: list[str] = []
    for chunk in _split_quoted(text):
        chunk = chunk.strip()
        if not chunk:
            continue
        m = _VALUE_RE.match(chunk)
        if m:
            values.append(float(m.group(1)))
            labels.append(m.group(2) or m.group(3) or "")
    return values, labels


def parse(lines: list[str]) -> dict:
    model = {
        "title": "",
        "x_title": "",
        "categories": [],
        "y_title": "",
        "y_min": None,
        "y_max": None,
        "series": [],  # каждый: {"kind": "bar"|"line", "name": str, "values": [..]}
    }
    for raw in lines:
        s = raw.strip()
        if not s or s.startswith("%%"):
            continue
        m = _TITLE_RE.match(s)
        if m:
            model["title"] = (m.group(1) or m.group(2) or m.group(3) or "").strip()
            continue
        m = _XAXIS_RE.match(s)
        if m:
            model["x_title"] = (m.group(1) or m.group(2) or "").strip()
            cats = [c.strip().strip("'\"") for c in m.group(3).split(",")]
            model["categories"] = [c for c in cats if c != ""]
            continue
        m = _YAXIS_RE.match(s)
        if m:
            model["y_title"] = (m.group(1) or m.group(2) or "").strip()
            model["y_min"] = float(m.group(3))
            model["y_max"] = float(m.group(4))
            continue
        m = _SERIES_RE.match(s)
        if m:
            kind = m.group(1).lower()
            name = (m.group(2) or m.group(3) or m.group(4) or "").strip()
            values, labels = _parse_values(m.group(5))
            if values:
                model["series"].append({
                    "kind": kind, "name": name, "values": values, "labels": labels,
                })
    return model


def layout(model: dict, max_width: float, fonts) -> Diagram:
    categories = model["categories"]
    series = model["series"]
    if not categories or not series:
        return Diagram(0, 0, [])

    # диапазон y
    y_min = model["y_min"]
    y_max = model["y_max"]
    if y_min is None or y_max is None:
        allv = [v for s in series for v in s["values"]]
        lo = min(allv) if allv else 0.0
        hi = max(allv) if allv else 1.0
        if y_min is None:
            y_min = lo
        if y_max is None:
            y_max = hi
    if y_min == y_max:
        y_min -= 1.0
        y_max += 1.0

    W = max_width
    title_h = 22.0 if model["title"] else 8.0
    has_names = any(s["name"] for s in series)
    legend_h = 16.0 if has_names else 0.0
    y_axis_w = 48.0
    right_pad = 14.0
    plot_h = 220.0
    xlabel_h = 30.0

    plot_top = title_h + legend_h
    plot_x0 = y_axis_w
    plot_y0 = plot_top
    plot_w = max(60.0, W - y_axis_w - right_pad)
    H = plot_top + plot_h + xlabel_h

    ops = []

    # заголовок
    if model["title"]:
        lw = measure(fonts, model["title"], NODE_FONT)
        ops.append(("text", (W - lw) / 2, 3, model["title"], NODE_FONT, "sans",
                    "bold", "normal", TEXT_COLOR, "left"))

    # легенда
    if has_names:
        lx = plot_x0
        for i, s in enumerate(series):
            if not s["name"]:
                continue
            color = _BAR_COLORS[i % len(_BAR_COLORS)]
            ops.append(("rect", lx, plot_top - legend_h + 3, 9, 9, color, None, 0.6))
            lx += 12
            lw = measure(fonts, s["name"], 8.0)
            ops.append(("text", lx, plot_top - legend_h + 2, s["name"], 8.0, "sans",
                        "normal", "normal", TEXT_COLOR, "left"))
            lx += lw + 14

    n = len(categories)
    slot_w = plot_w / n

    def y_of(v):
        return plot_y0 + plot_h - (v - y_min) / (y_max - y_min) * plot_h

    # линии сетки + подписи оси Y
    ticks = _nice_ticks(y_min, y_max)
    grid_color = (226, 226, 226)
    axis_color = (120, 120, 120)
    for t in ticks:
        ty = y_of(t)
        ops.append(("line", plot_x0, ty, plot_x0 + plot_w, ty, grid_color, 0.6, None))
        label = _fmt(t)
        lw = measure(fonts, label, 8.0)
        ops.append(("text", plot_x0 - lw - 5, ty - 4, label, 8.0, "sans", "normal",
                    "normal", (110, 110, 110), "left"))

    # оси
    ops.append(("line", plot_x0, plot_y0, plot_x0, plot_y0 + plot_h, axis_color, 0.8, None))
    ops.append(("line", plot_x0, plot_y0 + plot_h, plot_x0 + plot_w,
                plot_y0 + plot_h, axis_color, 0.8, None))

    # заголовок оси Y (повернуть сложно; рисуем горизонтально над осью)
    if model["y_title"]:
        ops.append(("text", 2, plot_y0 - 10, model["y_title"], 8.0, "sans", "normal",
                    "normal", (90, 90, 90), "left"))

    # подписи категорий оси X
    for i, cat in enumerate(categories):
        cx = plot_x0 + (i + 0.5) * slot_w
        lw = measure(fonts, cat, 8.0)
        # пропускаем подписи, если слишком тесно
        if lw > slot_w and n > 1 and i % 2 == 1:
            continue
        ops.append(("text", cx - lw / 2, plot_y0 + plot_h + 5, cat, 8.0, "sans",
                    "normal", "normal", (90, 90, 90), "left"))

    # заголовок оси X
    if model["x_title"]:
        lw = measure(fonts, model["x_title"], 8.0)
        ops.append(("text", plot_x0 + (plot_w - lw) / 2, H - 12,
                    model["x_title"], 8.0, "sans", "normal", "normal",
                    (90, 90, 90), "left"))

    # серии
    n_bars = sum(1 for s in series if s["kind"] == "bar")
    bar_w = slot_w * 0.62 / max(1, n_bars)
    bar_index = 0
    line_index = 0
    for s in series:
        color = _BAR_COLORS[(bar_index + line_index) % len(_BAR_COLORS)]
        vals = s["values"]
        labels = s.get("labels", [])
        if s["kind"] == "bar":
            for i in range(n):
                if i >= len(vals):
                    break
                cx = plot_x0 + (i + 0.5) * slot_w
                off = (bar_index - (n_bars - 1) / 2) * bar_w
                bx = cx + off - bar_w / 2
                by = y_of(vals[i])
                bh = plot_y0 + plot_h - by
                if bh < 0:
                    by, bh = plot_y0 + plot_h, -bh
                ops.append(("rect", bx, by, bar_w, max(0.5, bh), color, None, 0.6))
                _emit_point_label(ops, fonts, bx + bar_w / 2, y_of(vals[i]),
                                  labels, i, color)
            bar_index += 1
        else:  # линия
            pts = []
            for i in range(n):
                if i >= len(vals):
                    break
                cx = plot_x0 + (i + 0.5) * slot_w
                pts.append((cx, y_of(vals[i])))
            if len(pts) >= 2:
                for a, b in zip(pts, pts[1:]):
                    ops.append(("line", a[0], a[1], b[0], b[1], color, 1.4, None))
            for px, py in pts:
                ops.append(("circle", px, py, 2.4, color, None, 0.6))
            for i in range(len(pts)):
                _emit_point_label(ops, fonts, pts[i][0], pts[i][1], labels, i, color)
            line_index += 1

    return Diagram(W, H, ops)


def _emit_point_label(ops, fonts, cx, y, labels, i, color) -> None:
    if i < len(labels) and labels[i]:
        lw = measure(fonts, labels[i], 8.0)
        ops.append(("text", cx - lw / 2, max(2.0, y - 12), labels[i], 8.0,
                    "sans", "normal", "normal", color, "left"))


def _nice_ticks(vmin: float, vmax: float, max_ticks: int = 8) -> list:
    if vmin == vmax:
        return [vmin]
    rng = vmax - vmin
    raw = rng / max_ticks
    mag = 10 ** math.floor(math.log10(raw))
    step = mag
    for m in (2.0, 2.5, 5.0, 10.0):
        if raw <= m * mag:
            step = m * mag
            break
    start = math.ceil(vmin / step) * step
    ticks = []
    t = start
    while t <= vmax + 1e-9:
        ticks.append(t)
        t += step
    return ticks


def _fmt(v: float) -> str:
    if abs(v - round(v)) < 1e-9:
        return "%d" % round(v)
    return ("%.2f" % v).rstrip("0").rstrip(".")

"""외부 라이브러리 없이 인라인 SVG 로 그리는 간단한 차트 (오프라인에서도 동작)."""
from __future__ import annotations

import math
from html import escape

COLORS = {
    "pass": "#2e9e5b", "fail": "#d64545", "warn": "#e0a100", "skip": "#8a94a6",
    "info": "#3b82c4", "bar": "#3b82c4", "track": "#e6eaf0",
}


def donut(parts: list[tuple[str, float, str]], center: str, size: int = 140) -> str:
    """parts: (label, value, color). 값이 모두 0 이면 빈 고리를 그린다."""
    r, sw = size / 2 - 12, 18
    cx = cy = size / 2
    circ = 2 * math.pi * r
    total = sum(v for _, v, _ in parts)
    out = [f'<svg viewBox="0 0 {size} {size}" width="{size}" height="{size}" role="img" '
           f'aria-label="{escape(center)}">',
           f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{COLORS["track"]}" stroke-width="{sw}"/>']
    off = 0.0
    for label, v, color in parts:
        if total and v:
            seg = circ * v / total
            out.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{color}" '
                       f'stroke-width="{sw}" stroke-dasharray="{seg:.2f} {circ - seg:.2f}" '
                       f'stroke-dashoffset="{-off:.2f}" transform="rotate(-90 {cx} {cy})">'
                       f'<title>{escape(label)}: {v:g}</title></circle>')
            off += seg
    out.append(f'<text x="{cx}" y="{cy + 6}" text-anchor="middle" font-size="18" font-weight="700" '
               f'fill="currentColor">{escape(center)}</text></svg>')
    return "".join(out)


def hbars(rows: list[tuple[str, float | None, str]], width: int = 360, maximum: float = 100.0,
          unit: str = "%") -> str:
    """rows: (label, value|None, color). None 은 'N/A' 로 표시한다."""
    rh, lw = 24, 110
    h = rh * len(rows) + 4
    bw = width - lw - 56
    out = [f'<svg viewBox="0 0 {width} {h}" width="100%" style="max-width:{width}px" role="img">']
    for i, (label, v, color) in enumerate(rows):
        y = i * rh + 2
        out.append(f'<text x="0" y="{y + 15}" font-size="12" fill="currentColor">{escape(label)}</text>')
        out.append(f'<rect x="{lw}" y="{y + 3}" width="{bw}" height="14" rx="3" fill="{COLORS["track"]}"/>')
        if v is None:
            txt = "N/A"
        else:
            w = max(0.0, min(v / maximum, 1.0)) * bw
            out.append(f'<rect x="{lw}" y="{y + 3}" width="{w:.1f}" height="14" rx="3" fill="{color}"/>')
            txt = f"{v:.1f}{unit}" if unit == "%" else f"{v:g}{unit}"
        out.append(f'<text x="{lw + bw + 6}" y="{y + 15}" font-size="12" fill="currentColor">{txt}</text>')
    out.append("</svg>")
    return "".join(out)

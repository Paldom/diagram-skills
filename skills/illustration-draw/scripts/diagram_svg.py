#!/usr/bin/env python3
"""diagram_svg.py — more diagram kinds, compiled from a JSON spec as inline figures.

Kinds (each has a sample: --sample NAME):
  sequence   messages between 2-5 participants over time, on lifelines
  gantt      bars on a shared time scale (a roadmap), optional milestones
  line       1-3 series over an ordered x axis; the y axis starts at zero, end values printed
  venn       2 or 3 overlapping sets with the overlap named
  funnel     stages that shrink: bar widths are linear to the values, values printed
  pyramid    a ranked hierarchy, apex first
  spans      a trace waterfall: where the time went, each span at its start with its duration
  heatmap    rows x columns of numbers (linear tint, value printed) or yes/no marks
  kanban     cards in state columns
  journey    stages of an experience with a 1-5 mood curve
  state      named states on a line: next-step arrows, jumps arc above, ways back arc below, retries loop
  mindmap    one centre, 3-8 branches, up to 4 leaves each
  bridge     a running total from start to end through signed steps (a cost bridge)
  delta      two versions of a system row by row: kept, changed, removed, added

It runs on the infographic block engine (same canvas, tokens, honesty rules and CLI), so
any of these can also be a section of an infographic `poster`.

Spec (JSON): {"title": "...", "kind": "<one of the above>", ...keys of that kind (see --sample)...,
              "source"?: "..."}

Usage:
    python3 diagram_svg.py SPEC.json --out OUT.svg [--design-system PATH] [--canvas social|square|wide]
    python3 diagram_svg.py --sample NAME
    python3 diagram_svg.py --self-test
Exit 1 with ERROR lines on an invalid spec.
"""

from __future__ import annotations

import itertools
import math
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import design_tokens as dt
import infographic_svg as ig
from build_svg import mix, text_w, wrap
from infographic_svg import Ctx, W, err

Out = tuple[list[str], float]


def on(c: dict, bg: str) -> str:
    """Ink or canvas, whichever reads better on `bg`."""
    return c["ink"] if dt.contrast(c["ink"], bg) >= dt.contrast(c["canvas"], bg) else c["canvas"]


def hairline(c: dict, k: float = 0.22) -> str:
    return f'stroke="{mix(c["canvas"], c["ink"], k)}" stroke-width="1"'


def nice_top(v: float) -> float:
    """The next 1/2/2.5/5 x 10^k at or above v: an axis top that reads as a round number."""
    if v <= 0:
        return 1
    p = 10 ** math.floor(math.log10(v))
    return next(s * p for s in (1, 2, 2.5, 5, 10) if s * p >= v)


def arrowhead(x: float, y: float, right: bool, color: str, size: float = 9) -> str:
    d = -size if right else size
    return f'<path d="M{x + d:.1f},{y - size * 0.7:.1f} L{x:.1f},{y:.1f} L{x + d:.1f},{y + size * 0.7:.1f}" fill="none" stroke="{color}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>'


def block_sequence(b: dict, cx: Ctx, y: float) -> Out:
    c, m = cx.c, cx.m
    ps, msgs = b["participants"], b["messages"]
    n = len(ps)
    col = (W - 2 * m) / n
    xs = {p["id"]: m + col * (i + 0.5) for i, p in enumerate(ps)}
    bw, bh, pitch = min(220, col - 28), 58, 64
    rad = min(cx.t["shape"]["radius"], 12)
    life_top, life_bot = y + bh, y + bh + 30 + len(msgs) * pitch
    head = []
    for p in ps:
        x = xs[p["id"]]
        head.append(
            f'<path d="M{x:.0f},{life_top:.0f} V{life_bot:.0f}" stroke="{c["line"]}" stroke-width="1.5" stroke-dasharray="3 7"/>'
        )
        head.append(
            f'<rect x="{x - bw / 2:.0f}" y="{y:.0f}" width="{bw:.0f}" height="{bh}" rx="{rad}" fill="{c["surface"]}" stroke="{c["ink"]}" stroke-width="1.5"/>'
        )
        head.append(cx.text(x, y + bh / 2 + 7, p["label"], 20, c["ink"], 700, "middle"))
    out = [cx.group(head, "group")]
    for i, ms in enumerate(msgs):
        my = life_top + 30 + i * pitch + 30
        a, z = xs[ms["from"]], xs[ms["to"]]
        right = z > a
        reply, acc = bool(ms.get("reply")), bool(ms.get("accent"))
        col_ = c["muted"] if reply else c["ink"]
        near = a + (16 if right else -16)
        span = col - 32  # the label stays inside the first gap, clear of every lifeline
        if text_w(ms["label"], 18, acc) > span:
            err(f"sequence message {ms['label']!r} does not fit between two lifelines — shorten it")
            return [], 0
        g = []
        if acc:
            tw = text_w(ms["label"], 18, True) + 20
            g.append(
                f'<rect x="{near - 10 if right else near - tw + 10:.0f}" y="{my - 36:.0f}" width="{tw:.0f}" height="28" rx="6" fill="{c["accent"]}" data-accent="1"/>'
            )
        g.append(
            f'<path d="M{a:.0f},{my:.0f} H{z + (-3 if right else 3):.0f}" stroke="{col_}" stroke-width="{2.6 if acc else 2}"'
            + (' stroke-dasharray="7 6"/>' if reply else ' data-draw="1"/>')
        )
        g.append(arrowhead(z + (-2 if right else 2), my, right, col_))
        g.append(f'<circle cx="{a:.0f}" cy="{my:.0f}" r="4" fill="{col_}"/>')
        g.append(
            cx.text(
                near,
                my - 16,
                ms["label"],
                18,
                c["accent-ink"] if acc else col_,
                700 if acc else 500,
                "start" if right else "end",
            )
        )
        out.append(cx.group(g, "edge"))
    return out, bh + 30 + len(msgs) * pitch + 10


def block_gantt(b: dict, cx: Ctx, y: float) -> Out:
    c, m = cx.c, cx.m
    scale, bars = b["scale"], b["bars"]
    n = len(scale)
    x0 = m + 270
    cw = (W - m - x0) / n
    pitch, top = 56, y + 44
    bot = top + len(bars) * pitch
    grid = [
        cx.text(x0 + cw * (i + 0.5), y + 18, s.upper(), 17, c["muted"], 600, "middle", True, 0.06)
        for i, s in enumerate(scale)
    ]
    grid += [
        f'<path d="M{x0 + cw * i:.0f},{top - 10:.0f} V{bot:.0f}" {hairline(c)}/>'
        for i in range(n + 1)
    ]
    grid.append(
        f'<path d="M{m:.0f},{top - 10:.0f} H{W - m:.0f}" stroke="{c["ink"]}" stroke-width="1.5"/>'
    )
    out = [cx.group(grid, "group")]
    for i, br in enumerate(bars):
        cy = top + i * pitch + pitch / 2 - 5
        acc = bool(br.get("accent"))
        bx, bw = x0 + cw * br["start"], cw * (br["end"] - br["start"])
        g = [
            cx.text(m, cy + 7, br["label"], 20, c["ink"], 700 if acc else 500),
            f'<rect x="{bx:.1f}" y="{cy - 15:.0f}" width="{bw:.1f}" height="30" rx="6" fill="{c["accent"] if acc else mix(c["canvas"], c["ink"], 0.72)}" data-grow="1"'
            + (' data-accent="1"/>' if acc else "/>"),
        ]
        if acc:
            g.append(
                f'<rect x="{bx:.1f}" y="{cy - 15:.0f}" width="{bw:.1f}" height="30" rx="6" fill="none" stroke="{c["ink"]}" stroke-width="1.5"/>'
            )
        out.append(cx.group(g))
    extra = 0
    ms = b.get("milestones", [])
    if ms:
        g = []
        for ml in ms:
            x = x0 + cw * ml["at"]
            g.append(
                f'<path d="M{x:.1f},{top - 10:.0f} V{bot + 8:.0f}" stroke="{c["ink"]}" stroke-width="1.5" stroke-dasharray="4 5"/>'
            )
            g.append(f'<path d="M{x:.1f},{bot + 8:.0f} l8,9 l-8,9 l-8,-9 Z" fill="{c["ink"]}"/>')
            half = text_w(ml["label"], 17, True) / 2
            g.append(
                cx.text(
                    min(max(x, x0 + half), W - m - half),
                    bot + 50,
                    ml["label"],
                    17,
                    c["ink"],
                    600,
                    "middle",
                )
            )
        out.append(cx.group(g, "note"))
        extra = 56
    return out, 44 + len(bars) * pitch + extra


def block_line(b: dict, cx: Ctx, y: float) -> Out:
    c, m = cx.c, cx.m
    xl, series, unit = b["x"], b["series"], b.get("unit", "")
    top = nice_top(max(v for s in series for v in s["values"]))
    x0, x1, ph = m + 76, W - m - 210, 340
    y0 = y + 16 + ph

    def px(i: int) -> float:
        return x0 + (x1 - x0) * i / (len(xl) - 1)

    def py(v: float) -> float:
        return y0 - ph * v / top

    grid = []
    for k in range(5):
        v = top * k / 4
        gy = py(v)
        grid.append(
            f'<path d="M{x0:.0f},{gy:.0f} H{x1:.0f}" '
            + (f'stroke="{c["ink"]}" stroke-width="1.5"/>' if k == 0 else f"{hairline(c)}/>")
        )
        grid.append(cx.text(x0 - 14, gy + 6, f"{v:g}{unit}", 17, c["muted"], 400, "end", True))
    step = max(1, math.ceil(len(xl) / 8))
    grid += [
        cx.text(px(i), y0 + 32, s, 17, c["muted"], 400, "middle", True)
        for i, s in enumerate(xl)
        if i % step == 0 or i == len(xl) - 1
    ]
    out = [cx.group(grid, "group")]
    main = next((i for i, s in enumerate(series) if s.get("accent")), 0)
    ends = []
    for i, s in enumerate(series):
        lead = i == main
        col = c["ink"] if lead else mix(c["canvas"], c["ink"], 0.55)
        pts = [(px(k), py(v)) for k, v in enumerate(s["values"])]
        d = "M" + " L".join(f"{a:.1f},{z:.1f}" for a, z in pts)
        g = [
            f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{4 if lead else 2.5}" stroke-linejoin="round" stroke-linecap="round" data-draw="1"'
            + ("/>" if lead or i < 2 else ' stroke-dasharray="2 7"/>')
        ]
        ex, ey = pts[-1]
        if lead:
            g.append(
                f'<circle cx="{ex:.1f}" cy="{ey:.1f}" r="9" fill="{c["accent"]}" stroke="{c["ink"]}" stroke-width="3" data-accent="1"/>'
            )
        else:
            g.append(f'<circle cx="{ex:.1f}" cy="{ey:.1f}" r="5" fill="{col}"/>')
        ends.append([ey, i, g, lead])
    ends.sort(key=lambda e: e[0])  # direct labels at the line ends, pushed apart so none collide
    for k in range(1, len(ends)):
        ends[k][0] = max(ends[k][0], ends[k - 1][0] + 50)
    for ly, i, g, lead in ends:
        s = series[i]
        g.append(
            cx.text(
                x1 + 24,
                ly + 2,
                f"{s['values'][-1]:g}{unit}",
                24 if lead else 20,
                c["ink"] if lead else c["muted"],
                700,
            )
        )
        g.append(cx.text(x1 + 24, ly + 24, s["label"], 17, c["muted"], 500))
        out.append(cx.group(g))
    return out, 16 + ph + 44


def lens(centres: list[tuple[float, float]], r: float, n: int = 60) -> str:
    """The region inside every circle, as polygon points (the region is convex: walk rays out
    from its centroid to the nearest circle edge)."""
    gx, gy = sum(p[0] for p in centres) / len(centres), sum(p[1] for p in centres) / len(centres)
    pts = []
    for k in range(n):
        ux, uy = math.cos(2 * math.pi * k / n), math.sin(2 * math.pi * k / n)
        t = min(
            -((gx - ox) * ux + (gy - oy) * uy)
            + math.sqrt(
                max(
                    0,
                    ((gx - ox) * ux + (gy - oy) * uy) ** 2
                    - ((gx - ox) ** 2 + (gy - oy) ** 2 - r * r),
                )
            )
            for ox, oy in centres
        )
        pts.append(f"{gx + ux * t:.1f},{gy + uy * t:.1f}")
    return " ".join(pts)


def block_venn(b: dict, cx: Ctx, y: float) -> Out:
    c, m = cx.c, cx.m
    sets = b["sets"]
    three = len(sets) == 3
    r = 168 if three else 180
    mx = W / 2
    if three:
        cy = y + r + 108
        cs = [(mx, cy - 98), (mx - 112, cy + 96), (mx + 112, cy + 96)]
        spots = [
            (mx + r + 34, cy - 150, "start"),
            (mx - 112 - r - 30, cy + 110, "end"),
            (mx + 112 + r + 30, cy + 110, "start"),
        ]
        h, ow = 2 * r + 210, 104
    else:
        cy = y + r + 8
        cs = [(mx - 104, cy), (mx + 104, cy)]
        spots = [(mx - 104 - r - 32, cy - 20, "end"), (mx + 104 + r + 32, cy - 20, "start")]
        h, ow = 2 * r + 16, 136
    out = []
    for (ox, oy), (lx, ly, anchor), st in zip(cs, spots, sets, strict=True):
        g = [
            f'<circle cx="{ox:.0f}" cy="{oy:.0f}" r="{r}" fill="{c["surface"]}" fill-opacity="0.55" stroke="{c["ink"]}" stroke-width="2"/>'
        ]
        g.append(cx.text(lx, ly, st["label"], 24, c["ink"], 700, anchor))
        room = (lx - m) if anchor == "end" else (W - m - lx)
        ls = wrap(st.get("detail", ""), 18, room, False, 3) if st.get("detail") else []
        if ls is None:
            err(f"venn set {st['label']!r}: detail does not fit beside the circle — shorten it")
            return [], 0
        g += [
            cx.text(lx, ly + 30 + k * 24, ln, 18, c["muted"], 400, anchor)
            for k, ln in enumerate(ls)
        ]
        out.append(cx.group(g))
    ls = wrap(b["overlap"], 18, ow, True, 3)
    if ls is None:
        err("venn overlap does not fit inside the intersection — keep it to a few short words")
        return [], 0
    gy = sum(p[1] for p in cs) / len(cs)
    # outlines again, over the translucent fills, so no boundary fades inside a neighbour
    g = [
        f'<circle cx="{ox:.0f}" cy="{oy:.0f}" r="{r}" fill="none" stroke="{c["ink"]}" stroke-width="2"/>'
        for ox, oy in cs
    ]
    g += [
        f'<polygon points="{lens(cs, r)}" fill="{c["accent"]}" stroke="{c["ink"]}" stroke-width="2" stroke-linejoin="round" data-accent="1"/>'
    ]
    g += [
        cx.text(mx, gy + 6 - (len(ls) - 1) * 11 + k * 22, ln, 18, c["accent-ink"], 700, "middle")
        for k, ln in enumerate(ls)
    ]
    out.append(cx.group(g))
    return out, h


def block_funnel(b: dict, cx: Ctx, y: float) -> Out:
    c, m = cx.c, cx.m
    items = b["items"]
    unit = b.get("unit", "")
    top = max(i["value"] for i in items) or 1
    x0, x1 = m + 300, W - m - 200
    mid, full = (x0 + x1) / 2, x1 - x0
    bh, gap = 64, 22
    out, prev = [], None
    for i, it in enumerate(items):
        by = y + i * (bh + gap)
        w = max(full * it["value"] / top, 4)
        acc = bool(it.get("accent"))
        fill = c["accent"] if acc else mix(c["canvas"], c["ink"], 0.78 - 0.1 * i)
        g = []
        if prev is not None:  # the taper between two stages shows what was lost
            g.append(
                f'<polygon points="{mid - prev / 2:.1f},{by - gap:.0f} {mid + prev / 2:.1f},{by - gap:.0f} {mid + w / 2:.1f},{by:.0f} {mid - w / 2:.1f},{by:.0f}" fill="{mix(c["canvas"], c["ink"], 0.1)}"/>'
            )
        g.append(
            f'<rect x="{mid - w / 2:.1f}" y="{by:.0f}" width="{w:.1f}" height="{bh}" fill="{fill}"'
            + (' data-accent="1"/>' if acc else "/>")
        )
        has_d = bool(it.get("detail"))
        g.append(cx.text(m, by + (28 if has_d else 40), it["label"], 22, c["ink"], 700))
        if has_d:
            p, _ = cx.para(m, by + 52, it["detail"], 17, c["muted"], 280, 1)
            g += p
        g.append(
            cx.text(
                x1 + 28,
                by + 43,
                it.get("display") or f"{it['value']:g}{unit}",
                30,
                c["ink"],
                700,
            )
        )
        out.append(cx.group(g))
        prev = w
    return out, len(items) * (bh + gap) - gap


def block_pyramid(b: dict, cx: Ctx, y: float) -> Out:
    c, m = cx.c, cx.m
    items = b["items"]
    n = len(items)
    sh, gap, base = 70, 6, 500
    ax = m + base / 2
    lx = m + base + 56
    out = []
    for i, it in enumerate(items):
        ty = y + i * (sh + gap)
        w0, w1 = base * i / n, base * (i + 1) / n
        acc = bool(it.get("accent"))
        fill = c["accent"] if acc else mix(c["canvas"], c["ink"], 0.82 - 0.62 * i / max(n - 1, 1))
        cy = ty + sh / 2
        g = [
            f'<polygon points="{ax - w0 / 2:.1f},{ty:.0f} {ax + w0 / 2:.1f},{ty:.0f} {ax + w1 / 2:.1f},{ty + sh:.0f} {ax - w1 / 2:.1f},{ty + sh:.0f}" fill="{fill}"'
            + (' data-accent="1"/>' if acc else "/>"),
            f'<path d="M{ax + (w0 + w1) / 4 + 10:.0f},{cy:.0f} H{lx - 14:.0f}" {hairline(c, 0.4)}/>',
            f'<circle cx="{lx - 14:.0f}" cy="{cy:.0f}" r="3.5" fill="{c["ink"]}"/>',
        ]
        has_d = bool(it.get("detail"))
        g.append(cx.text(lx, cy + (-3 if has_d else 8), it["label"], 22, c["ink"], 700))
        if has_d:
            p, _ = cx.para(lx, cy + 22, it["detail"], 18, c["muted"], W - m - lx, 1)
            g += p
        out.append(cx.group(g))
    return out, n * (sh + gap) - gap


def block_spans(b: dict, cx: Ctx, y: float) -> Out:
    c, m = cx.c, cx.m
    spans, unit = b["spans"], b.get("unit", "")
    end = max(s["start"] + s["duration"] for s in spans) or 1
    x0, x1 = m + 330, W - m - 120
    pitch, top = 48, y + 40
    bot = top + len(spans) * pitch

    def sx(v: float) -> float:
        return x0 + (x1 - x0) * v / end

    grid = [f'<path d="M{m:.0f},{top:.0f} H{W - m:.0f}" stroke="{c["ink"]}" stroke-width="1.5"/>']
    for v in (0, end / 2, end):
        grid.append(
            f'<path d="M{sx(v):.0f},{top:.0f} V{bot if v < end else top + 10:.0f}" {hairline(c)}/>'
        )
        grid.append(cx.text(sx(v), y + 20, f"{v:g}{unit}", 17, c["muted"], 400, "middle", True))
    out = [cx.group(grid, "group")]
    for i, s in enumerate(spans):
        cy = top + i * pitch + pitch / 2
        acc = bool(s.get("accent"))
        depth = min(int(s.get("depth", 0)), 3)
        bx, bw = sx(s["start"]), max(sx(s["start"] + s["duration"]) - sx(s["start"]), 3)
        g = [
            cx.text(
                m + depth * 22, cy + 7, s["label"], 19, c["ink"], 700 if acc or depth == 0 else 400
            ),
            f'<rect x="{bx:.1f}" y="{cy - 12:.0f}" width="{bw:.1f}" height="24" rx="3" fill="{c["accent"] if acc else mix(c["canvas"], c["ink"], 0.75 - 0.15 * depth)}" data-grow="1"'
            + (' data-accent="1"/>' if acc else "/>"),
            cx.text(
                bx + bw + 12,
                cy + 6,
                f"{s['duration']:g}{unit}",
                17,
                c["ink"],
                700 if acc else 500,
                mono=True,
            ),
        ]
        if acc:
            g.insert(
                2,
                f'<rect x="{bx:.1f}" y="{cy - 12:.0f}" width="{bw:.1f}" height="24" rx="3" fill="none" stroke="{c["ink"]}" stroke-width="1.5"/>',
            )
        out.append(cx.group(g))
    return out, 40 + len(spans) * pitch


def block_heatmap(b: dict, cx: Ctx, y: float) -> Out:
    c, m = cx.c, cx.m
    rows, cols, cells = b["rows"], b["columns"], b["cells"]
    x0 = m + 230
    gap = 4
    cw = (W - m - x0 - gap * (len(cols) - 1)) / len(cols)
    ch, top = 60, y + 40
    nums = [v for r in cells for v in r if isinstance(v, (int, float)) and not isinstance(v, bool)]
    hi = max(nums) if nums and max(nums) > 0 else 1
    unit = b.get("unit", "")
    out = [
        cx.group(
            [
                cx.text(x0 + j * (cw + gap) + cw / 2, y + 20, s, 17, c["ink"], 600, "middle")
                for j, s in enumerate(cols)
            ],
            "group",
        )
    ]
    for i, name in enumerate(rows):
        cy = top + i * (ch + gap)
        g = [cx.text(m, cy + ch / 2 + 7, name, 20, c["ink"], 500)]
        for j, v in enumerate(cells[i]):
            x = x0 + j * (cw + gap)
            cell: list[str] = []
            if isinstance(v, bool):  # yes/no: a filled cell with a dot, or an empty one
                bg = mix(c["canvas"], c["ink"], 0.82 if v else 0.07)
                cell.append(
                    f'<rect x="{x:.1f}" y="{cy:.0f}" width="{cw:.1f}" height="{ch}" fill="{bg}"/>'
                )
                if v:
                    cell.append(
                        f'<path d="M{x + cw / 2 - 9:.1f},{cy + ch / 2:.0f} l6,6 l12,-13" fill="none" stroke="{on(c, bg)}" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/>'
                    )
            else:  # a number: the tint is linear from zero to the largest value
                bg = mix(c["canvas"], c["ink"], 0.06 + 0.84 * v / hi)
                cell.append(
                    f'<rect x="{x:.1f}" y="{cy:.0f}" width="{cw:.1f}" height="{ch}" fill="{bg}"/>'
                )
                cell.append(
                    cx.text(
                        x + cw / 2, cy + ch / 2 + 7, f"{v:g}{unit}", 19, on(c, bg), 600, "middle"
                    )
                )
            g.append(f"<g>{''.join(cell)}</g>")
        out.append(cx.group(g, burst=True))  # animated, each row is swept left to right
    return out, 40 + len(rows) * (ch + gap) - gap


def block_kanban(b: dict, cx: Ctx, y: float) -> Out:
    c, m = cx.c, cx.m
    cols = b["columns"]
    gap = 24
    cw = (W - 2 * m - gap * (len(cols) - 1)) / len(cols)
    rad = min(cx.t["shape"]["radius"], 12)
    flat = dt.contrast(c["surface"], c["canvas"]) < 1.08
    out, hmax = [], 0.0
    for j, col in enumerate(cols):
        x = m + j * (cw + gap)
        g = [
            cx.text(x, y + 22, col["label"], 21, c["ink"], 700),
            cx.text(x + cw, y + 22, str(len(col["cards"])), 18, c["muted"], 600, "end", True),
            f'<path d="M{x:.0f},{y + 38:.0f} H{x + cw:.0f}" stroke="{c["ink"]}" stroke-width="1.5"/>',
        ]
        cy = y + 56
        for card in col["cards"]:
            acc = bool(card.get("accent"))
            ls = wrap(card["label"], 18, cw - 32, True, 2)
            if ls is None:
                err(f"kanban card {card['label']!r} does not fit two lines — shorten it")
                return [], 0
            h = 28 + len(ls) * 24 + (26 if card.get("tag") else 0) + 6
            ink, mut = (c["accent-ink"], c["accent-muted"]) if acc else (c["ink"], c["muted"])
            cd: list[str] = []
            cd.append(
                f'<rect x="{x:.0f}" y="{cy:.0f}" width="{cw:.0f}" height="{h}" rx="{rad}" fill="{c["accent"] if acc else c["surface"]}"'
                + (
                    ' data-accent="1"/>'
                    if acc
                    else (f' stroke="{c["border"]}" stroke-width="1"/>' if flat else "/>")
                )
            )
            cd += [cx.text(x + 16, cy + 32 + k * 24, ln, 18, ink, 600) for k, ln in enumerate(ls)]
            if card.get("tag"):
                cd.append(
                    cx.text(
                        x + 16,
                        cy + 32 + len(ls) * 24 + 2,
                        card["tag"].upper(),
                        15,
                        mut,
                        600,
                        mono=True,
                        track=0.06,
                    )
                )
            g.append(f"<g>{''.join(cd)}</g>")
            cy += h + 12
        hmax = max(hmax, cy - 12 - y)
        out.append(cx.group(g, burst=True))  # animated, a column fills card by card
    return out, hmax


def block_journey(b: dict, cx: Ctx, y: float) -> Out:
    c, m = cx.c, cx.m
    stages = b["stages"]
    n = len(stages)
    cw = (W - 2 * m) / n
    ph, top = 200, y + 34
    lo, hi = b.get("scale", ["Low", "High"])

    def pt(i: int) -> tuple[float, float]:
        return m + cw * (i + 0.5), top + ph - ph * (stages[i]["mood"] - 1) / 4

    grid = [
        f'<path d="M{m:.0f},{top + ph * k / 4:.0f} H{W - m:.0f}" {hairline(c, 0.14 if k not in (0, 4) else 0.3)}/>'
        for k in range(5)
    ]
    grid += [
        cx.text(m, top - 12, hi.upper(), 16, c["muted"], 600, mono=True, track=0.06),
        cx.text(m, top + ph + 26, lo.upper(), 16, c["muted"], 600, mono=True, track=0.06),
    ]
    out = [cx.group(grid, "group")]
    pts = [pt(i) for i in range(n)]
    d = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
    for (ax_, ay), (bx_, by_) in itertools.pairwise(
        pts
    ):  # an S-curve between neighbours: level at every stop
        mx_ = (ax_ + bx_) / 2
        d += f" C{mx_:.1f},{ay:.1f} {mx_:.1f},{by_:.1f} {bx_:.1f},{by_:.1f}"
    out.append(
        cx.group(
            [
                f'<path d="{d}" fill="none" stroke="{c["ink"]}" stroke-width="3.5" stroke-linecap="round" data-draw="1"/>'
            ],
            "edge",
        )
    )
    cx.step -= 1
    base = top + ph + 72
    hmax = 0.0
    for i, st in enumerate(stages):
        x, py = pts[i]
        acc = bool(st.get("accent"))
        g = [
            f'<circle cx="{x:.1f}" cy="{py:.1f}" r="17" fill="{c["accent"] if acc else c["canvas"]}" stroke="{c["ink"]}" stroke-width="3"'
            + (' data-accent="1"/>' if acc else "/>"),
            cx.text(
                x,
                py + 6,
                f"{st['mood']:g}",
                17,
                c["accent-ink"] if acc else c["ink"],
                700,
                "middle",
                True,
            ),
            cx.text(x, base, st["label"], 21, c["ink"], 700, "middle"),
        ]
        ls = wrap(st.get("detail", ""), 17, cw - 24, False, 3) if st.get("detail") else []
        if ls is None:
            err(f"journey stage {st['label']!r}: detail does not fit three lines — shorten it")
            return [], 0
        g += [
            cx.text(x, base + 28 + k * 23, ln, 17, c["muted"], 400, "middle")
            for k, ln in enumerate(ls)
        ]
        hmax = max(hmax, len(ls) * 23)
        out.append(cx.group(g))
    return out, 34 + ph + 72 + 12 + hmax


def block_state(b: dict, cx: Ctx, y: float) -> Out:
    """States on one line; a transition to the next state is a straight arrow, a jump forward
    arcs above the line, a way back arcs below it, and a retry loops on its own state."""
    c, m = cx.c, cx.m
    states, trans = b["states"], b["transitions"]
    n = len(states)
    col = (W - 2 * m - 30) / n
    idx = {s["id"]: i for i, s in enumerate(states)}
    xs = [m + 30 + col * (i + 0.5) for i in range(n)]
    pw, ph = col - 76, 58
    spans = [(idx[t["to"]] - idx[t["from"]], t) for t in trans]
    up = max((d for d, _ in spans if d > 1), default=0)
    down = max((-d for d, _ in spans if d < 0), default=0)
    lift = lambda k: 34 + 40 * k  # noqa: E731 - arc height for a span of k states
    # a retry loop hangs under its state, or above it when a way back already uses that side
    busy_below = {i_ for d, t in spans if d < 0 for i_ in (idx[t["from"]], idx[t["to"]])}
    busy_above = {i_ for d, t in spans if d > 1 for i_ in (idx[t["from"]], idx[t["to"]])}
    loops = {
        idx[t["from"]]: (idx[t["from"]] in busy_below) for d, t in spans if d == 0
    }  # state -> above?
    for i_, above_ in loops.items():
        if above_ and i_ in busy_above:
            err(
                f"state {states[i_]['label']!r} has a retry loop and arcs on both sides — drop one of them"
            )
            return [], 0
    loop_up = 68 if any(loops.values()) else 0
    loop_down = 72 if any(not v for v in loops.values()) else 0
    mid = y + max(lift(up) + 30 if up else 44, loop_up) + ph / 2
    out = []
    for i, s in enumerate(states):
        acc = bool(s.get("accent"))
        x = xs[i]
        g = [
            f'<rect x="{x - pw / 2:.0f}" y="{mid - ph / 2:.0f}" width="{pw:.0f}" height="{ph}" rx="{ph / 2}" fill="{c["accent"] if acc else c["surface"]}" stroke="{c["ink"]}" stroke-width="{2 if not s.get("terminal") else 1.5}"'
            + (' data-accent="1"/>' if acc else "/>")
        ]
        if s.get("terminal"):  # an end state wears a second ring
            g.append(
                f'<rect x="{x - pw / 2 - 6:.0f}" y="{mid - ph / 2 - 6:.0f}" width="{pw + 12:.0f}" height="{ph + 12}" rx="{ph / 2 + 6}" fill="none" stroke="{c["ink"]}" stroke-width="1.5"/>'
            )
        g.append(
            cx.text(x, mid + 7, s["label"], 19, c["accent-ink"] if acc else c["ink"], 700, "middle")
        )
        if i == 0:
            g.append(f'<circle cx="{m + 8:.0f}" cy="{mid:.0f}" r="8" fill="{c["ink"]}"/>')
            g.append(
                f'<path d="M{m + 16:.0f},{mid:.0f} H{x - pw / 2 - 6:.0f}" stroke="{c["ink"]}" stroke-width="2"/>'
            )
            g.append(arrowhead(x - pw / 2 - 4, mid, True, c["ink"]))
        out.append(cx.group(g))
    for d, t in spans:
        a, z = xs[idx[t["from"]]], xs[idx[t["to"]]]
        lab = t.get("label", "")
        g = []
        if d == 0:  # a retry: the state loops back onto itself
            above = loops[idx[t["from"]]]
            sgn = -1 if above else 1
            ring = 8 if states[idx[t["from"]]].get("terminal") else 2
            y0_ = mid + sgn * (ph / 2 + ring)
            g.append(
                f'<path d="M{a - 18:.0f},{y0_:.0f} C{a - 50:.0f},{y0_ + sgn * 50:.0f} {a + 50:.0f},{y0_ + sgn * 50:.0f} {a + 18:.0f},{y0_ + sgn * 5:.0f}" fill="none" stroke="{c["ink"]}" stroke-width="2" data-draw="1"/>'
            )
            g.append(
                f'<path d="M{a + 27:.0f},{y0_ + sgn * 11:.0f} L{a + 18:.0f},{y0_ + sgn * 4:.0f} L{a + 17:.0f},{y0_ + sgn * 15:.0f}" fill="none" stroke="{c["ink"]}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>'
            )
            lx, ly = a, y0_ + sgn * 52 + (0 if above else 12)
        elif d == 1:
            g.append(
                f'<path d="M{a + pw / 2:.0f},{mid:.0f} H{z - pw / 2 - 6:.0f}" stroke="{c["ink"]}" stroke-width="2" data-draw="1"/>'
            )
            g.append(arrowhead(z - pw / 2 - 4, mid, True, c["ink"]))
            lx, ly = (a + z) / 2, mid - ph / 2 - 12
        else:
            above = d > 1
            sgn = -1 if above else 1
            ya = mid + sgn * (ph / 2 + (8 if states[idx[t["from"]]].get("terminal") else 2))
            yz = mid + sgn * (ph / 2 + (12 if states[idx[t["to"]]].get("terminal") else 6))
            h_ = lift(abs(d)) * 4 / 3  # control height so the curve's apex sits at lift(k)
            ax_, zx_ = a + (16 if above else -16), z + (-16 if above else 16)
            g.append(
                f'<path d="M{ax_:.0f},{ya:.0f} C{ax_:.0f},{ya + sgn * h_:.0f} {zx_:.0f},{yz + sgn * h_:.0f} {zx_:.0f},{yz:.0f}" fill="none" stroke="{c["muted"] if not above else c["ink"]}" stroke-width="2"'
                + (' data-draw="1"/>' if above else ' stroke-dasharray="6 6"/>')
            )
            col_ = c["ink"] if above else c["muted"]
            g.append(
                f'<path d="M{zx_ - 7:.0f},{yz + sgn * 9:.0f} L{zx_:.0f},{yz:.0f} L{zx_ + 7:.0f},{yz + sgn * 9:.0f}" fill="none" stroke="{col_}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>'
            )
            lx, ly = (
                (ax_ + zx_) / 2,
                mid + sgn * (ph / 2 + lift(abs(d)) + 4) + (-8 if above else 22),
            )
        if lab:
            g.append(cx.text(lx, ly, lab, 16, c["ink"] if d >= 0 else c["muted"], 500, "middle"))
        out.append(cx.group(g, "edge"))
    return out, (mid - y) + ph / 2 + max(lift(down) + 34 if down else 16, loop_down)


def block_mindmap(b: dict, cx: Ctx, y: float) -> Out:
    c = cx.c
    br = b["branches"]
    half = -(-len(br) // 2)
    sides = (br[:half], br[half:])  # right side first, then left
    need = lambda side: sum(max(1, len(x.get("leaves", []))) * 30 + 34 for x in side)  # noqa: E731
    h = max(max(need(s) for s in sides), 120)
    mx, my = W / 2, y + h / 2
    cw = max(170, text_w(b["center"], 22, True) + 48)
    bw, bh = 170, 46
    rad = min(cx.t["shape"]["radius"], 12)
    out = []
    for k, side in enumerate(sides):
        sgn = 1 if k == 0 else -1
        cy = y + (h - need(side)) / 2
        for x in side:
            leaves = x.get("leaves", [])
            slot = max(1, len(leaves)) * 30 + 34
            by = cy + slot / 2
            bx = mx + sgn * (cw / 2 + 56 + bw / 2)
            acc = bool(x.get("accent"))
            g = [
                f'<path d="M{mx + sgn * cw / 2:.0f},{my:.0f} C{mx + sgn * (cw / 2 + 44):.0f},{my:.0f} {bx - sgn * (bw / 2 + 44):.0f},{by:.0f} {bx - sgn * bw / 2:.0f},{by:.0f}" fill="none" stroke="{c["ink"]}" stroke-width="2" data-draw="1"/>',
                f'<rect x="{bx - bw / 2:.0f}" y="{by - bh / 2:.0f}" width="{bw}" height="{bh}" rx="{rad}" fill="{c["accent"] if acc else c["surface"]}" stroke="{c["ink"]}" stroke-width="1.5"'
                + (' data-accent="1"/>' if acc else "/>"),
                cx.text(
                    bx, by + 6, x["label"], 18, c["accent-ink"] if acc else c["ink"], 700, "middle"
                ),
            ]
            if any(text_w(v, 17) > (W - cx.m) - (mx + cw / 2 + 56 + bw + 38) for v in leaves):
                err(
                    f"mindmap branch {x['label']!r}: a leaf runs off the canvas — shorten the leaves or the centre"
                )
                return [], 0
            for j, leaf in enumerate(leaves):
                ly = by + (j - (len(leaves) - 1) / 2) * 30
                ex = bx + sgn * (bw / 2 + 34)
                g.append(
                    f'<path d="M{bx + sgn * bw / 2:.0f},{by:.0f} C{bx + sgn * (bw / 2 + 24):.0f},{by:.0f} {ex - sgn * 24:.0f},{ly:.0f} {ex - sgn * 4:.0f},{ly:.0f}" fill="none" {hairline(c, 0.45)}/>'
                )
                g.append(
                    cx.text(
                        ex + sgn * 4,
                        ly + 6,
                        leaf,
                        17,
                        c["muted"],
                        400,
                        "start" if sgn == 1 else "end",
                    )
                )
            out.append(cx.group(g))
            cy += slot
    out.insert(
        0,
        cx.group(
            [
                f'<rect x="{mx - cw / 2:.0f}" y="{my - 34:.0f}" width="{cw:.0f}" height="68" rx="34" fill="{c["ink"]}"/>',
                cx.text(mx, my + 8, b["center"], 22, c["canvas"], 700, "middle"),
            ]
        ),
    )
    return out, h


def block_bridge(b: dict, cx: Ctx, y: float) -> Out:
    """A running total: where it starts, each step up or down, where it ends."""
    c, m = cx.c, cx.m
    unit = b.get("unit", "")
    steps = b["steps"]
    cols = [
        ("start", b["start"]["label"], b["start"]["value"]),
        *(("step", s["label"], s["delta"]) for s in steps),
        ("end", b["end"]["label"], b["end"]["value"]),
    ]
    run, levels = b["start"]["value"], []
    for kind, _, v in cols:
        lo, hi = (0, v) if kind != "step" else (min(run, run + v), max(run, run + v))
        if kind == "step":
            run += v
        levels.append((lo, hi, run if kind == "step" else v))
    top = max(hi for _, hi, _ in levels) or 1  # zero-based, the tallest column fills the plot
    ph, y0 = 300, y + 44 + 300
    cw = (W - 2 * m) / len(cols)
    bw = min(120, cw - 36)
    py = lambda v: y0 - ph * v / top  # noqa: E731
    out = [
        cx.group(
            [f'<path d="M{m:.0f},{y0:.0f} H{W - m:.0f}" stroke="{c["ink"]}" stroke-width="1.5"/>'],
            "group",
        )
    ]
    hmax = 0.0
    for i, ((kind, label, v), (lo, hi, after)) in enumerate(zip(cols, levels, strict=True)):
        x = m + cw * i + (cw - bw) / 2
        acc = kind == "step" and bool(steps[i - 1].get("accent"))
        fill = (
            c["accent"]
            if acc
            else (
                mix(c["canvas"], c["ink"], 0.8)
                if kind != "step"
                else mix(c["canvas"], c["ink"], 0.5 if v >= 0 else 0.22)
            )
        )
        g = [
            f'<rect x="{x:.0f}" y="{py(hi):.1f}" width="{bw:.0f}" height="{max(py(lo) - py(hi), 2):.1f}" fill="{fill}" data-grow="up"'
            + (' data-accent="1"/>' if acc else "/>")
        ]
        if kind == "step" and v < 0:
            g.append(
                f'<rect x="{x:.0f}" y="{py(hi):.1f}" width="{bw:.0f}" height="{max(py(lo) - py(hi), 2):.1f}" fill="none" stroke="{c["ink"]}" stroke-width="1.5" stroke-dasharray="5 4"/>'
            )
        if i < len(cols) - 1:  # carry the running level to the next column
            g.append(f'<path d="M{x + bw:.0f},{py(after):.1f} H{x + cw:.0f}" {hairline(c, 0.5)}/>')
        shown = f"{v:+g}{unit}" if kind == "step" else f"{v:g}{unit}"
        g.append(cx.text(x + bw / 2, py(hi) - 12, shown, 20, c["ink"], 700, "middle"))
        ls = wrap(label, 16, cw - 12, kind != "step", 2)
        if ls is None:
            err(f"bridge label {label!r} does not fit two lines — shorten it")
            return [], 0
        g += [
            cx.text(
                x + bw / 2,
                y0 + 28 + k * 21,
                ln,
                16,
                c["ink"] if kind != "step" else c["muted"],
                700 if kind != "step" else 400,
                "middle",
            )
            for k, ln in enumerate(ls)
        ]
        hmax = max(hmax, len(ls) * 21)
        out.append(cx.group(g))
    return out, 44 + ph + 16 + hmax


def block_delta(b: dict, cx: Ctx, y: float) -> Out:
    """What changed between two versions of a system: kept, changed, removed, added — row by row."""
    c, m = cx.c, cx.m
    items = b["items"]
    names = b.get("labels", ["Before", "After"])
    gap = 120
    cw = (W - 2 * m - gap) / 2
    rh, bh = 76, 56
    rad = min(cx.t["shape"]["radius"], 12)
    xl, xr = m, m + cw + gap
    out = [
        cx.group(
            [
                cx.text(xl, y + 18, names[0].upper(), 18, c["muted"], 600, mono=True, track=0.08),
                cx.text(xr, y + 18, names[1].upper(), 18, c["muted"], 600, mono=True, track=0.08),
                f'<path d="M{xl:.0f},{y + 34:.0f} H{xl + cw:.0f} M{xr:.0f},{y + 34:.0f} H{xr + cw:.0f}" stroke="{c["ink"]}" stroke-width="1.5"/>',
            ],
            "group",
        )
    ]

    def box(
        g: list, cy: float, x: float, ghost: bool, lit: bool, label: str, tag: str = ""
    ) -> None:
        ink = c["accent-ink"] if lit else (c["muted"] if ghost else c["ink"])
        g.append(
            f'<rect x="{x:.0f}" y="{cy - bh / 2:.0f}" width="{cw:.0f}" height="{bh}" rx="{rad}" fill="{c["accent"] if lit else (c["canvas"] if ghost else c["surface"])}" stroke="{c["line"] if ghost else c["ink"]}" stroke-width="1.5"'
            + (' stroke-dasharray="6 5"/>' if ghost else (' data-accent="1"/>' if lit else "/>"))
        )
        g.append(cx.text(x + 22, cy + 7, label, 19, ink, 400 if ghost else 600))
        if tag:
            g.append(cx.text(x + cw - 20, cy + 6, tag.upper(), 16, ink, 600, "end", True, 0.06))

    for i, it in enumerate(items):
        st = it["status"]
        cy = y + 54 + i * rh + bh / 2
        acc = bool(it.get("accent"))
        g = []

        if st != "added":
            box(
                g, cy, xl, st == "removed", False, it["label"], "removed" if st == "removed" else ""
            )
        if st != "removed":
            box(
                g,
                cy,
                xr,
                False,
                acc,
                it.get("to", it["label"]),
                {"added": "new", "changed": "changed"}.get(st, ""),
            )
        if st in ("kept", "changed"):
            g.append(
                f'<path d="M{xl + cw + 14:.0f},{cy:.0f} H{xr - 18:.0f}" stroke="{c["ink"] if st == "changed" else c["line"]}" stroke-width="2"/>'
            )
            g.append(arrowhead(xr - 14, cy, True, c["ink"] if st == "changed" else c["line"]))
        out.append(cx.group(g))
    return out, 54 + len(items) * rh - (rh - bh)


RENDER = {
    "sequence": block_sequence,
    "gantt": block_gantt,
    "line": block_line,
    "venn": block_venn,
    "funnel": block_funnel,
    "pyramid": block_pyramid,
    "spans": block_spans,
    "heatmap": block_heatmap,
    "kanban": block_kanban,
    "journey": block_journey,
    "state": block_state,
    "mindmap": block_mindmap,
    "bridge": block_bridge,
    "delta": block_delta,
}


def s_(v, lim: int) -> bool:
    return isinstance(v, str) and bool(v.strip()) and len(v) <= lim


def num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v >= 0


def items_ok(v, lo: int, hi: int, test) -> bool:
    return (
        isinstance(v, list)
        and lo <= len(v) <= hi
        and all(isinstance(i, dict) and test(i) for i in v)
    )


def check(b: dict, where: str) -> None:
    k = b["kind"]
    if k == "sequence":
        ps = b.get("participants")
        if not items_ok(ps, 2, 5, lambda p: s_(p.get("id"), 20) and s_(p.get("label"), 16)):
            err(f"{where}: sequence needs 2-5 participants of {{id, label <= 16}}")
            return
        ids = {p["id"] for p in ps}
        if not items_ok(
            b.get("messages"),
            2,
            10,
            lambda x: (
                x.get("from") in ids
                and x.get("to") in ids
                and x["from"] != x["to"]
                and s_(x.get("label"), 28)
            ),
        ):
            err(
                f"{where}: sequence needs 2-10 messages of {{from, to (two different participant ids), label <= 28, reply?, accent?}}"
            )
    elif k == "gantt":
        sc = b.get("scale")
        if not (isinstance(sc, list) and 2 <= len(sc) <= 12 and all(s_(x, 8) for x in sc)):
            err(
                f"{where}: gantt needs scale — 2-12 column names (<= 8 chars), e.g. quarters or sprints"
            )
            return
        if not items_ok(
            b.get("bars"),
            2,
            9,
            lambda x: (
                s_(x.get("label"), 22)
                and num(x.get("start"))
                and num(x.get("end"))
                and x["start"] < x["end"] <= len(sc)
            ),
        ):
            err(
                f"{where}: gantt needs 2-9 bars of {{label <= 22, start < end, in scale columns 0..{len(sc)}}}"
            )
        if not items_ok(
            b.get("milestones", []),
            0,
            3,
            lambda x: s_(x.get("label"), 18) and num(x.get("at")) and x["at"] <= len(sc),
        ):
            err(f"{where}: milestones are at most 3 of {{label <= 18, at: 0..{len(sc)}}}")
    elif k == "line":
        xl = b.get("x")
        if not (isinstance(xl, list) and 2 <= len(xl) <= 24 and all(s_(x, 8) for x in xl)):
            err(f"{where}: line needs x — 2-24 labels (<= 8 chars), in order")
            return
        if not items_ok(
            b.get("series"),
            1,
            3,
            lambda x: (
                s_(x.get("label"), 16)
                and isinstance(x.get("values"), list)
                and len(x["values"]) == len(xl)
                and all(num(v) for v in x["values"])
            ),
        ):
            err(
                f"{where}: line needs 1-3 series of {{label <= 16, values: one number >= 0 per x label}}"
            )
        if len(str(b.get("unit", ""))) > 4:
            err(f"{where}: unit is over 4 chars")
    elif k == "venn":
        if not items_ok(
            b.get("sets"),
            2,
            3,
            lambda x: s_(x.get("label"), 16) and len(str(x.get("detail", ""))) <= 60,
        ):
            err(f"{where}: venn needs 2-3 sets of {{label <= 16, detail? <= 60}}")
        if not s_(b.get("overlap"), 28):
            err(f"{where}: venn needs overlap — what the sets share (<= 28 chars)")
    elif k in ("funnel", "pyramid"):
        want_value = k == "funnel"
        if not items_ok(
            b.get("items"),
            2,
            6,
            lambda x: (
                s_(x.get("label"), 22)
                and len(str(x.get("detail", ""))) <= 48
                and (not want_value or num(x.get("value")))
            ),
        ):
            err(
                f"{where}: {k} needs 2-6 items of {{label <= 22, {'value >= 0, ' if want_value else ''}detail? <= 48}}"
            )
        elif want_value and any(a["value"] < z["value"] for a, z in itertools.pairwise(b["items"])):
            err(
                f"{where}: funnel values must not grow from one stage to the next — order them from widest to narrowest"
            )
    elif k == "spans":
        if not items_ok(
            b.get("spans"),
            2,
            10,
            lambda x: (
                s_(x.get("label"), 24)
                and num(x.get("start"))
                and num(x.get("duration"))
                and x.get("depth", 0) in (0, 1, 2, 3)
            ),
        ):
            err(
                f"{where}: spans needs 2-10 spans of {{label <= 24, start >= 0, duration >= 0, depth? 0-3}}"
            )
        if len(str(b.get("unit", ""))) > 4:
            err(f"{where}: unit is over 4 chars")
    elif k == "heatmap":
        rows, cols, cells = b.get("rows"), b.get("columns"), b.get("cells")
        if not (
            isinstance(rows, list)
            and 2 <= len(rows) <= 8
            and all(s_(x, 18) for x in rows)
            and isinstance(cols, list)
            and 2 <= len(cols) <= 8
            and all(s_(x, 12) for x in cols)
        ):
            err(f"{where}: heatmap needs 2-8 rows (<= 18 chars) and 2-8 columns (<= 12 chars)")
        elif not (
            isinstance(cells, list)
            and len(cells) == len(rows)
            and all(
                isinstance(r, list)
                and len(r) == len(cols)
                and all(isinstance(v, bool) or num(v) for v in r)
                for r in cells
            )
        ):
            err(
                f"{where}: heatmap cells must be one row per row name, one value per column — numbers >= 0 or true/false"
            )
    elif k == "kanban":
        if not items_ok(
            b.get("columns"),
            2,
            5,
            lambda x: (
                s_(x.get("label"), 16)
                and items_ok(
                    x.get("cards"),
                    1,
                    5,
                    lambda cd: s_(cd.get("label"), 40) and len(str(cd.get("tag", ""))) <= 14,
                )
            ),
        ):
            err(
                f"{where}: kanban needs 2-5 columns of {{label <= 16, cards: 1-5 of {{label <= 40, tag? <= 14, accent?}}}}"
            )
        elif sum(bool(cd.get("accent")) for col in b["columns"] for cd in col["cards"]) > 1:
            err(f"{where}: at most one card may be the accent")
    elif k == "journey":
        if not items_ok(
            b.get("stages"),
            3,
            7,
            lambda x: (
                s_(x.get("label"), 16)
                and len(str(x.get("detail", ""))) <= 70
                and num(x.get("mood"))
                and 1 <= x["mood"] <= 5
            ),
        ):
            err(f"{where}: journey needs 3-7 stages of {{label <= 16, mood: 1-5, detail? <= 70}}")
        sc = b.get("scale", ["Low", "High"])
        if not (isinstance(sc, list) and len(sc) == 2 and all(s_(x, 14) for x in sc)):
            err(f"{where}: scale is [low, high] — two names of at most 14 chars")

    elif k == "state":
        sts = b.get("states")
        if not items_ok(sts, 2, 7, lambda x: s_(x.get("id"), 20) and s_(x.get("label"), 12)):
            err(
                f"{where}: state needs 2-7 states of {{id, label <= 12, terminal?, accent?}}, in their main order"
            )
            return
        ids = [x["id"] for x in sts]
        if not items_ok(
            b.get("transitions"),
            1,
            10,
            lambda x: (
                x.get("from") in ids and x.get("to") in ids and len(str(x.get("label", ""))) <= 18
            ),
        ):
            err(
                f"{where}: state needs 1-10 transitions of {{from, to (state ids; the same id twice is a retry loop), label? <= 18}}"
            )
        elif len({(x["from"], x["to"]) for x in b["transitions"]}) < len(b["transitions"]):
            err(f"{where}: two transitions join the same pair of states — merge their labels")
    elif k == "mindmap":
        if not s_(b.get("center"), 22):
            err(f"{where}: mindmap needs center (<= 22 chars)")
        if not items_ok(
            b.get("branches"),
            3,
            8,
            lambda x: (
                s_(x.get("label"), 16)
                and isinstance(x.get("leaves", []), list)
                and len(x.get("leaves", [])) <= 4
                and all(s_(v, 16) for v in x.get("leaves", []))
            ),
        ):
            err(
                f"{where}: mindmap needs 3-8 branches of {{label <= 16, leaves?: up to 4 strings <= 16, accent?}}"
            )
    elif k == "bridge":
        st, en, steps = b.get("start"), b.get("end"), b.get("steps")
        ok_end = lambda x: isinstance(x, dict) and s_(x.get("label"), 18) and num(x.get("value"))  # noqa: E731
        if not (ok_end(st) and ok_end(en)):
            err(f"{where}: bridge needs start and end of {{label <= 18, value >= 0}}")
        elif not items_ok(
            steps,
            1,
            7,
            lambda x: (
                s_(x.get("label"), 22)
                and isinstance(x.get("delta"), (int, float))
                and not isinstance(x.get("delta"), bool)
            ),
        ):
            err(f"{where}: bridge needs 1-7 steps of {{label <= 22, delta (signed), accent?}}")
        else:
            run = st["value"]
            for x in steps:
                run += x["delta"]
                if run < 0:
                    err(f"{where}: the running total drops below zero at {x['label']!r}")
            if abs(run - en["value"]) > 1e-6:
                err(
                    f"{where}: start plus the steps is {run:g}, not the stated end {en['value']:g} — fix the numbers, nothing is rescaled"
                )
    elif k == "delta":
        if not items_ok(
            b.get("items"),
            2,
            8,
            lambda x: (
                s_(x.get("label"), 28)
                and x.get("status") in ("kept", "changed", "removed", "added")
                and len(str(x.get("to", ""))) <= 28
            ),
        ):
            err(
                f"{where}: delta needs 2-8 items of {{label <= 28, status: kept | changed | removed | added, to? (the new name when changed), accent?}}"
            )
        lb = b.get("labels", ["Before", "After"])
        if not (isinstance(lb, list) and len(lb) == 2 and all(s_(x, 22) for x in lb)):
            err(f"{where}: labels is [before, after] — two names of at most 22 chars")


SRC = "Illustrative numbers"
SAMPLES = {
    "sequence": {
        "title": "A persisted query is checked at the gateway before any subgraph runs",
        "kind": "sequence",
        "participants": [
            {"id": "app", "label": "App"},
            {"id": "gw", "label": "Gateway"},
            {"id": "reg", "label": "Registry"},
            {"id": "sub", "label": "Subgraphs"},
        ],
        "messages": [
            {"from": "app", "to": "gw", "label": "query id + variables"},
            {"from": "gw", "to": "reg", "label": "look up the operation", "accent": True},
            {"from": "reg", "to": "gw", "label": "known query plan", "reply": True},
            {"from": "gw", "to": "sub", "label": "fetch in parallel"},
            {"from": "sub", "to": "gw", "label": "entities", "reply": True},
            {"from": "gw", "to": "app", "label": "one JSON response", "reply": True},
        ],
    },
    "gantt": {
        "title": "The gateway migration finishes in the fourth quarter",
        "kind": "gantt",
        "scale": ["Q1", "Q2", "Q3", "Q4"],
        "bars": [
            {"label": "Schema registry", "start": 0, "end": 1},
            {"label": "Products subgraph", "start": 0.5, "end": 2},
            {"label": "Persisted queries", "start": 1.5, "end": 3, "accent": True},
            {"label": "Orders subgraph", "start": 2, "end": 3.5},
            {"label": "Retire REST v1", "start": 3, "end": 4},
        ],
        "milestones": [{"label": "Mobile on GraphQL", "at": 3}],
    },
    "line": {
        "title": "GraphQL traffic passed REST in the fourth month",
        "kind": "line",
        "unit": "k",
        "x": ["Jan", "Feb", "Mar", "Apr", "May", "Jun"],
        "series": [
            {"label": "GraphQL req/min", "values": [0.4, 1.1, 2.3, 3.9, 5.2, 6.8], "accent": True},
            {"label": "REST req/min", "values": [6.1, 5.6, 4.4, 3.2, 2.1, 1.2]},
        ],
        "source": SRC,
    },
    "venn": {
        "title": "A good schema sits where three needs overlap",
        "kind": "venn",
        "sets": [
            {"label": "Client needs", "detail": "what each screen has to show"},
            {"label": "Domain model", "detail": "how the business names things"},
            {"label": "Team ownership", "detail": "who can change it safely"},
        ],
        "overlap": "The schema",
    },
    "funnel": {
        "title": "Most schema proposals never reach production",
        "kind": "funnel",
        "items": [
            {"label": "Proposed", "detail": "RFCs opened", "value": 120},
            {"label": "Composed", "detail": "passed the registry check", "value": 84},
            {"label": "Shipped", "detail": "behind a flag", "value": 51, "accent": True},
            {"label": "Adopted", "detail": "used by two or more clients", "value": 23},
        ],
        "source": SRC,
    },
    "pyramid": {
        "title": "Schema design matters more than any tuning below it",
        "kind": "pyramid",
        "items": [
            {"label": "Schema design", "detail": "the contract clients build on", "accent": True},
            {"label": "Query planning", "detail": "what runs, and in which order"},
            {"label": "Batching and caching", "detail": "fewer calls for the same answer"},
            {"label": "Infrastructure", "detail": "capacity under everything else"},
        ],
    },
    "spans": {
        "title": "Most of a 180 ms query is spent in one subgraph",
        "kind": "spans",
        "unit": " ms",
        "spans": [
            {"label": "POST /graphql", "start": 0, "duration": 180},
            {"label": "Parse and plan", "start": 2, "duration": 14, "depth": 1},
            {
                "label": "Products subgraph",
                "start": 18,
                "duration": 126,
                "depth": 1,
                "accent": True,
            },
            {"label": "Postgres", "start": 26, "duration": 88, "depth": 2},
            {"label": "Reviews subgraph", "start": 18, "duration": 52, "depth": 1},
            {"label": "Merge response", "start": 146, "duration": 30, "depth": 1},
        ],
        "source": SRC,
    },
    "heatmap": {
        "title": "Only the gateway role can publish a schema",
        "kind": "heatmap",
        "columns": ["Read", "Propose", "Publish", "Retire"],
        "rows": ["Client developer", "Subgraph owner", "Platform team", "Gateway (CI)"],
        "cells": [
            [True, True, False, False],
            [True, True, False, False],
            [True, True, False, True],
            [True, False, True, True],
        ],
    },
    "kanban": {
        "title": "Three schema changes are waiting on one review",
        "kind": "kanban",
        "columns": [
            {
                "label": "Proposed",
                "cards": [
                    {"label": "Add order.eta", "tag": "orders"},
                    {"label": "Deprecate product.sku", "tag": "products"},
                ],
            },
            {
                "label": "In review",
                "cards": [
                    {"label": "Split user.address", "tag": "accounts", "accent": True},
                    {"label": "Paginate reviews", "tag": "reviews"},
                    {"label": "Add search facets", "tag": "search"},
                ],
            },
            {"label": "Behind a flag", "cards": [{"label": "Cart totals in cents", "tag": "cart"}]},
            {
                "label": "Shipped",
                "cards": [
                    {"label": "Persisted queries only", "tag": "gateway"},
                    {"label": "Product images v2", "tag": "products"},
                ],
            },
        ],
    },
    "journey": {
        "title": "A developer's first week with the gateway dips at the first schema error",
        "kind": "journey",
        "scale": ["Frustrated", "Delighted"],
        "stages": [
            {"label": "Discover", "detail": "reads the schema in the explorer", "mood": 4},
            {"label": "First query", "detail": "one request replaces five", "mood": 5},
            {
                "label": "First change",
                "detail": "composition fails with a long error",
                "mood": 2,
                "accent": True,
            },
            {"label": "Review", "detail": "the registry shows who is affected", "mood": 3},
            {"label": "Ship", "detail": "behind a flag, then to every client", "mood": 5},
        ],
    },
    "state": {
        "title": "A schema change can be sent back from review but never skips composition",
        "kind": "state",
        "states": [
            {"id": "draft", "label": "Draft"},
            {"id": "composed", "label": "Composed"},
            {"id": "review", "label": "In review", "accent": True},
            {"id": "flagged", "label": "Flagged"},
            {"id": "live", "label": "Live", "terminal": True},
        ],
        "transitions": [
            {"from": "draft", "to": "composed", "label": "checks pass"},
            {"from": "composed", "to": "review", "label": "open PR"},
            {"from": "review", "to": "flagged", "label": "approve"},
            {"from": "flagged", "to": "live", "label": "ramp to 100%"},
            {"from": "review", "to": "draft", "label": "changes requested"},
            {"from": "composed", "to": "live", "label": "hotfix"},
            {"from": "flagged", "to": "flagged", "label": "retry ramp"},
        ],
    },
    "mindmap": {
        "title": "What a GraphQL platform team has to own",
        "kind": "mindmap",
        "center": "GraphQL platform",
        "branches": [
            {
                "label": "Schema",
                "leaves": ["registry", "composition", "deprecations"],
                "accent": True,
            },
            {"label": "Runtime", "leaves": ["gateway", "query plans", "caching"]},
            {"label": "Safety", "leaves": ["persisted ops", "cost limits"]},
            {"label": "Clients", "leaves": ["codegen", "usage stats"]},
            {"label": "Teams", "leaves": ["ownership", "review rules", "on-call"]},
            {"label": "Observability", "leaves": ["tracing", "field metrics"]},
        ],
    },
    "bridge": {
        "title": "Caching and batching cut the monthly bill by a third",
        "kind": "bridge",
        "unit": "k",
        "start": {"label": "REST bill", "value": 96},
        "steps": [
            {"label": "Gateway nodes", "delta": 12},
            {"label": "Fewer requests", "delta": -24, "accent": True},
            {"label": "Batched DB calls", "delta": -14},
            {"label": "Edge caching", "delta": -8},
        ],
        "end": {"label": "GraphQL bill", "value": 62},
        "source": SRC,
    },
    "delta": {
        "title": "The migration replaces three REST services with one gateway",
        "kind": "delta",
        "labels": ["REST today", "After the migration"],
        "items": [
            {"label": "Mobile and web apps", "status": "kept"},
            {"label": "Products API", "status": "changed", "to": "Products subgraph"},
            {"label": "Orders API", "status": "changed", "to": "Orders subgraph"},
            {"label": "BFF for mobile", "status": "removed"},
            {"label": "GraphQL gateway", "status": "added", "accent": True},
            {"label": "Postgres", "status": "kept"},
        ],
    },
}

ig.RENDER.update(RENDER)
ig.CHECKS.update(dict.fromkeys(RENDER, check))
ig.SAMPLES = SAMPLES  # --sample lists this script's kinds


def self_test() -> int:
    for theme in (None, "coral", "midnight", "wave"):
        for name, sample in SAMPLES.items():
            ig.errors.clear()
            assert ig.validate(sample), (name, ig.errors)
            svg = ig.render(sample, dt.load(theme))
            assert not ig.errors, (name, ig.errors)
            ET.fromstring(svg)  # noqa: S314 - our own generated markup
            assert "<title>" in svg and 'data-step="1"' in svg, name
    ig.errors.clear()
    bad = dict(SAMPLES["funnel"], items=list(reversed(SAMPLES["funnel"]["items"])))
    assert not ig.validate(bad) and any("must not grow" in e for e in ig.errors), ig.errors
    ig.errors.clear()
    bad = dict(SAMPLES["sequence"], messages=[{"from": "app", "to": "nobody", "label": "x"}] * 2)
    assert not ig.validate(bad), "an unknown participant must fail"
    ig.errors.clear()
    assert nice_top(6.8) == 10 and nice_top(180) == 200 and nice_top(0) == 1
    print("OK: self-test passed")
    return 0


if __name__ == "__main__":
    sys.exit(ig.main(__doc__, self_test))

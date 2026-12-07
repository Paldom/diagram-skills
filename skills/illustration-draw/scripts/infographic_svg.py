#!/usr/bin/env python3
"""infographic_svg.py — infographic blocks compiled from a JSON spec.

Honest-data blocks, alone (an inline figure) or stacked into a long-form poster:
  stat        one hero number with its label and context, plus up to 3 supporting numbers
  pictogram   an icon array: `filled` of `total` icons, a fixed unit per icon, the count printed
  proportion  one 100% bar split into parts, every part labelled directly with its value
  bars        ranked bars on a common scale that starts at zero
  steps       a numbered ledger: big numeral, name, what happens
  statrow     two to four big numbers side by side
  rows        claims that end in a number
  cards       a numbered concept grid
  path        a serpentine journey of numbered stops
  versus      a split panel: the plain half against the inked half
  explainer   rows of term, meaning and a small glyph pipeline
  dumbbell    before/after dots on one zero-based scale
  radar       a profile on 3-8 axes sharing one scale, values printed beside it

The compiler never invents or rescales a number: values are printed as given, bar and
segment lengths are linear, icon counts are exact, and a `source` line is drawn when
given (write "Illustrative numbers" when they are). One element may carry the accent.

Spec (JSON):
  {"title": "...",                       # the takeaway: <title> and alt text, never drawn
   "kind": one of the blocks above | "poster",
   ...block keys (see SAMPLES)...
   # kind: poster — a standalone long-form infographic
   "headline": "drawn at the top (<= 70 chars)", "takeaway"?: "one sentence that closes the poster", "source"?: "...",
   "sections": [{"heading"?: "...", "kind": ..., ...block keys...}]}     # 2-5 sections

Usage:
    python3 infographic_svg.py SPEC.json --out OUT.svg [--design-system PATH] [--canvas social|square|wide]
    python3 infographic_svg.py --sample NAME        # any block or poster
    python3 infographic_svg.py --self-test
Exit 1 with ERROR lines on an invalid spec.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import design_tokens as dt  # noqa: E402
import icons  # noqa: E402
from build_svg import mix, text_w, wrap  # noqa: E402

W = 1200
BLOCKS = (
    "stat",
    "pictogram",
    "proportion",
    "bars",
    "steps",
    "statrow",
    "rows",
    "cards",
    "path",
    "versus",
    "explainer",
    "dumbbell",
    "radar",
)
errors: list[str] = []


def err(msg: str) -> None:
    errors.append(f"ERROR: {msg}")


class Ctx:
    def __init__(self, t: dict):
        self.t, self.c, self.ty = t, t["color"], t["type"]
        self.mono = t["type"]["mono"] if t["type"]["small-family"] == "mono" else None
        self.bold = max(600, t["type"]["label-weight"])
        self.m = 64
        self.step = 0

    def text(self, x, y, s, size, fill, weight=400, anchor="start", mono=False, track=0.0) -> str:
        fam = (
            f' font-family="{escape(self.mono, {chr(34): "&quot;"})}"' if mono and self.mono else ""
        )
        fw = f' font-weight="{weight}"' if weight != 400 else ""
        ls = f' letter-spacing="{track * size:.2f}"' if track and not fam else ""
        return f'<text x="{x:.0f}" y="{y:.0f}" font-size="{size:.0f}" fill="{fill}" text-anchor="{anchor}"{fw}{fam}{ls}>{escape(s)}</text>'

    def para(self, x, y, s, size, fill, max_w, lines=3, weight=400) -> tuple[list[str], float]:
        ls = wrap(s, size, max_w, weight >= 600, lines)
        if ls is None:
            err(f"{s[:40]!r} does not fit — shorten it")
            return [], 0
        return [
            self.text(x, y + i * size * 1.35, ln, size, fill, weight) for i, ln in enumerate(ls)
        ], len(ls) * size * 1.35

    def group(self, parts: list[str], kind: str = "node", burst: bool = False) -> str:
        """One reveal step. `burst`: the parts are a counted set and arrive one after another."""
        self.step += 1
        return f'<g data-step="{self.step}" data-kind="{kind}"{" data-burst=" + chr(34) + "1" + chr(34) if burst else ""}>{"".join(parts)}</g>'

    def kicker(self, x, y, s) -> str:
        return self.text(x, y, s.upper(), 18, self.c["muted"], 600, mono=True, track=0.08)


def marker(c: dict, x: float, base: float, w: float, size: float) -> str:
    """The accent under a numeral: a bar as wide as the number, clear of its baseline."""
    return f'<rect x="{x:.0f}" y="{base + max(10, size * 0.2):.0f}" width="{w:.0f}" height="{8 if size >= 60 else 6}" fill="{c["accent"]}" data-accent="1" data-grow="1"/>'


def big_value(cx: Ctx, x: float, base: float, value: str, size: float) -> tuple[list[str], float]:
    """A number with its unit set smaller ("180 ms"): the figure leads, the unit explains."""
    num, _, unit = value.partition(" ")
    out = [cx.text(x, base, num, size, cx.c["ink"], 700)]
    w = text_w(num, size, True)
    if unit:
        out.append(cx.text(x + w + size * 0.2, base, unit, size * 0.45, cx.c["muted"], 500))
        w += size * 0.2 + text_w(unit, size * 0.45, False)
    return out, w


def block_stat(b: dict, cx: Ctx, y: float) -> tuple[list[str], float]:
    c = cx.c
    m, out = cx.m, []
    sup = b.get("supporting", [])
    left_w = (W - 2 * m) * (0.52 if sup else 1.0)
    vs = next((z for z in (128, 112, 96, 80) if text_w(b["value"], z, True) <= left_w), None)
    if vs is None:
        err("stat value is too long — keep it to a number and a unit")
        return [], 0
    parts = [
        cx.kicker(m, y + 16, b["label"]),
        *big_value(cx, m, y + 34 + vs * 0.86, b["value"], vs)[0],
        f'<rect x="{m:.0f}" y="{y + 34 + vs + 6:.0f}" width="120" height="10" fill="{c["accent"]}" data-accent="1" data-grow="1"/>',
    ]
    h = 34 + vs + 30
    if b.get("context"):
        p, ph = cx.para(m, y + h + 34, b["context"], 21, c["muted"], left_w, 3)
        parts += p
        h += 22 + ph
    out.append(cx.group(parts))
    if sup:
        sx = m + left_w + 48
        sw = W - m - sx
        rh = max(h / len(sup), 92)
        for i, s in enumerate(sup):
            sy = y + i * rh
            g = []  # the hero number is the focus: supporting numbers stay plain
            if i:
                g.append(
                    f'<path d="M{sx:.0f},{sy - 4:.0f} H{W - m:.0f}" stroke="{c["border"]}" stroke-width="1"/>'
                )
            ink, mut = c["ink"], c["muted"]
            g.append(cx.text(sx, sy + 48, s["value"], 44, ink, 700))
            lp, _ = cx.para(sx, sy + 74, s["label"], 19, mut, sw - 16, 1)
            out.append(cx.group(g + lp))
        h = max(h, len(sup) * rh)
    return out, h


def block_pictogram(b: dict, cx: Ctx, y: float) -> tuple[list[str], float]:
    c, m = cx.c, cx.m
    total, filled = b["total"], b["filled"]
    per_row = 10 if total <= 50 else 20
    size = 54 if per_row == 10 else 26
    gap = 14 if per_row == 10 else 8
    gx = W - m - per_row * (size + gap) + gap
    rows = -(-total // per_row)
    grid_h = rows * (size + gap) - gap
    left_w = gx - m - 48
    lines = wrap(b["label"], 21, left_w, False, 3) or []
    text_h = 78 + 44 + len(lines) * 21 * 1.35 + 30
    h = max(grid_h, text_h)
    ty = y + (h - text_h) / 2
    parts = [cx.text(m, ty + 78, f"{filled} of {total}", 84, c["ink"], 700)]
    p, ph = cx.para(m, ty + 122, b["label"], 21, c["muted"], left_w, 3)
    parts += p
    parts.append(cx.kicker(m, ty + 122 + ph + 18, b["unit"]))
    out = [cx.group(parts)]
    gy = y + (h - grid_h) / 2
    off = mix(c["canvas"], c["ink"], 0.4)
    cells = []
    for i in range(total):
        ix, iy = gx + (i % per_row) * (size + gap), gy + (i // per_row) * (size + gap)
        on = (
            i < filled
        )  # the counted ones are solid, the rest outlines: the count reads at a glance
        cells.append(
            icons.icon_svg(
                b.get("icon", "user"),
                ix,
                iy,
                size,
                c["ink"] if on else off,
                2.0 if on else 1.5,
                fill=c["accent"] if on else "none",
            )
        )
    out.append(cx.group(cells, burst=True))  # animated, the icons are counted in one by one
    return out, h


def ramp(c: dict, n: int) -> list[str]:
    """n tones of ink from strong to faint — one hue, ordered lightness."""
    return [mix(c["canvas"], c["ink"], 0.78 - 0.56 * i / max(1, n - 1)) for i in range(n)]


def block_proportion(b: dict, cx: Ctx, y: float) -> tuple[list[str], float]:
    c, m = cx.c, cx.m
    parts_ = b["parts"]
    total = sum(p["value"] for p in parts_)
    unit = b.get("unit", "")
    tones = ramp(c, len(parts_))
    bx, bw, bh = m, W - 2 * m, 72
    out, x = [], bx
    above = True
    for i, p in enumerate(parts_):
        w = bw * p["value"] / total
        acc = bool(p.get("accent"))
        fill = c["accent"] if acc else tones[i]
        g = [
            f'<rect x="{x + (4 if i else 0):.1f}" y="{y + 64:.0f}" width="{max(2, w - (4 if i else 0)):.1f}" height="{bh}" fill="{fill}" data-grow="1"'
            + (' data-accent="1"/>' if acc else "/>")
        ]
        lab = f"{p['value']:g}{unit}"
        need = max(text_w(p["label"], 19, True), text_w(lab, 32, True)) + 12
        if need <= w:  # label sits above its own segment
            g.append(cx.text(x + (4 if i else 0), y + 24, lab, 32, c["ink"], 700))
            g.append(cx.text(x + (4 if i else 0), y + 50, p["label"], 19, c["muted"], 600))
        else:  # too narrow: label below with a tick, alternating sides are not needed for <= 6 parts
            tx = min(x + w / 2, W - m - need)
            g.append(
                f'<path d="M{x + w / 2:.1f},{y + 64 + bh:.0f} V{y + 64 + bh + 14:.0f}" stroke="{c["line"]}" stroke-width="1.5"/>'
            )
            g.append(
                cx.text(
                    tx,
                    y + 64 + bh + 40,
                    lab,
                    22,
                    c["ink"],
                    cx.bold,
                    "middle" if tx == x + w / 2 else "start",
                )
            )
            g.append(
                cx.text(
                    tx,
                    y + 64 + bh + 62,
                    p["label"],
                    16,
                    c["muted"],
                    600,
                    "middle" if tx == x + w / 2 else "start",
                )
            )
            above = False
        out.append(cx.group(g))
        x += w
    return out, 64 + bh + (70 if not above else 0)


def block_bars(b: dict, cx: Ctx, y: float) -> tuple[list[str], float]:
    c, m = cx.c, cx.m
    items = b["items"]
    unit = b.get("unit", "")
    lw = min(320, max(text_w(i["label"], 19, True) for i in items) + 24)
    disp = [i.get("display") or f"{i['value']:g}{unit}" for i in items]
    vw = max(text_w(d, 19, True) for d in disp) + 16
    span = W - 2 * m - lw - vw
    vmax = max(i["value"] for i in items) or 1
    bh, bg = 34, 16
    out = [
        cx.group(
            [
                f'<path d="M{m + lw:.0f},{y:.0f} V{y + len(items) * (bh + bg) - bg:.0f}" stroke="{c["ink"]}" stroke-width="1.5"/>'
            ],
            "group",
        )
    ]
    for i, it in enumerate(items):
        by = y + i * (bh + bg)
        acc = bool(it.get("accent"))
        ln = max(3, span * it["value"] / vmax)
        out.append(
            cx.group(
                [
                    cx.text(
                        m + lw - 14, by + bh / 2 + 7, it["label"], 19, c["ink"], cx.bold, "end"
                    ),
                    f'<rect x="{m + lw:.0f}" y="{by:.0f}" width="{ln:.0f}" height="{bh}" fill="{c["accent"] if acc else mix(c["canvas"], c["ink"], 0.62)}" data-grow="1"'
                    + (' data-accent="1"/>' if acc else "/>"),
                    cx.text(m + lw + ln + 10, by + bh / 2 + 7, disp[i], 19, c["ink"], cx.bold),
                ]
            )
        )
    return out, len(items) * (bh + bg) - bg


def block_steps(b: dict, cx: Ctx, y: float) -> tuple[list[str], float]:
    """A numbered ledger across the full width: big numeral, name, what happens."""
    c, m = cx.c, cx.m
    items = b["items"]
    name_x, desc_x = m + 110, m + 470
    hair = f'stroke="{mix(c["canvas"], c["ink"], 0.22)}" stroke-width="1"'
    out = [
        cx.group(
            [f'<path d="M{m:.0f},{y:.0f} H{W - m:.0f}" stroke="{c["ink"]}" stroke-width="1.5"/>'],
            "group",
        )
    ]
    cy = y
    for i, it in enumerate(items):
        acc = bool(it.get("accent"))
        lines = wrap(it.get("detail", ""), 20, W - m - desc_x, False, 2) if it.get("detail") else []
        if lines is None:
            err(f"steps item {it['label']!r}: detail does not fit two lines — shorten it")
            return [], 0
        rh = max(96, 44 + len(lines) * 27 + 26)
        mid = cy + rh / 2
        g = []
        if acc:
            g.append(marker(c, m, mid + 16, text_w(f"{i + 1:02d}", 46, True), 46))
        g.append(
            cx.text(
                m,
                mid + 16,
                f"{i + 1:02d}",
                46,
                c["ink"] if acc else c["muted"],
                700,
            )
        )
        g.append(cx.text(name_x, mid + 9, it["label"], 26, c["ink"], 700))
        y0_ = mid + 7 - (len(lines) - 1) * 13.5
        g += [cx.text(desc_x, y0_ + k * 27, ln, 20, c["muted"]) for k, ln in enumerate(lines)]
        cy += rh
        last = i == len(items) - 1
        g.append(
            f'<path d="M{m:.0f},{cy:.0f} H{W - m:.0f}" '
            + (f'stroke="{c["ink"]}" stroke-width="1.5"/>' if last else f"{hair}/>")
        )
        out.append(cx.group(g))
    return out, cy - y


def block_statrow(b: dict, cx: Ctx, y: float) -> tuple[list[str], float]:
    """Two to four big numbers side by side, each under its own rule."""
    c, m = cx.c, cx.m
    items = b["items"]
    n = len(items)
    gap = 56
    cw = (W - 2 * m - (n - 1) * gap) / n
    vs = next(
        (z for z in (92, 80, 68, 56) if all(text_w(i["value"], z, True) <= cw - 8 for i in items)),
        None,
    )
    if vs is None:
        err("statrow values are too long for one row — shorten them or use fewer")
        return [], 0
    out, hmax = [], 0.0
    for i, it in enumerate(items):
        x = m + i * (cw + gap)
        acc = bool(it.get("accent"))
        g = [
            f'<rect x="{x:.0f}" y="{y:.0f}" width="{cw:.0f}" height="{4 if acc else 1.5}" fill="{c["ink"]}"/>'
        ]
        base = y + 36 + vs * 0.72  # 36 units of air between the rule and the cap line
        nv, nw = big_value(cx, x, base, it["value"], vs)
        if acc:
            g.append(marker(c, x, base, nw, vs))
        g += nv
        p, ph = cx.para(x, base + 62, it["label"], 20, c["muted"], cw - 8, 2)
        hmax = max(hmax, 36 + vs * 0.72 + 62 + ph - 16)
        out.append(cx.group(g + p))
    return out, hmax


def block_rows(b: dict, cx: Ctx, y: float) -> tuple[list[str], float]:
    """Claims as rows: what it is on the left, the number it earns on the right."""
    c, m = cx.c, cx.m
    out, rh, pad = [], 136, 24  # every row keeps the same inner padding, highlighted or not
    items = b["items"]
    vw = max(text_w(i["value"], 56, True) for i in items) + 12
    hair = f'stroke="{mix(c["canvas"], c["ink"], 0.22)}" stroke-width="1"'
    out.append(
        cx.group(
            [f'<path d="M{m:.0f},{y:.0f} H{W - m:.0f}" stroke="{c["ink"]}" stroke-width="1.5"/>'],
            "group",
        )
    )
    for i, it in enumerate(items):
        ry = y + i * rh
        mid = ry + rh / 2
        acc = bool(it.get("accent"))
        g = []
        if acc:
            g.append(
                f'<rect x="{m:.0f}" y="{ry:.0f}" width="{W - 2 * m:.0f}" height="{rh:.0f}" fill="{c["accent"]}" data-accent="1"/>'
            )
        ink, mut = (c["accent-ink"], c["accent-muted"]) if acc else (c["ink"], c["muted"])
        has_d = bool(it.get("detail"))
        g.append(cx.text(m + pad, mid + (-6 if has_d else 10), it["label"], 28, ink, 700))
        if has_d:
            p, _ = cx.para(
                m + pad, mid + 26, it["detail"], 19, mut, W - 2 * m - 2 * pad - vw - 60, 1
            )
            g += p
        note = bool(it.get("note"))
        g.append(cx.text(W - m - pad, mid + (6 if note else 20), it["value"], 56, ink, 700, "end"))
        if note:
            g.append(
                cx.text(W - m - pad, mid + 36, it["note"].upper(), 17, mut, 600, "end", True, 0.05)
            )
        last = i == len(items) - 1
        if not acc or last:
            g.append(
                f'<path d="M{m:.0f},{ry + rh:.0f} H{W - m:.0f}" '
                + (f'stroke="{c["ink"]}" stroke-width="1.5"/>' if last else f"{hair}/>")
            )
        out.append(cx.group(g))
    return out, len(items) * rh


def block_cards(b: dict, cx: Ctx, y: float) -> tuple[list[str], float]:
    """A grid of numbered concept cards: a big number, an icon, a name, one line."""
    c, m, t = cx.c, cx.m, cx.t
    items = b["items"]
    cols = b.get("columns") or (3 if len(items) != 4 else 2)
    gap = 24
    cw = (W - 2 * m - (cols - 1) * gap) / cols
    ch = 204
    rad = t["shape"]["radius"]
    flat = t["shape"]["card-border"] == "hairline" or dt.contrast(c["surface"], c["canvas"]) < 1.08
    border = f' stroke="{c["border"]}" stroke-width="1"' if flat else ""
    out = []
    for i, it in enumerate(items):
        x, cy = m + (i % cols) * (cw + gap), y + (i // cols) * (ch + gap)
        acc = bool(it.get("accent"))
        ink = c["accent-ink"] if acc else c["ink"]
        g = [
            f'<rect x="{x:.0f}" y="{cy:.0f}" width="{cw:.0f}" height="{ch}" rx="{rad}" fill="{c["accent"] if acc else c["surface"]}"{"" if acc else border}'
            + (' data-accent="1"/>' if acc else "/>")
        ]
        g.append(
            cx.text(
                x + 28,
                cy + 62,
                f"{i + 1:02d}",
                42,
                ink if acc else c["muted"],
                700,
            )
        )
        if it.get("icon"):
            g.append(
                icons.icon_svg(
                    it["icon"], x + cw - 28 - 46, cy + 24, 46, ink if acc else c["icon"], 2.2
                )
            )
        g.append(cx.text(x + 28, cy + 132, it["label"], 26, ink, 700))
        if it.get("detail"):
            p, _ = cx.para(
                x + 28, cy + 164, it["detail"], 19, ink if acc else c["muted"], cw - 56, 1
            )
            g += p
        out.append(cx.group(g))
    rows = -(-len(items) // cols)
    return out, rows * (ch + gap) - gap


def block_path(b: dict, cx: Ctx, y: float) -> tuple[list[str], float]:
    """A serpentine journey: numbered stops on one rail that turns at the end of each row. The
    rail is strong up to the highlighted stop and faint after it (travelled vs. still ahead)."""
    c, m = cx.c, cx.m
    items = b["items"]
    n = len(items)
    per = 3 if n <= 6 else 4
    rows = -(-n // per)
    pitch, r = 206, 26
    xl, xr = m + pitch / 2, W - m - pitch / 2  # where the rail turns
    inset = 96 if rows > 1 else 0
    xs = [xl + inset + (xr - xl - 2 * inset) * k / (per - 1) for k in range(per)]
    ry = [y + r + 6 + i * pitch for i in range(rows)]

    def pos(i):
        row, col = divmod(i, per)
        return (xs[col] if row % 2 == 0 else xs[per - 1 - col]), ry[row]

    def rail(a: int, z: int) -> str:
        """Path from stop a to stop z along the serpentine."""
        (x0, y0_), d = pos(a), ""
        d = f"M{x0:.0f},{y0_:.0f}"
        for i in range(a + 1, z + 1):
            px, py = pos(i)
            if py != pos(i - 1)[1]:  # a turn: out to the row's end, around, and back in
                right = (i // per) % 2 == 1
                ex = xr if right else xl
                d += f" H{ex:.0f} A{pitch / 2:.0f},{pitch / 2:.0f} 0 0 {1 if right else 0} {ex:.0f},{py:.0f}"
            d += f" H{px:.0f}"
        return d

    hi = next((i for i, it in enumerate(items) if it.get("accent")), n - 1)
    faint = mix(c["canvas"], c["ink"], 0.3)
    rails = [
        f'<path d="{rail(0, hi)}" fill="none" stroke="{c["ink"]}" stroke-width="6" stroke-linecap="round" data-draw="1"/>'
    ]
    if hi < n - 1:
        rails.append(
            f'<path d="{rail(hi, n - 1)}" fill="none" stroke="{faint}" stroke-width="6" stroke-linecap="round" stroke-dasharray="2 12"/>'
        )
    lx, ly = pos(n - 1)
    back = ((n - 1) // per) % 2 == 1
    ax = lx + (-1 if back else 1) * (r + 26)
    tip = faint if hi < n - 1 else c["ink"]
    rails.append(
        f'<path d="M{lx:.0f},{ly:.0f} H{ax:.0f} M{ax + (12 if back else -12):.0f},{ly - 10:.0f} L{ax:.0f},{ly:.0f} L{ax + (12 if back else -12):.0f},{ly + 10:.0f}" fill="none" stroke="{tip}" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>'
    )
    out = [cx.group(rails, "edge")]
    cx.step -= 1  # stops count from the same beat as the rail
    tw = (xr - xl - 2 * inset) / (per - 1) - 28
    for i, it in enumerate(items):
        px, py = pos(i)
        acc = bool(it.get("accent"))
        done = i <= hi
        g = [
            f'<circle cx="{px:.0f}" cy="{py:.0f}" r="{r}" fill="{c["accent"] if acc else c["surface"]}" stroke="{c["ink"] if done else faint}" stroke-width="3"'
            + (' data-accent="1"/>' if acc else "/>"),
            cx.text(
                px,
                py + 8,
                str(i + 1),
                22,
                c["accent-ink"] if acc else c["ink"],
                700,
                "middle",
                True,
            ),
            cx.text(px, py + r + 40, it["label"], 24, c["ink"], 700, "middle"),
        ]
        if it.get("detail"):
            ls = wrap(it["detail"], 19, tw, False, 2)
            if ls is None:
                err(f"path stop {it['label']!r}: detail does not fit two lines — shorten it")
                return [], 0
            g += [
                cx.text(px, py + r + 68 + k * 25, ln, 19, c["muted"], 400, "middle")
                for k, ln in enumerate(ls)
            ]
        out.append(cx.group(g))
    return out, (rows - 1) * pitch + r + 6 + r + 40 + 62


def block_versus(b: dict, cx: Ctx, y: float) -> tuple[list[str], float]:
    """Two sides against each other: the plain half is what was, the inked half is what wins.
    `layout: "split"` (default) is one touching panel with check lists; `"cards"` leads each
    side with its big `value` and puts an arrow badge between two cards."""
    c, m = cx.c, cx.m
    cards = b.get("layout") == "cards"
    gap = 24 if cards else 0
    hw = (W - 2 * m - gap) / 2
    pad = 48
    sides = (b["left"], b["right"])
    rows = max(len(s["points"]) for s in sides)
    rad = min(max(cx.t["shape"]["radius"], 0), 24)
    hs = next(
        (
            z
            for z in (56, 48, 42, 36, 30)
            if all(text_w(s["headline"], z, True) <= hw - 2 * pad for s in sides)
        ),
        None,
    )
    if hs is None:
        err("versus headlines are too long for half the panel — shorten them")
        return [], 0
    has_sub = any(s.get("sub") for s in sides)
    vs = 112
    hl = min(hs, 34) if cards else hs  # in cards the number leads, the headline names it
    drop = vs + 54 if cards else hs + 24  # kicker baseline to headline baseline
    head_h = 64 + drop + (38 if has_sub else 0) + 36
    pitch = 52
    h = head_h + 44 + rows * pitch + 12
    out = []
    for k, sd in enumerate(sides):
        x = m + k * (hw + gap)
        dark = k == 1
        ink, bg = (c["canvas"], c["ink"]) if dark else (c["ink"], c["surface"])
        mut = mix(bg, ink, 0.72) if dark else c["muted"]
        flat = not dark and dt.contrast(c["surface"], c["canvas"]) < 1.08
        r_ = rad if cards else 0
        g = [
            f'<rect x="{x:.0f}" y="{y:.0f}" width="{hw:.0f}" height="{h:.0f}" rx="{r_}" fill="{bg}"'
            + (f' stroke="{c["border"]}" stroke-width="1"/>' if flat else "/>")
        ]
        # the list sits on a band one tone away from the header
        band = mix(bg, ink, 0.07)
        # the losing side stays quiet but readable on its band
        quiet = next(
            q
            for q in (mut, mix(mut, ink, 0.3), mix(mut, ink, 0.6), ink)
            if q == ink or dt.contrast(q, band) >= 4.7
        )
        g.append(
            f'<rect x="{x:.0f}" y="{y + head_h:.0f}" width="{hw:.0f}" height="{h - head_h:.0f}" rx="{r_}" fill="{band}"/>'
        )
        if r_:  # square off the band's top corners
            g.append(
                f'<rect x="{x:.0f}" y="{y + head_h:.0f}" width="{hw:.0f}" height="{r_}" fill="{band}"/>'
            )
        ty = y + 64
        g.append(cx.text(x + pad, ty, sd["label"].upper(), 18, mut, 600, mono=True, track=0.08))
        if cards:
            ty += vs
            g.append(cx.text(x + pad, ty, sd["value"], vs, ink, 800))
        ty = y + 64 + drop
        g.append(cx.text(x + pad, ty, sd["headline"], hl, ink, 800))
        if sd.get("sub"):
            g.append(cx.text(x + pad, ty + 38, sd["sub"], 22, mut))
        for i, pt in enumerate(sd["points"]):
            py = y + head_h + 44 + i * pitch + 14
            lit = (
                dark and dt.contrast(c["accent"], bg) >= 1.5
            )  # an accent that is the ink itself cannot mark the inked half
            fill = (c["accent"] if lit else ink) if dark else mix(bg, ink, 0.16)
            mark = (c["accent-ink"] if lit else bg) if dark else mut
            g.append(
                f'<circle cx="{x + pad + 14:.0f}" cy="{py:.0f}" r="14" fill="{fill}"'
                + (' data-accent="1"/>' if dark and i == 0 else "/>")
            )
            d = (
                f"M{x + pad + 8:.0f},{py:.0f} l4.5,4.5 l8,-9"
                if dark
                else f"M{x + pad + 8:.0f},{py:.0f} h12"
            )
            g.append(
                f'<path d="{d}" fill="none" stroke="{mark}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>'
            )
            g.append(
                cx.text(x + pad + 44, py + 7, pt, 22, ink if dark else quiet, 500 if dark else 400)
            )
        out.append(cx.group(g))
    if cards:  # the badge between the cards says which way the change goes
        bx, by = W / 2, y + h / 2
        out.append(
            cx.group(
                [
                    f'<circle cx="{bx:.0f}" cy="{by:.0f}" r="34" fill="{c["canvas"]}" stroke="{c["ink"]}" stroke-width="3"/>',
                    f'<path d="M{bx - 13:.0f},{by:.0f} h26 M{bx + 4:.0f},{by - 9:.0f} l9,9 l-9,9" fill="none" stroke="{c["ink"]}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>',
                ],
                "edge",
            )
        )
    return out, h


def block_explainer(b: dict, cx: Ctx, y: float) -> tuple[list[str], float]:
    """Explainer rows: a name, what it means, and a small glyph pipeline that shows it."""
    c, m = cx.c, cx.m
    items = b["items"]
    tile, arrow = 60, 36
    desc_x = m + 260
    pipe_w = 4 * tile + 3 * arrow
    desc_w = W - m - pipe_w - 40 - desc_x
    hair = f'stroke="{mix(c["canvas"], c["ink"], 0.22)}" stroke-width="1"'
    rad = min(cx.t["shape"]["radius"], 14)
    out = [
        cx.group(
            [f'<path d="M{m:.0f},{y:.0f} H{W - m:.0f}" stroke="{c["ink"]}" stroke-width="1.5"/>'],
            "group",
        )
    ]
    rh = 124
    for i, it in enumerate(items):
        ry = y + i * rh
        mid = ry + rh / 2
        acc = bool(it.get("accent"))
        lines = wrap(it["detail"], 20, desc_w, False, 3)
        if lines is None:
            err(f"explainer row {it['label']!r}: detail does not fit three lines — shorten it")
            return [], 0
        g = [cx.text(m, mid + 9, it["label"], 26, c["ink"], 700)]
        y0_ = mid + 7 - (len(lines) - 1) * 13.5
        g += [cx.text(desc_x, y0_ + k * 27, ln, 20, c["muted"]) for k, ln in enumerate(lines)]
        ics = it["icons"]
        px = W - m - (len(ics) * tile + (len(ics) - 1) * arrow)
        for k, name in enumerate(ics):
            tx = px + k * (tile + arrow)
            last = acc and k == len(ics) - 1  # the accent lands where the row's pipeline ends
            g.append(
                f'<rect x="{tx:.0f}" y="{mid - tile / 2:.0f}" width="{tile}" height="{tile}" rx="{rad}" fill="{c["accent"] if last else c["surface"]}" stroke="{c["ink"] if last else c["border"]}" stroke-width="{1.5 if last else 1}"'
                + (' data-accent="1"/>' if last else "/>")
            )
            g.append(
                icons.icon_svg(
                    name, tx + 15, mid - 15, 30, c["accent-ink"] if last else c["ink"], 1.9
                )
            )
            if k:
                ax = tx - arrow
                g.append(
                    f'<path d="M{ax + 8:.0f},{mid:.0f} H{ax + arrow - 9:.0f} M{ax + arrow - 15:.0f},{mid - 6:.0f} l6,6 l-6,6" fill="none" stroke="{c["line"]}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>'
                )
        last_row = i == len(items) - 1
        g.append(
            f'<path d="M{m:.0f},{ry + rh:.0f} H{W - m:.0f}" '
            + (f'stroke="{c["ink"]}" stroke-width="1.5"/>' if last_row else f"{hair}/>")
        )
        out.append(cx.group(g))
    return out, len(items) * rh


def block_dumbbell(b: dict, cx: Ctx, y: float) -> tuple[list[str], float]:
    """Before and after on one scale that starts at zero: a hollow dot, a solid dot, the gap."""
    c, m = cx.c, cx.m
    items = b["items"]
    unit = b.get("unit", "")
    top = max(max(i["from"], i["to"]) for i in items) or 1
    x0, x1 = m + 300, W - m - 110
    faint = mix(c["canvas"], c["ink"], 0.22)

    def sx(v: float) -> float:
        return x0 + (x1 - x0) * v / top

    lg = [  # the legend is the key to the two dots, drawn as the dots themselves
        f'<circle cx="{x0 + 9:.0f}" cy="{y + 12:.0f}" r="8" fill="{c["canvas"]}" stroke="{c["ink"]}" stroke-width="2.5"/>',
        cx.text(x0 + 26, y + 18, b["from_label"], 18, c["muted"], 600),
    ]
    lx = x0 + 26 + text_w(b["from_label"], 18, True) + 36
    lg += [
        f'<circle cx="{lx + 9:.0f}" cy="{y + 12:.0f}" r="9" fill="{c["ink"]}"/>',
        cx.text(lx + 26, y + 18, b["to_label"], 18, c["muted"], 600),
    ]
    out = [cx.group(lg, "note")]
    rh, ty = 72, y + 50
    out.append(
        cx.group(
            [
                f'<path d="M{x0:.0f},{ty:.0f} V{ty + len(items) * rh:.0f}" stroke="{c["ink"]}" stroke-width="1.5"/>'
            ],
            "group",
        )
    )
    for i, it in enumerate(items):
        cy = ty + i * rh + rh / 2
        acc = bool(it.get("accent"))
        a, z = sx(it["from"]), sx(it["to"])
        lo, hi = min(a, z), max(a, z)
        g = [
            cx.text(x0 - 24, cy + 8, it["label"], 22, c["ink"], 700 if acc else 500, "end"),
            f'<path d="M{x0:.0f},{cy:.0f} H{x1:.0f}" stroke="{faint}" stroke-width="1"/>',
            f'<rect x="{lo:.1f}" y="{cy - 5:.0f}" width="{max(hi - lo, 1):.1f}" height="10" fill="{c["accent"] if acc else mix(c["canvas"], c["ink"], 0.45)}" data-grow="1"'
            + (' data-accent="1"/>' if acc else "/>"),
            f'<circle cx="{a:.1f}" cy="{cy:.0f}" r="10" fill="{c["canvas"]}" stroke="{c["ink"]}" stroke-width="2.5"/>',
            f'<circle cx="{z:.1f}" cy="{cy:.0f}" r="11" fill="{c["ink"]}"/>',
        ]
        fa, fz = f"{it['from']:g}{unit}", f"{it['to']:g}{unit}"
        left_is_from = a <= z  # each value sits outside its own dot, so the two never collide
        g.append(
            cx.text(
                lo - 18,
                cy + 7,
                fa if left_is_from else fz,
                19,
                c["ink"] if not left_is_from else c["muted"],
                700 if not left_is_from else 500,
                "end",
            )
        )
        g.append(
            cx.text(
                hi + 18,
                cy + 7,
                fz if left_is_from else fa,
                19,
                c["ink"] if left_is_from else c["muted"],
                700 if left_is_from else 500,
            )
        )
        out.append(cx.group(g))
    return out, 50 + len(items) * rh


def block_radar(b: dict, cx: Ctx, y: float) -> tuple[list[str], float]:
    """A profile on 3-8 axes that share one scale from zero; every value is printed beside it."""
    c, m = cx.c, cx.m
    axes, series, top = b["axes"], b["series"], b["max"]
    n = len(axes)
    r = 190
    ox, oy = m + 60 + r + 90, y + r + 50
    faint = mix(c["canvas"], c["ink"], 0.2)

    def pt(i: int, v: float) -> tuple[float, float]:
        a = -math.pi / 2 + 2 * math.pi * i / n
        return ox + r * v / top * math.cos(a), oy + r * v / top * math.sin(a)

    def poly(vals) -> str:
        return " ".join(f"{px:.1f},{py:.1f}" for px, py in (pt(i, v) for i, v in enumerate(vals)))

    web = [
        f'<polygon points="{poly([top * k / 4] * n)}" fill="none" stroke="{faint if k < 4 else c["line"]}" stroke-width="{1 if k < 4 else 1.5}"/>'
        for k in (1, 2, 3, 4)
    ]
    web += [
        f'<path d="M{ox:.1f},{oy:.1f} L{px:.1f},{py:.1f}" stroke="{faint}" stroke-width="1"/>'
        for px, py in (pt(i, top) for i in range(n))
    ]
    for i, name in enumerate(axes):
        px, py = pt(i, top * 1.12)
        anchor = "middle" if abs(px - ox) < 12 else ("start" if px > ox else "end")
        web.append(cx.text(px, py + 7, name, 19, c["ink"], 600, anchor))
    out = [cx.group(web, "group")]
    for k, sr in enumerate(series):
        main = (
            k == 0
        )  # the first series is the subject (filled); the second is the comparison (dashed)
        if main:  # the fill is the accent; the outline is its own shape, so it can draw itself
            g = [
                f'<polygon points="{poly(sr["values"])}" fill="{c["accent"]}" fill-opacity="0.55" data-accent="1"/>',
                f'<polygon points="{poly(sr["values"])}" fill="none" stroke="{c["ink"]}" stroke-width="3" stroke-linejoin="round" data-draw="1"/>',
            ]
        else:
            g = [
                f'<polygon points="{poly(sr["values"])}" fill="none" stroke="{c["ink"]}" stroke-width="2" stroke-linejoin="round" stroke-dasharray="7 7"/>'
            ]
        if main:
            g += [
                f'<circle cx="{px:.1f}" cy="{py:.1f}" r="5.5" fill="{c["ink"]}"/>'
                for px, py in (pt(i, v) for i, v in enumerate(sr["values"]))
            ]
        out.append(cx.group(g))
    # the numbers, as a ruled table beside the shape
    tx = ox + r + 150
    cols = [W - m - (len(series) - 1 - k) * 120 for k in range(len(series))]
    g = []
    for k, sr in enumerate(series):
        g.append(
            cx.text(
                cols[k],
                y + 30,
                sr["label"].upper(),
                17,
                c["ink"] if k == 0 else c["muted"],
                600,
                "end",
                True,
                0.06,
            )
        )
        sw_x = cols[k] - text_w(sr["label"].upper(), 17, True) * 1.12 - 34
        g.append(
            f'<path d="M{sw_x:.0f},{y + 24:.0f} h22" stroke="{c["ink"]}" stroke-width="{3 if k == 0 else 2}"'
            + ("/>" if k == 0 else ' stroke-dasharray="5 4"/>')
        )
    g.append(
        f'<path d="M{tx:.0f},{y + 48:.0f} H{W - m:.0f}" stroke="{c["ink"]}" stroke-width="1.5"/>'
    )
    rh = min(56, (2 * r + 40) / n)
    for i, name in enumerate(axes):
        ry = y + 48 + (i + 1) * rh
        g.append(cx.text(tx, ry - rh / 2 + 7, name, 20, c["ink"], 500))
        for k, sr in enumerate(series):
            g.append(
                cx.text(
                    cols[k],
                    ry - rh / 2 + 8,
                    f"{sr['values'][i]:g}",
                    24 if k == 0 else 20,
                    c["ink"] if k == 0 else c["muted"],
                    700 if k == 0 else 500,
                    "end",
                )
            )
        g.append(f'<path d="M{tx:.0f},{ry:.0f} H{W - m:.0f}" stroke="{faint}" stroke-width="1"/>')
    g.append(cx.text(tx, y + 48 + n * rh + 30, f"Scale 0-{top:g}", 17, c["muted"], 400, mono=True))
    out.append(cx.group(g, "note"))
    return out, max(2 * r + 100, 48 + n * rh + 40)


RENDER = {
    "stat": block_stat,
    "pictogram": block_pictogram,
    "proportion": block_proportion,
    "bars": block_bars,
    "steps": block_steps,
    "statrow": block_statrow,
    "rows": block_rows,
    "cards": block_cards,
    "path": block_path,
    "versus": block_versus,
    "explainer": block_explainer,
    "dumbbell": block_dumbbell,
    "radar": block_radar,
}


CHECKS: dict = {}  # extra kinds registered by diagram_svg.py: kind -> check(block, where)


def check_block(b: dict, where: str) -> None:
    k = b.get("kind")
    if k in CHECKS:
        CHECKS[k](b, where)
        return

    def s(v, lim):
        return isinstance(v, str) and v.strip() and len(v) <= lim

    def num(v):
        return isinstance(v, (int, float)) and not isinstance(v, bool) and v >= 0

    if k == "stat":
        if not (s(b.get("value"), 12) and s(b.get("label"), 40)):
            err(
                f"{where}: stat needs value (<= 12 chars, as it should be printed) and label (<= 40)"
            )
        if len(str(b.get("context", ""))) > 160:
            err(f"{where}: context is over 160 chars")
        sup = b.get("supporting", [])
        if (
            not isinstance(sup, list)
            or len(sup) > 3
            or not all(
                isinstance(x, dict) and s(x.get("value"), 10) and s(x.get("label"), 44) for x in sup
            )
        ):
            err(f"{where}: supporting takes up to 3 {{value <= 10, label <= 44}}")
    elif k == "pictogram":
        if not (
            isinstance(b.get("total"), int)
            and isinstance(b.get("filled"), int)
            and 2 <= b["total"] <= 100
            and 0 <= b["filled"] <= b["total"]
        ):
            err(f"{where}: pictogram needs integer total (2-100) and filled (0-total)")
        if not (s(b.get("unit"), 40) and s(b.get("label"), 120)):
            err(f'{where}: pictogram needs unit ("1 icon = 1 team") and label')
        if b.get("icon", "user") not in icons.names():
            err(f"{where}: unknown icon; known: {', '.join(icons.names())}")
    elif k == "proportion":
        ps = b.get("parts")
        if not (
            isinstance(ps, list)
            and 2 <= len(ps) <= 6
            and all(
                isinstance(p, dict)
                and s(p.get("label"), 24)
                and num(p.get("value"))
                and p["value"] > 0
                for p in ps
            )
        ):
            err(f"{where}: proportion needs 2-6 parts of {{label <= 24, value > 0}}")
        elif "total" in b and abs(sum(p["value"] for p in ps) - b["total"]) > 1e-6:
            err(
                f"{where}: parts sum to {sum(p['value'] for p in ps):g}, not the stated total {b['total']:g}"
            )
    elif k == "bars":
        it = b.get("items")
        if not (
            isinstance(it, list)
            and 2 <= len(it) <= 8
            and all(
                isinstance(i, dict) and s(i.get("label"), 28) and num(i.get("value")) for i in it
            )
        ):
            err(f"{where}: bars needs 2-8 items of {{label <= 28, value >= 0}}")
    elif k == "steps":
        it = b.get("items")
        if not (
            isinstance(it, list)
            and 2 <= len(it) <= 7
            and all(
                isinstance(i, dict)
                and s(i.get("label"), 40)
                and len(str(i.get("detail", ""))) <= 140
                for i in it
            )
        ):
            err(f"{where}: steps needs 2-7 items of {{label <= 26, detail <= 140}}")
    elif k == "statrow":
        it = b.get("items")
        if not (
            isinstance(it, list)
            and 2 <= len(it) <= 4
            and all(
                isinstance(i, dict) and s(i.get("value"), 10) and s(i.get("label"), 60) for i in it
            )
        ):
            err(f"{where}: statrow needs 2-4 items of {{value <= 10 chars, label <= 60}}")
    elif k == "rows":
        it = b.get("items")
        if not (
            isinstance(it, list)
            and 2 <= len(it) <= 6
            and all(
                isinstance(i, dict)
                and s(i.get("label"), 30)
                and s(i.get("value"), 9)
                and len(str(i.get("detail", ""))) <= 70
                and len(str(i.get("note", ""))) <= 14
                for i in it
            )
        ):
            err(
                f"{where}: rows needs 2-6 items of {{label <= 30, value <= 9, detail? <= 70, note? <= 14}}"
            )
    elif k == "cards":
        it = b.get("items")
        if not (
            isinstance(it, list)
            and 3 <= len(it) <= 9
            and all(
                isinstance(i, dict)
                and s(i.get("label"), 22)
                and len(str(i.get("detail", ""))) <= 34
                and i.get("icon", "user") in icons.names()
                for i in it
            )
        ):
            err(
                f"{where}: cards needs 3-9 items of {{label <= 22, detail? <= 34, icon? from icons.py}}"
            )
        if b.get("columns") not in (None, 2, 3, 4):
            err(f"{where}: columns must be 2, 3 or 4")
    elif k == "path":
        it = b.get("items")
        if not (
            isinstance(it, list)
            and 3 <= len(it) <= 8
            and all(
                isinstance(i, dict)
                and s(i.get("label"), 20)
                and len(str(i.get("detail", ""))) <= 60
                for i in it
            )
        ):
            err(f"{where}: path needs 3-8 stops of {{label <= 20, detail? <= 60}}")
    elif k == "versus":
        if b.get("layout") not in (None, "split", "cards"):
            err(f'{where}: versus layout must be "split" or "cards"')
        for side in ("left", "right"):
            sd = b.get(side)
            pts = sd.get("points") if isinstance(sd, dict) else None
            if not (
                isinstance(sd, dict)
                and s(sd.get("label"), 24)
                and s(sd.get("headline"), 22)
                and len(str(sd.get("sub", ""))) <= 40
                and (b.get("layout") != "cards" or s(sd.get("value"), 6))
                and isinstance(pts, list)
                and 2 <= len(pts) <= 5
                and all(s(p, 38) for p in pts)
            ):
                err(
                    f"{where}: versus.{side} needs {{label <= 24, headline <= 22, sub? <= 40, points: 2-5 strings <= 38; value <= 6 chars when layout is cards}}"
                )
    elif k == "explainer":
        it = b.get("items")
        if not (
            isinstance(it, list)
            and 2 <= len(it) <= 6
            and all(
                isinstance(i, dict)
                and s(i.get("label"), 20)
                and s(i.get("detail"), 110)
                and isinstance(i.get("icons"), list)
                and 2 <= len(i["icons"]) <= 4
                and all(n in icons.names() for n in i["icons"])
                for i in it
            )
        ):
            err(
                f"{where}: explainer needs 2-6 items of {{label <= 20, detail <= 110, icons: 2-4 names from icons.py}}"
            )
    elif k == "dumbbell":
        it = b.get("items")
        if not (s(b.get("from_label"), 20) and s(b.get("to_label"), 20)):
            err(
                f"{where}: dumbbell needs from_label and to_label (<= 20 chars) — what the two dots are"
            )
        if not (
            isinstance(it, list)
            and 2 <= len(it) <= 7
            and all(
                isinstance(i, dict)
                and s(i.get("label"), 20)
                and num(i.get("from"))
                and num(i.get("to"))
                for i in it
            )
        ):
            err(f"{where}: dumbbell needs 2-7 items of {{label <= 20, from >= 0, to >= 0}}")
        if len(str(b.get("unit", ""))) > 4:
            err(f"{where}: unit is over 4 chars")
    elif k == "radar":
        ax, sr, top = b.get("axes"), b.get("series"), b.get("max")
        if not (isinstance(ax, list) and 3 <= len(ax) <= 8 and all(s(a, 16) for a in ax)):
            err(f"{where}: radar needs 3-8 axes (names <= 16 chars)")
        elif not (num(top) and top > 0):
            err(f"{where}: radar needs max — the top of the one scale every axis shares")
        elif not (
            isinstance(sr, list)
            and 1 <= len(sr) <= 2
            and all(
                isinstance(x, dict)
                and s(x.get("label"), 12)
                and isinstance(x.get("values"), list)
                and len(x["values"]) == len(ax)
                and all(num(v) and v <= top for v in x["values"])
                for x in sr
            )
        ):
            err(
                f"{where}: radar needs 1-2 series of {{label <= 12, values: one per axis, each 0..max}}"
            )
    else:
        err(f"{where}: kind must be one of {', '.join((*BLOCKS, *CHECKS))}")


def accents(b: dict) -> int:
    return sum(
        bool(x.get("accent"))
        for v in b.values()
        if isinstance(v, list)
        for x in v
        if isinstance(x, dict)
    )


def validate(spec: dict) -> bool:
    if (
        not isinstance(spec, dict)
        or not isinstance(spec.get("title"), str)
        or not spec["title"].strip()
    ):
        err("title is required — the one-sentence claim; it becomes the accessible name")
        return False
    if spec.get("kind") == "poster":
        secs = spec.get("sections")
        if not isinstance(spec.get("headline"), str) or not 0 < len(spec["headline"]) <= 70:
            err("poster needs a headline of at most 70 chars (the claim, drawn at the top)")
        if len(str(spec.get("takeaway", ""))) > 90:
            err("takeaway is over 90 chars — it is one sentence")
        if spec.get("takeaway_style", "sentence") not in ("sentence", "band"):
            err('takeaway_style must be "sentence" (default) or "band"')
        if not isinstance(secs, list) or not 2 <= len(secs) <= 5:
            err("poster needs 2-5 sections")
            return False
        for i, sec in enumerate(secs):
            if not isinstance(sec, dict):
                err(f"sections[{i}] must be an object")
                continue
            check_block(sec, f"sections[{i}]")
            if len(str(sec.get("heading", ""))) > 48:
                err(f"sections[{i}].heading is over 48 chars")
        if sum(accents(x) for x in secs if isinstance(x, dict)) > 2:
            err("a poster carries the accent on at most 2 elements")
    else:
        check_block(spec, "spec")
        if accents(spec) > 1:
            err("at most one element may be the accent")
    if len(str(spec.get("source", ""))) > 90:
        err("source is over 90 chars")
    return not errors


PATH_CMD = re.compile(r"([MLHVCQAZmlhvcqaz])([^MLHVCQAZmlhvcqaz]*)")
NUM = re.compile(r"-?\d+(?:\.\d+)?")


def bottom_of(parts: list[str]) -> float:
    """The lowest drawn point of a list of SVG fragments (absolute coordinates only; the small
    relative strokes of arrowheads and ticks never set the bottom)."""
    low = 0.0

    def walk(el: ET.Element) -> None:
        nonlocal low
        tag = el.tag.rsplit("}", 1)[-1]
        tf = el.get("transform", "")
        if tf:  # an icon: translate(x,y) scale(k) around a 24-unit glyph
            n = [float(v) for v in NUM.findall(tf)]
            if tf.startswith("translate") and len(n) >= 3:
                low = max(low, n[1] + 24 * n[2])
            return
        g = lambda k: float(el.get(k, 0))  # noqa: E731
        if tag == "rect":
            low = max(low, g("y") + g("height"))
        elif tag == "text":
            low = max(low, g("y") + float(el.get("font-size", 16)) * 0.28)
        elif tag in ("circle", "ellipse"):
            low = max(low, g("cy") + (g("r") or g("ry")))
        elif tag == "polygon":
            low = max(low, *[float(v) for v in NUM.findall(el.get("points", "0 0"))][1::2])
        elif tag == "path":
            for cmd, args in PATH_CMD.findall(el.get("d", "")):
                n = [float(v) for v in NUM.findall(args)]
                if cmd in "MLCQ" and len(n) >= 2:
                    low = max(low, *n[1::2])
                elif cmd == "V" and n:
                    low = max(low, *n)
                elif cmd == "A" and len(n) >= 7:
                    low = max(low, *n[6::7])
        for k in el:
            walk(k)

    walk(ET.fromstring(f"<g>{''.join(parts)}</g>"))  # noqa: S314 - our own generated markup
    return low


def render(spec: dict, t: dict) -> str:
    cx = Ctx(t)
    c, m = cx.c, cx.m
    body: list[str] = []
    y = float(m)
    if spec["kind"] == "poster":
        p, ph = cx.para(
            m, y + 44, spec["headline"], 52, c["ink"], W - 2 * m, 2, t["type"]["title-weight"]
        )
        body.append(f'<g data-step="0" data-kind="title">{"".join(p)}</g>')
        y += ph + 40
        for sec in spec["sections"]:
            body.append(f'<path d="M{m},{y:.0f} H{W - m}" stroke="{c["ink"]}" stroke-width="1.5"/>')
            y += 36
            if sec.get("heading"):
                body.append(
                    cx.group([cx.text(m, y + 8, sec["heading"], 24, c["ink"], cx.bold)], "note")
                )
                y += 44
            parts, h = RENDER[sec["kind"]](sec, cx, y)
            body += parts
            y += h + 48
        y -= 12
        if spec.get("takeaway"):  # the one message closes the poster
            band_style = spec.get("takeaway_style", "sentence") == "band"
            ls = wrap(spec["takeaway"], 28, W - 2 * m - (60 if band_style else 30), False, 2)
            if ls is None:
                err("takeaway does not fit two lines — shorten it")
            elif band_style:  # a full-width ink band
                bh = 56 + len(ls) * 38
                rad = min(max(t["shape"]["radius"], 0), 24)
                band = [
                    f'<rect x="{m}" y="{y:.0f}" width="{W - 2 * m}" height="{bh}" rx="{rad}" fill="{c["ink"]}"/>'
                ]
                band += [
                    cx.text(m + 40, y + 28 + 36 + k * 38 - 8, ln, 28, c["canvas"], 700)
                    for k, ln in enumerate(ls)
                ]
                body.append(cx.group(band, "note"))
                y += bh + 8
            else:  # the same ruled sentence a diagram's takeaway uses: a short bar, then the claim
                th_ = len(ls) * 38
                note = [
                    f'<rect x="{m}" y="{y + 6:.0f}" width="4" height="{th_:.0f}" fill="{c["ink"]}"/>'
                ]
                note += [
                    cx.text(m + 22, y + 6 + 29 + k * 38, ln, 28, c["ink"], 700)
                    for k, ln in enumerate(ls)
                ]
                body.append(cx.group(note, "note"))
                y += th_ + 16
    else:
        parts, h = RENDER[spec["kind"]](spec, cx, y)
        body += parts
        y += h
    # every figure ends the same way: the source 44 units under the lowest mark, then one margin
    y = max(bottom_of(body), y - 40)
    if spec.get("source"):
        y += 44
        body.append(cx.text(m, y, spec["source"], 18, c["muted"], 400, mono=True))
        H = y + m * 0.75
    else:
        H = y + m
    font = escape(t["type"]["sans"], {'"': "&quot;"})
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H:.0f}" width="{W}" height="{H:.0f}" '
        f'font-family="{font}" data-design-system="{escape(t["name"])}" data-inline="1" style="font-variant-numeric:tabular-nums">\n'
        f"<title>{escape(spec['title'])}</title><desc>{escape(spec.get('source') or spec['title'])}</desc>\n"
        f'<rect width="{W}" height="{H:.0f}" fill="{c["canvas"]}"/>\n'
        + "\n".join(body)
        + "\n</svg>\n"
    )


SRC = "Illustrative numbers"
SAMPLES = {
    "stat": {
        "title": "One query per screen cut p95 latency by more than half",
        "kind": "stat",
        "label": "p95 latency",
        "value": "180 ms",
        "context": "down from 420 ms after each screen moved from twelve REST calls to one GraphQL query",
        "supporting": [
            {"value": "1", "label": "request per screen, from 12"},
            {"value": "38 KB", "label": "median payload, 61% smaller"},
            {"value": "4", "label": "subgraphs behind one gateway"},
        ],
        "source": SRC,
    },
    "pictogram": {
        "title": "Thirteen of twenty teams already ship through the gateway",
        "kind": "pictogram",
        "total": 20,
        "filled": 13,
        "icon": "user",
        "unit": "1 icon = 1 team",
        "label": "teams ship their API changes through the shared gateway",
        "source": SRC,
    },
    "proportion": {
        "title": "Products takes almost half of the gateway's traffic",
        "kind": "proportion",
        "unit": "%",
        "total": 100,
        "parts": [
            {"label": "Products", "value": 45, "accent": True},
            {"label": "Orders", "value": 28},
            {"label": "Search", "value": 18},
            {"label": "Reviews", "value": 9},
        ],
        "source": SRC,
    },
    "bars": {
        "title": "Products is the busiest subgraph",
        "kind": "bars",
        "items": [
            {"label": "Products", "value": 4100, "display": "4.1k req/min", "accent": True},
            {"label": "Orders", "value": 2600, "display": "2.6k req/min"},
            {"label": "Search", "value": 1700, "display": "1.7k req/min"},
            {"label": "Reviews", "value": 800, "display": "0.8k req/min"},
        ],
        "source": SRC,
    },
    "steps": {
        "title": "A schema change ships in four checked steps",
        "kind": "steps",
        "items": [
            {"label": "Propose", "detail": "An RFC describes the field and who owns it."},
            {
                "label": "Compose",
                "detail": "The registry checks the change against every subgraph.",
                "accent": True,
            },
            {
                "label": "Ship behind a flag",
                "detail": "Clients opt in; nothing breaks for the rest.",
            },
            {
                "label": "Measure and retire",
                "detail": "Field usage decides what stays in the schema.",
            },
        ],
    },
}
SAMPLES.update(
    {
        "statrow": {
            "title": "The gateway in three numbers",
            "kind": "statrow",
            "items": [
                {"value": "180 ms", "label": "p95 latency, from 420 ms", "accent": True},
                {"value": "1", "label": "request per screen, from 12"},
                {"value": "13/20", "label": "teams shipping through the gateway"},
            ],
            "source": SRC,
        },
        "rows": {
            "title": "Four habits cut the cost of a GraphQL API",
            "kind": "rows",
            "items": [
                {
                    "label": "Persisted queries",
                    "detail": "only known operations reach the resolvers",
                    "value": "-40%",
                    "note": "requests",
                },
                {
                    "label": "DataLoader",
                    "detail": "batches the N+1 lookups",
                    "value": "-55%",
                    "note": "db calls",
                    "accent": True,
                },
                {
                    "label": "Field caching",
                    "detail": "per-field cache hints at the edge",
                    "value": "-30%",
                    "note": "latency",
                },
                {
                    "label": "Cost limits",
                    "detail": "depth and complexity budgets",
                    "value": "0",
                    "note": "runaways",
                },
            ],
            "source": SRC,
        },
        "cards": {
            "title": "Six practices keep a graph healthy",
            "kind": "cards",
            "items": [
                {"label": "SDL first", "detail": "reviewed like code", "icon": "document"},
                {"label": "Federation", "detail": "one team per domain", "icon": "layers"},
                {
                    "label": "Persisted queries",
                    "detail": "only known operations",
                    "icon": "lock",
                    "accent": True,
                },
                {"label": "DataLoader", "detail": "batches N+1 lookups", "icon": "bolt"},
                {"label": "Tracing", "detail": "a span per resolver", "icon": "eye"},
                {"label": "Usage stats", "detail": "retire unused fields", "icon": "chart"},
            ],
        },
        "path": {
            "title": "A schema change travels six stops before it is retired",
            "kind": "path",
            "items": [
                {"label": "Propose", "detail": "an RFC names the owner"},
                {"label": "Compose", "detail": "the registry checks every subgraph"},
                {"label": "Review", "detail": "breaking changes fail CI"},
                {"label": "Ship", "detail": "behind a flag", "accent": True},
                {"label": "Measure", "detail": "field usage per client"},
                {"label": "Retire", "detail": "unused fields leave the schema"},
            ],
        },
    }
)
SAMPLES["poster"] = {
    "title": "How one GraphQL gateway changed a mobile app's requests",
    "kind": "poster",
    "headline": "One gateway, one query per screen",
    "takeaway": "Move the stitching to the gateway and every screen gets faster.",
    "source": SRC,
    "sections": [
        {
            "heading": "The result",
            **{k: v for k, v in SAMPLES["stat"].items() if k not in ("title", "source")},
        },
        {
            "heading": "Where the traffic goes",
            **{k: v for k, v in SAMPLES["proportion"].items() if k not in ("title", "source")},
            "parts": [dict(p, accent=False) for p in SAMPLES["proportion"]["parts"]],
        },
        {
            "heading": "Adoption",
            **{k: v for k, v in SAMPLES["pictogram"].items() if k not in ("title", "source")},
        },
        {
            "heading": "How a change ships",
            **{k: v for k, v in SAMPLES["steps"].items() if k != "title"},
        },
    ],
}


SAMPLES.update(
    {
        "versus": {
            "title": "One GraphQL query replaces a dozen REST calls per screen",
            "kind": "versus",
            "left": {
                "label": "Before",
                "value": "12",
                "headline": "REST per screen",
                "points": [
                    "12 requests per screen",
                    "Each client stitches the data",
                    "A new field needs a new endpoint",
                ],
            },
            "right": {
                "label": "After",
                "value": "1",
                "headline": "One GraphQL query",
                "points": [
                    "1 request per screen",
                    "The gateway composes the answer",
                    "A new field is a schema change",
                ],
            },
        },
        "explainer": {
            "title": "Three gateway terms and what each one does",
            "kind": "explainer",
            "items": [
                {
                    "label": "Federation",
                    "detail": "Each team owns a subgraph; the gateway composes them into one schema.",
                    "icons": ["users", "layers", "api"],
                },
                {
                    "label": "Persisted queries",
                    "detail": "Clients send an id, never free text, so only known operations run.",
                    "icons": ["phone", "key", "lock", "server"],
                    "accent": True,
                },
                {
                    "label": "DataLoader",
                    "detail": "Lookups in one tick are batched into a single database call.",
                    "icons": ["queue", "package", "database"],
                },
            ],
        },
        "dumbbell": {
            "title": "p95 latency fell on every screen after the move to one query",
            "kind": "dumbbell",
            "unit": " ms",
            "from_label": "REST",
            "to_label": "GraphQL",
            "items": [
                {"label": "Product page", "from": 420, "to": 180, "accent": True},
                {"label": "Search", "from": 360, "to": 210},
                {"label": "Cart", "from": 300, "to": 150},
                {"label": "Checkout", "from": 260, "to": 190},
            ],
            "source": SRC,
        },
        "radar": {
            "title": "The gateway scores highest on caching and lowest on tooling",
            "kind": "radar",
            "max": 5,
            "axes": ["Latency", "Caching", "Tooling", "Security", "Cost", "Onboarding"],
            "series": [
                {"label": "Gateway", "values": [4, 5, 2, 4, 3, 3]},
                {"label": "REST", "values": [2, 3, 4, 3, 4, 4]},
            ],
            "source": SRC,
        },
    }
)


def self_test() -> int:
    global errors
    for theme in (None, "coral", "midnight", "wave"):
        for name, sample in SAMPLES.items():
            errors = []
            assert validate(sample), (name, errors)
            svg = render(sample, dt.load(theme))
            assert not errors, (name, errors)
            ET.fromstring(svg)  # noqa: S314 - our own generated markup
            assert "<title>" in svg and 'data-step="1"' in svg, name
    errors = []
    bad = dict(SAMPLES["proportion"], total=90)
    assert not validate(bad) and any("not the stated total" in e for e in errors), errors
    errors = []
    svg = render(SAMPLES["pictogram"], dt.load(None))
    assert svg.count('class="icon"') == 20  # exactly `total` icons, never rounded
    print("OK: self-test passed")
    return 0


def main(doc: str | None = None, test=None) -> int:
    ap = argparse.ArgumentParser(
        description=doc or __doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("spec", nargs="?", type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--design-system", default=None)
    ap.add_argument(
        "--canvas",
        choices=sorted(dt.CANVASES),
        help="fit onto social 1200x627, square 1080x1080 or wide 1920x1080",
    )
    ap.add_argument("--sample", choices=sorted(SAMPLES), help="print a sample spec")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return (test or self_test)()
    if a.sample:
        print(json.dumps(SAMPLES[a.sample], indent=2))
        return 0
    if not a.spec or not a.out:
        ap.error("SPEC and --out are required")
    try:
        spec = json.loads(a.spec.read_text(encoding="utf-8"))
        t = dt.load(a.design_system)
    except (OSError, ValueError, dt.TokenError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    svg = render(spec, t) if validate(spec) else None
    if svg is None or errors:
        print("\n".join(errors), file=sys.stderr)
        print(f"FAIL: {len(errors)} error(s)")
        return 1
    if a.canvas:
        svg, small = dt.fit_canvas(svg, a.canvas, t["color"]["canvas"])
        if small < dt.READABLE_PX:
            print(
                f"WARN: on {a.canvas} the smallest text is {small:.1f}px (< {dt.READABLE_PX})",
                file=sys.stderr,
            )
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(svg, encoding="utf-8")
    print(f"OK: wrote {a.out} (design system: {t['name']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())

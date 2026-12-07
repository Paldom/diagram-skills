#!/usr/bin/env python3
"""iso_svg.py — isometric illustrations drawn in code from a declared scene.

The model declares *what* stands *where* on a grid; this script projects it (2:1
dimetric — ground edges at ±26.57°, the pixel-crisp "isometric" of technical art),
depth-sorts it, shades the three visible faces from the design system and writes a
self-contained SVG. No image model, no hand-placed coordinates. Every object carries
`data-step`, so `diagram-animate` assembles the scene back to front.

Spec (JSON):
  {"title": "...", "subtitle"?: "...", "kind": "scene" | "stack" | "bars",
   # kind: scene — objects on a ground grid
   "zones"?:   [{"label", "at": [x, y], "size": [w, d]}],            # flat platforms
   "objects":  [{"id", "label", "detail"?, "at": [x, y], "size"?: [w, d] (default [2, 2]),
                 "height"?: 0.25-4 (default 1), "shape"?: box | cylinder | slab | stack | server | screen | person | cubes | a LIBRARY name
                 (database, gateway, laptop, warehouse, team, ... 36 composed shapes) | a name from "shapes",
                 "parts"?: [{"prim": "prism" | "cyl" | "sphere", "at": [x, y, z], "size": [w, d, h], ...}]  # own shape, 0..1 cube,
                 "icon"?: name from icons.py, "accent"?: true}],
   "links"?:   [{"from", "to", "dashed"?: true}],                     # run on the ground, x first
   "shapes"?:  {"name": [parts]},                                     # reusable composed shapes
   # kind: stack — an exploded stack of slabs, bottom first, labels on the right
   "layers":   [{"label", "detail"?, "accent"?: true}], "labels"?: "side" | "face",
   # kind: bars — a 3D column chart: heights linear from zero, every value printed
   "items":    [{"label", "value", "display"?, "accent"?: true}], "unit"?: "...",
   # both kinds
   "style"?: "solid" | "line" (wireframe, the accent is the one filled object) | "ink" (heavy slabs),
   "grid"?: true (scene: a dotted ground)}

Usage:
    python3 iso_svg.py SPEC.json --out OUT.svg [--design-system PATH] [--canvas social|square|wide]
    python3 iso_svg.py --sample scene|stack        # print a sample spec
    python3 iso_svg.py --self-test
Exit 1 with ERROR lines on an invalid spec.
"""

from __future__ import annotations

import argparse
import graphlib
import itertools
import json
import math
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import design_tokens as dt  # noqa: E402
import icons  # noqa: E402

U = 44.0  # px per grid unit along the screen x axis (a 1x1 tile is 2U wide, U tall)
ZU = 44.0  # px per unit of height
SHAPES = ("box", "cylinder", "slab", "stack", "server", "screen", "person", "cubes")
errors: list[str] = []


def err(msg: str) -> None:
    errors.append(f"ERROR: {msg}")


def mix(a: str, b: str, k: float) -> str:
    pa = [int(a[i : i + 2], 16) for i in (1, 3, 5)]
    pb = [int(b[i : i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * k):02X}" for x, y in zip(pa, pb, strict=True))


def P(x: float, y: float, z: float = 0.0) -> tuple[float, float]:
    """Grid (x right-down, y left-down, z up) to screen."""
    return ((x - y) * U, (x + y) * U / 2 - z * ZU)


def poly(pts, fill: str, stroke: str, extra: str = "") -> str:
    d = " ".join(f"{px:.1f},{py:.1f}" for px, py in pts)
    return f'<polygon points="{d}" fill="{fill}" stroke="{stroke}" stroke-width="1" stroke-linejoin="round"{extra}/>'


def text_w(s: str, size: float, bold: bool = False) -> float:
    return len(s) * size * (0.6 if bold else 0.55)


def text(x, y, s, size, fill, weight=400, anchor="middle", family=None) -> str:
    fam = f' font-family="{escape(family, {chr(34): "&quot;"})}"' if family else ""
    fw = f' font-weight="{weight}"' if weight != 400 else ""
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size:.0f}" fill="{fill}" text-anchor="{anchor}"{fw}{fam}>{escape(s)}</text>'


class Tones:
    """Three face tones per material: top lightest, left mid, right darkest (light from top-left)."""

    def __init__(self, t: dict, style: str = "solid"):
        c = t["color"]
        self.c = c
        self.style = style
        dark = dt.luminance(c["canvas"]) < 0.2
        base = c["surface"]
        shade = c["ink"] if not dark else c["canvas"]
        self.edge = next(  # object silhouettes need 3:1 against the page (WCAG 1.4.11)
            e
            for e in (c["border"], mix(base, c["ink"], 0.4), mix(base, c["ink"], 0.6), c["ink"])
            if dt.contrast(e, c["canvas"]) >= 3 or e == c["ink"]
        )
        self.plain = (
            base,
            mix(base, shade, 0.07 if not dark else 0.25),
            mix(base, shade, 0.15 if not dark else 0.45),
        )
        a = c["accent"]
        ashade = c["ink"] if dt.luminance(a) > 0.35 else "#000000"
        alight = mix(a, "#FFFFFF", 0.12) if dt.luminance(a) <= 0.35 else a
        self.accent = (alight, mix(a, ashade, 0.12), mix(a, ashade, 0.26))
        if (
            style == "line"
        ):  # wireframe: page-coloured faces hide what is behind, ink edges draw the form
            self.edge = c["ink"]
            self.plain = (c["canvas"], c["canvas"], c["canvas"])
        elif (
            style == "ink"
        ):  # heavy slabs: ink faces, the top a touch lighter so the form still reads
            k = c["ink"]
            self.plain = (mix(k, c["canvas"], 0.1), k, mix(k, "#000000", 0.35))
            self.edge = mix(k, c["canvas"], 0.35)
        g = c["group"] if c["group"].upper() != c["canvas"].upper() else c["tile"]
        self.zone = (g, mix(g, shade, 0.08), mix(g, shade, 0.16))
        self.zone_edge = (
            c["group-border"] if c["group-border"].upper() != g.upper() else mix(g, c["ink"], 0.18)
        )
        if style == "line":
            self.zone, self.zone_edge = (c["canvas"],) * 3, c["ink"]


def box_faces(x, y, w, d, z0, h, tones, edge, extra="") -> list[str]:
    top, left, right = tones
    z1 = z0 + h
    return [
        poly(
            [P(x, y + d, z1), P(x + w, y + d, z1), P(x + w, y + d, z0), P(x, y + d, z0)], left, edge
        ),
        poly(
            [P(x + w, y, z1), P(x + w, y + d, z1), P(x + w, y + d, z0), P(x + w, y, z0)],
            right,
            edge,
        ),
        poly(
            [P(x, y, z1), P(x + w, y, z1), P(x + w, y + d, z1), P(x, y + d, z1)], top, edge, extra
        ),
    ]


def cylinder(x, y, w, d, h, tones, edge, extra="") -> list[str]:
    top, left, right = tones
    r = min(w, d) / 2
    cx, cy = x + w / 2, y + d / 2
    rx, ry = r * U * math.sqrt(2) * 0.92, r * U * math.sqrt(2) * 0.46
    bx, by = P(cx, cy, 0)
    tx, ty = P(cx, cy, h)
    body = f"M{bx - rx:.1f},{ty:.1f} V{by:.1f} A{rx:.1f},{ry:.1f} 0 0 0 {bx + rx:.1f},{by:.1f} V{ty:.1f} Z"
    half = f"M{bx - rx:.1f},{ty:.1f} V{by:.1f} A{rx:.1f},{ry:.1f} 0 0 0 {bx:.1f},{by + ry:.1f} V{ty + ry:.1f} Z"
    return [
        f'<path d="{body}" fill="{right}" stroke="{edge}" stroke-width="1"/>',
        f'<path d="{half}" fill="{left}"/>',
        f'<ellipse cx="{tx:.1f}" cy="{ty:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" fill="{top}" stroke="{edge}" stroke-width="1"{extra}/>',
    ]


def top_icon(name: str, x, y, w, d, z, color: str) -> str:
    """An outline icon laid flat on the top face: icon x runs along grid x, icon y along grid y."""
    cx, cy = P(x + w / 2, y + d / 2, z)
    s = min(w, d) * 0.6 / 24  # grid units per icon unit
    a, b, c_, d_ = U * s, U / 2 * s, -U * s, U / 2 * s
    e, f = cx - 12 * (a + c_), cy - 12 * (b + d_)
    body = "".join(f"<{tag} {icons._attrs(at)}/>" for tag, at in icons.LINE[name])
    return (
        f'<g transform="matrix({a:.4f},{b:.4f},{c_:.4f},{d_:.4f},{e:.1f},{f:.1f})" fill="none" stroke="{color}" '
        f'stroke-width="2" vector-effect="non-scaling-stroke" stroke-linecap="round" stroke-linejoin="round">{body}</g>'
    )


# --- composed shapes: a few solids in a unit cube, scaled to the object's footprint and height ---
PRIMS = ("prism", "cyl", "sphere")
DECALS = ("lines", "vlines", "windows", "panel", "toplines", "tape", "icon", "light")


def _person(x: float, y: float, s: float) -> list[dict]:
    return [
        {"prim": "cyl", "at": [x, y, 0], "size": [s, s, 0.62], "r1": 0.55},
        {"prim": "sphere", "at": [x + s * 0.2, y + s * 0.2, 0.6], "size": [s * 0.6, s * 0.6, 0.3]},
    ]


def _legs(z: float) -> list[dict]:
    return [
        {"prim": "prism", "at": [x, y, 0], "size": [0.1, 0.1, z]}
        for x, y in ((0, 0), (0.9, 0), (0, 0.9), (0.9, 0.9))
    ]


# Every named shape is data: parts in a 0..1 cube (x right-down, y left-down, z up). A part with
# tone "key" carries the accent when the object is the accent; without a key part the whole object does.
LIBRARY: dict[str, list[dict]] = {
    # infrastructure
    "database": [
        {
            "prim": "cyl",
            "at": [0, 0, 0],
            "size": [1, 1, 0.3],
            "repeat": {"n": 3, "step": [0, 0, 0.35]},
        }
    ],
    "bucket": [{"prim": "cyl", "at": [0, 0, 0], "size": [1, 1, 1], "r0": 0.72}],
    "queue": [
        {
            "prim": "prism",
            "at": [0, 0.1, 0],
            "size": [0.16, 0.8, 1],
            "repeat": {"n": 4, "step": [0.28, 0, 0]},
        }
    ],
    "cache": [{"prim": "prism", "at": [0, 0, 0], "size": [1, 1, 1], "icon": "bolt"}],
    "layers": [
        {
            "prim": "prism",
            "at": [0, 0, 0],
            "size": [1, 1, 0.2],
            "repeat": {"n": 3, "step": [0, 0, 0.4]},
        }
    ],
    "container": [{"prim": "prism", "at": [0, 0, 0], "size": [1, 1, 1], "vlines": 7}],
    "rack": [{"prim": "prism", "at": [0, 0, 0], "size": [1, 1, 1], "lines": 6, "light": True}],
    "gateway": [
        {"prim": "prism", "at": [0, 0.25, 0], "size": [0.24, 0.5, 0.74]},
        {"prim": "prism", "at": [0.76, 0.25, 0], "size": [0.24, 0.5, 0.74]},
        {"prim": "prism", "at": [0, 0.15, 0.74], "size": [1, 0.7, 0.26], "tone": "key"},
    ],
    "firewall": [
        {"prim": "prism", "at": [0, 0.35, 0], "size": [1, 0.3, 1], "lines": 5, "vlines": 4}
    ],
    "balancer": [{"prim": "cyl", "at": [0, 0, 0], "size": [1, 1, 0.5], "icon": "flow"}],
    "cloud": [
        {"prim": "prism", "at": [0, 0.1, 0], "size": [1, 0.8, 0.1]},
        {"prim": "sphere", "at": [0.02, 0.28, 0.1], "size": [0.5, 0.5, 0.5]},
        {"prim": "sphere", "at": [0.25, 0.12, 0.1], "size": [0.62, 0.62, 0.62]},
        {"prim": "sphere", "at": [0.5, 0.36, 0.1], "size": [0.46, 0.46, 0.46]},
    ],
    "chip": [{"prim": "prism", "at": [0, 0, 0], "size": [1, 1, 0.35], "vlines": 6, "panel": "top"}],
    "model": [
        {"prim": "cyl", "at": [0.2, 0.2, 0], "size": [0.6, 0.6, 0.22]},
        {"prim": "sphere", "at": [0.08, 0.08, 0.22], "size": [0.84, 0.84, 0.78], "tone": "key"},
    ],
    "pipeline": [
        {"prim": "prism", "at": [0, 0.25, 0], "size": [1, 0.5, 0.22]},
        {
            "prim": "prism",
            "at": [0.06, 0.33, 0.22],
            "size": [0.2, 0.34, 0.3],
            "repeat": {"n": 3, "step": [0.34, 0, 0]},
        },
    ],
    "vault": [
        {"prim": "prism", "at": [0, 0, 0], "size": [1, 1, 1], "panel": "left", "light": True}
    ],
    # devices
    "laptop": [
        {"prim": "prism", "at": [0, 0.3, 0], "size": [1, 0.7, 0.08]},
        {"prim": "prism", "at": [0, 0.2, 0.08], "size": [1, 0.1, 0.92], "panel": "left"},
    ],
    "phone": [{"prim": "prism", "at": [0.2, 0.42, 0], "size": [0.6, 0.14, 1], "panel": "left"}],
    "router": [
        {"prim": "prism", "at": [0, 0.1, 0], "size": [1, 0.8, 0.3], "light": True},
        {"prim": "cyl", "at": [0.1, 0.2, 0.3], "size": [0.1, 0.1, 0.7]},
        {"prim": "cyl", "at": [0.75, 0.2, 0.3], "size": [0.1, 0.1, 0.7]},
    ],
    "robot": [
        {"prim": "prism", "at": [0.15, 0.15, 0], "size": [0.7, 0.7, 0.5]},
        {
            "prim": "prism",
            "at": [0.22, 0.22, 0.54],
            "size": [0.56, 0.56, 0.36],
            "panel": "left",
            "tone": "key",
        },
        {"prim": "cyl", "at": [0.45, 0.45, 0.9], "size": [0.1, 0.1, 0.1]},
    ],
    # people and business
    "team": [*_person(0.3, 0.0, 0.42), *_person(0.0, 0.5, 0.42), *_person(0.56, 0.56, 0.42)],
    "document": [{"prim": "prism", "at": [0.1, 0, 0], "size": [0.8, 1, 0.08], "toplines": 5}],
    "files": [
        {
            "prim": "prism",
            "at": [0, 0.08, 0],
            "size": [1, 0.14, 1],
            "repeat": {"n": 3, "step": [0, 0.3, 0]},
        }
    ],
    "building": [{"prim": "prism", "at": [0, 0, 0], "size": [1, 1, 1], "windows": [3, 5]}],
    "factory": [
        {"prim": "prism", "at": [0, 0, 0], "size": [1, 1, 0.5]},
        {"prim": "cyl", "at": [0.74, 0.06, 0.5], "size": [0.16, 0.16, 0.5], "tone": "dark"},
        {
            "prim": "prism",
            "at": [0, 0.3, 0.5],
            "size": [0.333, 0.7, 0.26],
            "top": [0, 0, 0, 1],
            "repeat": {"n": 3, "step": [0.333, 0, 0]},
        },
    ],
    "shop": [
        {"prim": "prism", "at": [0, 0, 0], "size": [1, 0.8, 0.78], "panel": "left"},
        {
            "prim": "prism",
            "at": [0, 0.8, 0.5],
            "size": [1, 0.2, 0.2],
            "top": [0, 0, 1, 0],
            "tone": "key",
        },
    ],
    "warehouse": [
        {"prim": "prism", "at": [0, 0, 0], "size": [1, 1, 0.55], "vlines": 5},
        {"prim": "prism", "at": [0, 0, 0.55], "size": [1, 1, 0.45], "top": [0, 0.5, 1, 0.5]},
    ],
    "package": [{"prim": "prism", "at": [0, 0, 0], "size": [1, 1, 1], "tape": True}],
    "barchart": [
        {"prim": "prism", "at": [0, 0.3, 0], "size": [0.26, 0.4, 0.35]},
        {"prim": "prism", "at": [0.37, 0.3, 0], "size": [0.26, 0.4, 0.65]},
        {"prim": "prism", "at": [0.74, 0.3, 0], "size": [0.26, 0.4, 1], "tone": "key"},
    ],
    "coins": [
        {
            "prim": "cyl",
            "at": [0, 0, 0],
            "size": [1, 1, 0.2],
            "repeat": {"n": 4, "step": [0, 0, 0.26]},
        }
    ],
    "desk": [*_legs(0.7), {"prim": "prism", "at": [0, 0, 0.7], "size": [1, 1, 0.12]}],
    "truck": [
        {"prim": "prism", "at": [0, 0.15, 0], "size": [1, 0.7, 0.14], "tone": "dark"},
        {"prim": "prism", "at": [0, 0.15, 0.14], "size": [0.64, 0.7, 0.86]},
        {"prim": "prism", "at": [0.68, 0.15, 0.14], "size": [0.32, 0.7, 0.5], "tone": "key"},
    ],
    "flag": [
        {"prim": "cyl", "at": [0.42, 0.42, 0], "size": [0.12, 0.12, 1]},
        {"prim": "prism", "at": [0.54, 0.45, 0.58], "size": [0.46, 0.06, 0.38], "tone": "key"},
    ],
    # plain solids
    "pyramid": [{"prim": "prism", "at": [0, 0, 0], "size": [1, 1, 1], "top": [0.5, 0.5, 0.5, 0.5]}],
    "cone": [{"prim": "cyl", "at": [0, 0, 0], "size": [1, 1, 1], "r1": 0}],
    "sphere": [{"prim": "sphere", "at": [0, 0, 0], "size": [1, 1, 1]}],
    "tree": [
        {"prim": "cyl", "at": [0.4, 0.4, 0], "size": [0.2, 0.2, 0.34], "tone": "dark"},
        {"prim": "cyl", "at": [0.08, 0.08, 0.34], "size": [0.84, 0.84, 0.66], "r1": 0},
    ],
}


def _v3(v) -> bool:
    return (
        isinstance(v, list)
        and len(v) == 3
        and all(isinstance(n, (int, float)) and -0.01 <= n <= 1.01 for n in v)
    )


def check_parts(parts, where: str) -> bool:
    if not isinstance(parts, list) or not 1 <= len(parts) <= 12:
        err(f"{where}: parts must be a list of 1-12 parts")
        return False
    ok = True
    for i, p in enumerate(parts):
        if (
            not isinstance(p, dict)
            or p.get("prim") not in PRIMS
            or not _v3(p.get("at"))
            or not _v3(p.get("size"))
        ):
            err(
                f"{where}: parts[{i}] needs prim ({', '.join(PRIMS)}), at: [x, y, z] and size: [w, d, h], all within the 0..1 cube"
            )
            ok = False
            continue
        if any(a + s > 1.01 for a, s in zip(p["at"], p["size"], strict=True)):
            err(f"{where}: parts[{i}] reaches outside the 0..1 cube (at + size > 1)")
            ok = False
        rp = p.get("repeat")
        if rp is not None and not (
            isinstance(rp, dict)
            and isinstance(rp.get("n"), int)
            and 2 <= rp["n"] <= 6
            and isinstance(rp.get("step"), list)
            and len(rp["step"]) == 3
        ):
            err(f"{where}: parts[{i}].repeat must be {{n: 2-6, step: [dx, dy, dz]}}")
            ok = False
        if p.get("tone") not in (None, "key", "dark", "glass"):
            err(f'{where}: parts[{i}].tone must be "key", "dark" or "glass"')
            ok = False
        if p.get("icon") and p["icon"] not in icons.names():
            err(f"{where}: parts[{i}].icon {p['icon']!r} is unknown")
            ok = False
    return ok


def paint_order(boxes: list[tuple]) -> list[int]:
    """Back-to-front order for axis-aligned parts: A is painted before B when A ends where B
    begins along x, y or z. Parts that interpenetrate have no such axis and keep their far-corner
    order. # ponytail: no screen-overlap test; constraints between parts that never overlap are harmless"""
    key = sorted(range(len(boxes)), key=lambda i: (boxes[i][3] + boxes[i][4], boxes[i][2]))
    ts: graphlib.TopologicalSorter = graphlib.TopologicalSorter()
    eps = 1e-6
    for i in key:
        ts.add(i)
    for i in key:
        for j in key:
            if i == j:
                continue
            a, b = boxes[i], boxes[j]
            a_first = a[3] <= b[0] + eps or a[4] <= b[1] + eps or a[5] <= b[2] + eps
            b_first = b[3] <= a[0] + eps or b[4] <= a[1] + eps or b[5] <= a[2] + eps
            if a_first and not b_first:
                ts.add(j, i)
    try:
        return list(ts.static_order())
    except graphlib.CycleError:
        return key


def compose(parts: list[dict], x, y, w, d, h, tn: Tones, acc: bool, mark: str) -> list[str]:
    """Draw a composed shape: expand repeats, order the parts back to front, shade each face."""
    c = tn.c
    flat: list[dict] = []
    for p in parts:
        rp = p.get("repeat")
        for k in range(rp["n"] if rp else 1):
            q = dict(p)
            if rp:
                q["at"] = [a + k * s for a, s in zip(p["at"], rp["step"], strict=True)]
            flat.append(q)
    has_key = any(p.get("tone") == "key" for p in flat)
    boxes = [(*p["at"], *(a + s for a, s in zip(p["at"], p["size"], strict=True))) for p in flat]
    solid = tn.style == "solid"
    shade = c["ink"] if dt.luminance(c["canvas"]) >= 0.2 else c["canvas"]
    out: list[str] = []
    for i in paint_order(boxes):
        p = flat[i]
        tone = p.get("tone")
        lit = acc and (tone == "key" or (not has_key and tone is None))
        tones = tn.accent if lit else tn.plain
        if tone == "glass":
            tones = (c["canvas"],) * 3
        elif solid and (tone == "dark" or (tone == "key" and not acc)):
            tones = tuple(mix(f, shade, 0.45) for f in tn.plain)
        edge = mix(tones[2], c["ink"], 0.25) if lit else tn.edge
        detail = c["accent-ink"] if lit else tn.edge
        m_ = mark if lit and "data-accent" not in "".join(out) else ""
        (ax, ay, az), (sw, sd, sh) = p["at"], p["size"]
        px, py, pw, pd = x + ax * w, y + ay * d, sw * w, sd * d
        z0, z1 = az * h, (az + sh) * h
        if p["prim"] == "cyl":
            out += cyl(px, py, pw, pd, z0, z1, p.get("r0", 1), p.get("r1", 1), tones, edge, m_)
        elif p["prim"] == "sphere":
            r = min(pw, pd) / 2 * U * 1.2
            sx, sy = P(px + pw / 2, py + pd / 2, z0)
            sy -= r * 0.92
            out.append(
                f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="{r:.1f}" fill="{tones[1]}" stroke="{edge}" stroke-width="1"{m_}/>'
            )
            if tones[0] != tones[1]:
                out.append(
                    f'<circle cx="{sx - r * 0.22:.1f}" cy="{sy - r * 0.24:.1f}" r="{r * 0.6:.1f}" fill="{tones[0]}"/>'
                )
        else:
            out += prism(px, py, pw, pd, z0, z1, p.get("top", [0, 0, 1, 1]), tones, edge, m_)
            out += decals(p, px, py, pw, pd, z0, z1, detail, edge, c, lit)
        if p.get("icon"):
            out.append(
                top_icon(p["icon"], px, py, pw, pd, z1, c["accent-ink"] if lit else c["icon"])
            )
    return out


def prism(x, y, w, d, z0, z1, top, tones, edge, extra="") -> list[str]:
    """A box whose top rectangle may be smaller than its base: [0,0,1,1] is a box, a point is a
    pyramid, a line is a gable roof or a ramp. Slanted faces catch more light the flatter they lie."""
    tx0, ty0, tx1, ty1 = (x + top[0] * w, y + top[1] * d, x + top[2] * w, y + top[3] * d)
    b = [P(x, y, z0), P(x + w, y, z0), P(x + w, y + d, z0), P(x, y + d, z0)]
    t = [P(tx0, ty0, z1), P(tx1, ty0, z1), P(tx1, ty1, z1), P(tx0, ty1, z1)]
    rise = max(z1 - z0, 1e-6)

    def lean(face: str, inset: float) -> str:  # 0 = upright, towards 1 = lying flat
        k = inset / (inset + rise)
        return mix(face, tones[0], min(1.0, k * 1.4))

    out = []
    if top[1] > 0:  # the far faces show once the top is set in from them
        out.append(poly([b[0], b[1], t[1], t[0]], tones[0], edge))
    if top[0] > 0:
        out.append(poly([b[0], b[3], t[3], t[0]], tones[0], edge))
    out.append(poly([t[3], t[2], b[2], b[3]], lean(tones[1], (1 - top[3]) * d), edge))
    out.append(poly([t[1], t[2], b[2], b[1]], lean(tones[2], (1 - top[2]) * w), edge))
    if top[2] > top[0] and top[3] > top[1]:
        out.append(poly(t, tones[0], edge, extra))
    elif extra:
        out[-1] = out[-1].replace("/>", f"{extra}/>")
    return out


def cyl(x, y, w, d, z0, z1, r0, r1, tones, edge, extra="") -> list[str]:
    """A cylinder between two heights; r0 and r1 scale the bottom and top radius (r1 0 is a cone)."""
    top, left, right = tones
    r = min(w, d) / 2
    cx, cy = x + w / 2, y + d / 2
    k = U * math.sqrt(2)
    (bx, by), (tx, ty) = P(cx, cy, z0), P(cx, cy, z1)
    ax, ay, qx, qy = r * r0 * k * 0.92, r * r0 * k * 0.46, r * r1 * k * 0.92, r * r1 * k * 0.46
    body = f"M{bx - ax:.1f},{by:.1f} A{ax:.1f},{ay:.1f} 0 0 0 {bx + ax:.1f},{by:.1f} L{tx + qx:.1f},{ty:.1f} L{tx - qx:.1f},{ty:.1f} Z"
    half = f"M{bx - ax:.1f},{by:.1f} A{ax:.1f},{ay:.1f} 0 0 0 {bx:.1f},{by + ay:.1f} L{tx:.1f},{ty + qy:.1f} L{tx - qx:.1f},{ty:.1f} Z"
    out = [
        f'<path d="{body}" fill="{right}" stroke="{edge}" stroke-width="1" stroke-linejoin="round"{extra if r1 == 0 else ""}/>',
        f'<path d="{half}" fill="{left}"/>',
    ]
    if r1 > 0:
        out.append(
            f'<ellipse cx="{tx:.1f}" cy="{ty:.1f}" rx="{qx:.1f}" ry="{qy:.1f}" fill="{top}" stroke="{edge}" stroke-width="1"{extra}/>'
        )
    return out


def decals(p: dict, x, y, w, d, z0, z1, color: str, edge: str, c: dict, lit: bool) -> list[str]:
    """Flat marks on a box's visible faces. Skipped on faces too small to carry them."""
    out, paths = [], []
    x1, y1, h = x + w, y + d, z1 - z0
    small = min(w, d) * U < 26 or h * ZU < 20

    def seg(*pts) -> str:
        return "M" + " L".join(f"{a:.1f},{b:.1f}" for a, b in pts)

    if p.get("lines") and not small:
        n = p["lines"]
        paths += [
            seg(P(x, y1, z0 + h * k / n), P(x1, y1, z0 + h * k / n), P(x1, y, z0 + h * k / n))
            for k in range(1, n)
        ]
    if p.get("vlines") and not small:
        n = p["vlines"]
        paths += [seg(P(x + w * k / n, y1, z0), P(x + w * k / n, y1, z1)) for k in range(1, n)]
        paths += [seg(P(x1, y + d * k / n, z0), P(x1, y + d * k / n, z1)) for k in range(1, n)]
    if p.get("toplines") and min(w, d) * U >= 26:
        n = p["toplines"]
        paths += [
            seg(
                P(x + w * 0.18, y + d * k / (n + 1), z1),
                P(x + w * (0.82 if k % 2 else 0.6), y + d * k / (n + 1), z1),
            )
            for k in range(1, n + 1)
        ]
    if p.get("tape"):
        paths.append(seg(P(x + w / 2, y, z1), P(x + w / 2, y1, z1), P(x + w / 2, y1, z0)))
    if paths:
        out.append(
            f'<path d="{" ".join(paths)}" fill="none" stroke="{color}" stroke-width="1" stroke-linecap="round" stroke-linejoin="round"/>'
        )
    glass = c["accent-ink"] if lit else c["canvas"]
    if p.get("windows") and not small:
        cols, rows = p["windows"]
        for r_ in range(rows):
            za, zb = z0 + h * (r_ + 0.25) / rows, z0 + h * (r_ + 0.75) / rows
            for k in range(cols):
                fa, fb = (k + 0.22) / cols, (k + 0.78) / cols
                out.append(
                    poly(
                        [
                            P(x + w * fa, y1, zb),
                            P(x + w * fb, y1, zb),
                            P(x + w * fb, y1, za),
                            P(x + w * fa, y1, za),
                        ],
                        glass,
                        edge,
                    )
                )
                out.append(
                    poly(
                        [
                            P(x1, y + d * fa, zb),
                            P(x1, y + d * fb, zb),
                            P(x1, y + d * fb, za),
                            P(x1, y + d * fa, za),
                        ],
                        glass,
                        edge,
                    )
                )
    face = p.get("panel")
    if face:
        i_ = 0.14
        quad = {
            "left": [
                P(x + w * i_, y1, z1 - h * i_),
                P(x1 - w * i_, y1, z1 - h * i_),
                P(x1 - w * i_, y1, z0 + h * i_),
                P(x + w * i_, y1, z0 + h * i_),
            ],
            "right": [
                P(x1, y + d * i_, z1 - h * i_),
                P(x1, y1 - d * i_, z1 - h * i_),
                P(x1, y1 - d * i_, z0 + h * i_),
                P(x1, y + d * i_, z0 + h * i_),
            ],
            "top": [
                P(x + w * 0.2, y + d * 0.2, z1),
                P(x1 - w * 0.2, y + d * 0.2, z1),
                P(x1 - w * 0.2, y1 - d * 0.2, z1),
                P(x + w * 0.2, y1 - d * 0.2, z1),
            ],
        }[face]
        out.append(poly(quad, glass, edge))
    if p.get("light"):
        lx, ly = P(x + min(0.3, w * 0.2), y1, z1 - min(0.2, h * 0.2))
        out.append(
            f'<circle cx="{lx:.1f}" cy="{ly:.1f}" r="3" fill="{c["accent-ink"] if lit else c["badge"]}"/>'
        )
    return out


def bars_to_scene(spec: dict) -> dict:
    """A 3D column chart is a scene of boxes whose heights are linear to the values (from zero);
    each value is printed under its label, so nothing has to be read off the perspective."""
    items = spec["items"]
    top = max(i["value"] for i in items) or 1
    unit = spec.get("unit", "")
    objs = [
        {
            "id": f"bar{k}",
            "label": it["label"],
            "detail": it.get("display") or f"{it['value']:g}{unit}",
            "at": [
                k * 2.6,
                (len(items) - 1 - k) * 2.6,
            ],  # along the screen-horizontal diagonal: one baseline
            "size": [2, 2],
            "height": max(4 * it["value"] / top, 0.04),
            **({"accent": True} if it.get("accent") else {}),
        }
        for k, it in enumerate(items)
    ]
    return {
        **{k: v for k, v in spec.items() if k not in ("items", "unit")},
        "kind": "scene",
        "objects": objs,
    }


def round_path(route: list[tuple[float, float]], r: float = 0.45) -> str:
    """A ground route as an SVG path whose bends are rounded (in grid units, so the curve
    follows the projection): a link reads as one path, not as joined sticks."""

    def pt(x: float, y: float) -> str:
        sx, sy = P(x, y)
        return f"{sx:.1f},{sy:.1f}"

    d = "M" + pt(*route[0])
    for a, v, b in zip(route, route[1:], route[2:], strict=False):
        la, lb = math.dist(a, v), math.dist(v, b)
        k = min(r, la / 2, lb / 2)
        if k < 0.05:
            d += " L" + pt(*v)
            continue
        p1 = (v[0] + (a[0] - v[0]) / la * k, v[1] + (a[1] - v[1]) / la * k)
        p2 = (v[0] + (b[0] - v[0]) / lb * k, v[1] + (b[1] - v[1]) / lb * k)
        d += f" L{pt(*p1)} Q{pt(*v)} {pt(*p2)}"
    return d + " L" + pt(*route[-1])


def validate(spec: dict) -> bool:
    if (
        not isinstance(spec, dict)
        or not isinstance(spec.get("title"), str)
        or not spec["title"].strip()
    ):
        err("title is required — it becomes the figure's accessible name")
        return False
    kind = spec.get("kind", "scene")
    if spec.get("style", "solid") not in ("solid", "line", "ink"):
        err('style must be "solid", "line" (wireframe, one filled accent) or "ink" (heavy slabs)')
    if spec.get("labels", "side") not in ("side", "face"):
        err('labels must be "side" or "face" (stack only: the name lies on the slab)')
    if kind == "bars":
        its = spec.get("items")
        if not (
            isinstance(its, list)
            and 2 <= len(its) <= 6
            and all(
                isinstance(i, dict)
                and isinstance(i.get("label"), str)
                and 0 < len(i["label"]) <= 14
                and isinstance(i.get("value"), (int, float))
                and not isinstance(i.get("value"), bool)
                and i["value"] >= 0
                and len(str(i.get("display", ""))) <= 12
                for i in its
            )
        ):
            err("bars needs 2-6 items of {label <= 14, value >= 0, display? <= 12, accent?}")
        elif sum(bool(i.get("accent")) for i in its) > 1:
            err("at most one bar may be the accent")
        return not errors
    if kind == "stack":
        ls = spec.get("layers")
        if not isinstance(ls, list) or not 2 <= len(ls) <= 6:
            err("stack needs 2-6 layers, bottom first")
            return False
        for i, ly in enumerate(ls):
            if (
                not isinstance(ly, dict)
                or not isinstance(ly.get("label"), str)
                or len(ly["label"]) > 28
            ):
                err(f"layers[{i}] needs a label of at most 28 chars")
            if len(str(ly.get("detail", ""))) > 48:
                err(f"layers[{i}].detail is over 48 chars")
        if sum(bool(v.get("accent")) for v in ls if isinstance(v, dict)) > 1:
            err("at most one layer may be the accent")
        return not errors
    if kind != "scene":
        err('kind must be "scene", "stack" or "bars"')
        return False
    objs = spec.get("objects")
    if not isinstance(objs, list) or not 2 <= len(objs) <= 12:
        err("scene needs 2-12 objects — above that it stops reading as one picture")
        return False
    custom = spec.get("shapes", {})
    if not isinstance(custom, dict):
        err("shapes must be an object of name -> parts")
        custom = {}
    for name, parts_ in custom.items():
        check_parts(parts_, f"shapes.{name}")
    ids, boxes = set(), []
    for i, o in enumerate(objs):
        if (
            not isinstance(o, dict)
            or not isinstance(o.get("id"), str)
            or not isinstance(o.get("label"), str)
        ):
            err(f"objects[{i}] needs an id and a label")
            continue
        if o["id"] in ids:
            err(f"objects[{i}].id {o['id']!r} is used twice")
        ids.add(o["id"])
        if len(o["label"]) > 22 or len(str(o.get("detail", ""))) > 28:
            err(f"objects[{i}]: label <= 22 chars, detail <= 28 chars")
        at, size = o.get("at"), o.get("size", [2, 2])
        ok = all(
            isinstance(v, list) and len(v) == 2 and all(isinstance(n, (int, float)) for n in v)
            for v in (at, size)
        )
        if not ok or not (
            0 <= at[0] <= 24 and 0 <= at[1] <= 24 and 1 <= size[0] <= 6 and 1 <= size[1] <= 6
        ):
            err(f"objects[{i}] needs at: [x, y] (0-24) and size: [w, d] (1-6)")
            continue
        if "parts" in o:
            check_parts(o["parts"], f"objects[{i}]")
        elif o.get("shape", "box") not in (*SHAPES, *LIBRARY, *custom):
            err(
                f"objects[{i}].shape must be one of {', '.join((*SHAPES, *LIBRARY, *custom))} — or give the object its own parts"
            )
        if not 0.25 <= float(o.get("height", 1)) <= 4:
            err(f"objects[{i}].height must be 0.25-4")
        if o.get("icon") and o["icon"] not in icons.names():
            err(f"objects[{i}].icon {o['icon']!r} is unknown; known: {', '.join(icons.names())}")
        boxes.append((o["id"], at[0], at[1], at[0] + size[0], at[1] + size[1]))
    for i, a in enumerate(boxes):
        for b in boxes[i + 1 :]:
            gx = max(a[1], b[1]) - min(a[3], b[3])  # gap along x (negative = ranges overlap)
            gy = max(a[2], b[2]) - min(a[4], b[4])
            if gx < 0 and gy < 0:
                err(f"objects {a[0]!r} and {b[0]!r} overlap on the grid — move one")
            elif max(gx, gy) < 2:
                err(
                    f"objects {a[0]!r} and {b[0]!r} are closer than 2 grid units — labels and arrows need the room"
                )
    for i, ln in enumerate(spec.get("links", [])):
        if not isinstance(ln, dict) or ln.get("from") not in ids or ln.get("to") not in ids:
            err(f"links[{i}] must join two object ids")
    for i, z in enumerate(spec.get("zones", [])):
        if not isinstance(z, dict) or not isinstance(z.get("label"), str) or len(z["label"]) > 24:
            err(f"zones[{i}] needs a label of at most 24 chars, at and size")
    if sum(bool(o.get("accent")) for o in objs if isinstance(o, dict)) > 1:
        err("at most one object may be the accent")
    return not errors


def inside(x: float, y: float, pts: list[tuple[float, float]]) -> bool:
    hit = False
    for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1], strict=True):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            hit = not hit
    return hit


def clip_to(px, py, qx, qy, box, gap=0.35, rise=0.0):
    """Pull the end (qx, qy) of an axis-aligned segment back to the edge of box, minus a gap.
    Arriving from behind (smaller x or y) the box hides the ground for `rise` units, so the
    arrowhead stops that much earlier and lands exactly on the visible back edge of the top."""
    x0, y0, x1, y1 = box
    if px == qx:  # runs along y
        if py < y0:
            return (qx, max(py + 0.4, y0 - gap - rise))
        return (qx, (y1 + gap) if py > y1 else qy)
    if px < x0:
        return (max(px + 0.4, x0 - gap - rise), qy)
    return ((x1 + gap) if px > x1 else qx, qy)


def scene(spec: dict, t: dict, tn: Tones) -> tuple[list[str], list[tuple[float, float]]]:
    c, ty = t["color"], t["type"]
    parts: list[str] = []
    pts: list[tuple[float, float]] = []
    step = 1
    small = ty["mono"] if ty["small-family"] == "mono" else None
    for z in spec.get("zones", []):
        (x, y), (w, d) = z["at"], z["size"]
        g = box_faces(x, y, w, d, -0.14, 0.14, tn.zone, tn.zone_edge)
        # the zone's name is printed on its platform, along the front-left edge: quiet, readable
        # against that tone, and never half on the platform and half off it
        zink = next(
            q
            for q in (
                c["muted"],
                mix(c["muted"], c["ink"], 0.35),
                mix(c["muted"], c["ink"], 0.7),
                c["ink"],
            )
            if q == c["ink"] or dt.contrast(q, tn.zone[0]) >= 4.6
        )
        name = z["label"].upper()
        if text_w(name, 17, True) + len(name) * 1.2 > (w - 0.8) * math.hypot(U, U / 2):
            err(
                f"zone {z['label']!r}: the name does not fit along the zone's front edge — shorten it or widen the zone"
            )
        fx, fy = P(x + 0.25, y + d - 0.42, 0)
        a_, b_, c2, d2 = 0.8944, 0.4472, -0.8944, 0.4472
        e_, f_ = fx - (a_ * fx + c2 * fy), fy - (b_ * fx + d2 * fy)  # turn about the anchor itself
        fam = f' font-family="{escape(small, {chr(34): "&quot;"})}"' if small else ""
        g.append(
            f'<text transform="matrix({a_},{b_},{c2},{d2},{e_:.1f},{f_:.1f})" x="{fx:.1f}" y="{fy + 6:.1f}" font-size="17" '
            f'fill="{zink}" text-anchor="start" font-weight="600" letter-spacing="1" data-role="token"{fam}>{escape(name)}</text>'
        )
        pts += [P(x, y), P(x + w, y), P(x + w, y + d, -0.14), P(x, y + d, -0.14)]
        parts.append(f'<g data-step="{step}" data-kind="group">{"".join(g)}</g>')
        step += 1
    objs = {o["id"]: o for o in spec["objects"]}

    def foot(o):
        (x, y), (w, d) = o["at"], o.get("size", [2, 2])
        return x, y, x + w, y + d

    def top_of(o):
        h = float(o.get("height", 1))
        rises = {
            "slab": 0.3,
            "stack": h / 3.6 * 3.4,
            "cylinder": h * 0.45,
            "screen": 0.3,
            "person": 0.3,
            "cubes": h * 0.5,
        }
        if o.get("parts") or o.get("shape") in LIBRARY or o.get("shape") in spec.get("shapes", {}):
            return h * 0.5
        return rises.get(o.get("shape", "box"), h)

    hulls: list[tuple] = []
    labels: list[tuple] = []
    link_parts = []
    routes: list[tuple] = []
    for ln in spec.get("links", []):
        a, b = foot(objs[ln["from"]]), foot(objs[ln["to"]])
        ax, ay = (a[0] + a[2]) / 2, (a[1] + a[3]) / 2
        bx, by = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
        if abs(bx - ax) < 1e-6 or abs(by - ay) < 1e-6:
            route = [(ax, ay), (bx, by)]
        elif b[0] > a[2] or a[0] > b[2]:  # a gap along x: bend in the middle of it, enter along x
            mx = (a[2] + b[0]) / 2 if b[0] > a[2] else (b[2] + a[0]) / 2
            route = [(ax, ay), (mx, ay), (mx, by), (bx, by)]
        else:  # stacked along y: bend in the y gap
            my = (a[3] + b[1]) / 2 if b[1] > a[3] else (b[3] + a[1]) / 2
            route = [(ax, ay), (ax, my), (bx, my), (bx, by)]
        route[0] = clip_to(*route[1], *route[0], a, 0.0)
        route[-1] = clip_to(*route[-2], *route[-1], b, 0.3, top_of(objs[ln["to"]]))
        d_ = round_path(route)
        routes.append((ln["from"], ln["to"], route))
        dash = ' stroke-dasharray="6 6"' if ln.get("dashed") else ' data-draw="1"'
        link_parts.append(
            f'<path d="{d_}" fill="none" stroke="{c["line"]}" stroke-width="2" stroke-linecap="round" '
            f'stroke-linejoin="round" marker-end="url(#iso-arrow)"{dash} data-from="{escape(ln["from"])}" data-to="{escape(ln["to"])}"/>'
        )
    order = sorted(spec["objects"], key=lambda o: (foot(o)[2] + foot(o)[3], foot(o)[2]))
    rank = {o["id"]: i for i, o in enumerate(order)}
    for o in order:
        x, y, x1, y1 = foot(o)
        w, d = x1 - x, y1 - y
        h = float(o.get("height", 1))
        shape = o.get("shape", "box")
        acc = bool(o.get("accent"))
        tones = tn.accent if acc else tn.plain
        edge = mix(tones[2], c["ink"], 0.25) if acc else tn.edge
        mark = ' data-accent="1"' if acc else ""
        made = o.get("parts") or spec.get("shapes", {}).get(shape) or LIBRARY.get(shape)
        if made:
            g = compose(made, x, y, w, d, h, tn, acc, mark)
        elif shape == "cylinder":
            g = cylinder(x, y, w, d, h, tones, edge, mark)
        elif shape == "stack":  # three thin plates
            g, ph = [], h / 3.6
            for k in range(3):
                g += box_faces(x, y, w, d, k * ph * 1.2, ph, tones, edge, mark if k == 2 else "")
        elif shape == "server":  # a rack unit: slots across both visible faces, one status light
            g = box_faces(x, y, w, d, 0, h, tones, edge, mark)
            slot = c["accent-ink"] if acc else tn.edge
            n_slots = max(2, round(h / 0.4))
            for k in range(1, n_slots):
                zz = h * k / n_slots
                (ax_, ay_), (bx_, by_), (cx_, cy_) = (
                    P(x, y + d, zz),
                    P(x + w, y + d, zz),
                    P(x + w, y, zz),
                )
                g.append(
                    f'<path d="M{ax_:.1f},{ay_:.1f} L{bx_:.1f},{by_:.1f} L{cx_:.1f},{cy_:.1f}" fill="none" stroke="{slot}" stroke-width="1"/>'
                )
            lx_, ly_ = P(x + 0.3, y + d, h - 0.2)
            g.append(
                f'<circle cx="{lx_:.1f}" cy="{ly_:.1f}" r="3" fill="{c["accent-ink"] if acc else c["badge"]}"/>'
            )
        elif (
            shape == "screen"
        ):  # an upright panel on a small foot, its face towards the viewer's left
            t0 = 0.3
            yc = y + d / 2 - t0 / 2
            g = box_faces(x + w * 0.3, yc - 0.25, w * 0.4, 0.8, 0, 0.12, tones, edge)
            g += box_faces(x, yc, w, t0, 0.12, h, tones, edge, mark)
            ins = 0.16
            pane = [
                P(x + ins, yc + t0, 0.12 + h - ins),
                P(x + w - ins, yc + t0, 0.12 + h - ins),
                P(x + w - ins, yc + t0, 0.12 + ins),
                P(x + ins, yc + t0, 0.12 + ins),
            ]
            g.append(poly(pane, c["accent-ink"] if acc else c["canvas"], edge))
        elif shape == "person":  # a pawn: a short round body and a head
            g = cylinder(x + w * 0.25, y + d * 0.25, w * 0.5, d * 0.5, h * 0.6, tones, edge, mark)
            hx, hy = P(x + w / 2, y + d / 2, h * 0.6)
            hr = min(w, d) * U * 0.2
            g.append(
                f'<circle cx="{hx:.1f}" cy="{hy - hr * 0.9:.1f}" r="{hr:.1f}" fill="{tones[0]}" stroke="{edge}" stroke-width="1"/>'
            )
        elif shape == "cubes":  # a cluster of four small blocks of different heights
            g, sw_, sd_ = [], w * 0.44, d * 0.44
            quads = zip(((0, 0), (1, 0), (0, 1), (1, 1)), (1.0, 0.55, 0.75, 0.4), strict=True)
            for (qx, qy), hk in sorted(quads, key=lambda q: q[0][0] + q[0][1]):
                g += box_faces(
                    x + qx * (w - sw_),
                    y + qy * (d - sd_),
                    sw_,
                    sd_,
                    0,
                    h * hk,
                    tones,
                    edge,
                    mark if (qx, qy) == (0, 0) else "",
                )
        else:
            g = box_faces(x, y, w, d, 0, 0.3 if shape == "slab" else h, tones, edge, mark)
        ztop = {
            "slab": 0.3,
            "stack": h / 3.6 * 3.4,
            "screen": 0.12,
            "person": 0.2,
            "cubes": h * 0.4,
        }.get(shape, h)
        if o.get("icon") and shape in ("box", "slab", "stack", "server"):
            g.append(top_icon(o["icon"], x, y, w, d, ztop, c["accent-ink"] if acc else c["icon"]))
        fx, fy = P(x1, y1, 0)
        if shape == "cylinder":  # label under the round base, not the square footprint's corner
            fx, fy = P(x + w / 2, y + d / 2, 0)
            fy += min(w, d) / 2 * U * math.sqrt(2) * 0.46
        g.append(text(fx, fy + 28, o["label"], 20, c["ink"], max(600, ty["label-weight"])))
        lw = text_w(o["label"], 20, True)
        if o.get("detail"):
            g.append(text(fx, fy + 50, o["detail"], 17, c["muted"], 400, "middle", small))
            lw = max(lw, text_w(o["detail"], 17))
        pts += [
            P(x, y, ztop),
            P(x1, y, ztop),
            P(x, y1, ztop),
            (fx - lw / 2, fy + 58),
            (fx + lw / 2, fy + 58),
            P(x, y1),
            P(x1, y),
        ]
        hmax = h  # silhouette: the footprint at the ground and at full height
        hulls.append(
            (
                o["id"],
                rank[o["id"]],
                [P(x, y1), P(x1, y1), P(x1, y), P(x1, y, hmax), P(x, y, hmax), P(x, y1, hmax)],
            )
        )
        labels.append(
            (
                o["id"],
                rank[o["id"]],
                [
                    (fx + k * lw / 2, fy + dy)
                    for k in (-1, 0, 1)
                    for dy in (12, 30, 52 if o.get("detail") else 30)
                ],
            )
        )
        ins = [lp for lp in link_parts if f'data-to="{escape(o["id"])}"' in lp]
        parts.append(
            f'<g data-step="{step + rank[o["id"]]}" data-kind="node" data-id="{escape(o["id"])}">{"".join(g)}</g>'
        )
        for lp in ins:  # a link arrives with its target
            parts.insert(
                len(parts) - 1, f'<g data-step="{step + rank[o["id"]]}" data-kind="edge">{lp}</g>'
            )
    for lid, lrank, probe in labels:  # an object drawn later must not sit on an earlier label
        for hid, hrank, hull in hulls:
            if hrank > lrank and any(inside(px, py, hull) for px, py in probe):
                err(
                    f"object {hid!r} covers the label of {lid!r} — move {hid!r} at least 2 grid units further along x or y"
                )
    for src, dst, route in routes:  # a link must not run through a label either
        for a, b in itertools.pairwise(route):
            for k in range(13):
                sx, sy = P(a[0] + (b[0] - a[0]) * k / 12, a[1] + (b[1] - a[1]) * k / 12)
                hit = next(
                    (
                        lid
                        for lid, _, pr in labels
                        if pr[0][0] - 4 <= sx <= pr[-1][0] + 4
                        and pr[0][1] - 14 <= sy <= pr[-1][1] + 6
                    ),
                    None,
                )
                if hit:
                    err(
                        f"the link {src!r} -> {dst!r} runs through the label of {hit!r} — shorten that label or "
                        f"leave one more grid unit between {src!r} and {dst!r}"
                    )
                    break
            else:
                continue
            break
    # links lie on the ground: emit them before every object so objects cover them
    edges = [p for p in parts if 'data-kind="edge"' in p]
    rest = [p for p in parts if 'data-kind="edge"' not in p]
    groups = [p for p in rest if 'data-kind="group"' in p]
    nodes = [p for p in rest if 'data-kind="node"' in p]
    return groups + edges + nodes, pts


def stack(spec: dict, t: dict, tn: Tones) -> tuple[list[str], list[tuple[float, float]]]:
    c, ty = t["color"], t["type"]
    small = ty["mono"] if ty["small-family"] == "mono" else None
    layers = spec["layers"]
    w = d = 4.0
    gap, th = 1.9, 0.42
    parts, pts = [], []
    lx = P(w, 0)[0] + 70
    for i, lay in enumerate(layers):
        z = i * gap
        acc = bool(lay.get("accent"))
        plain = tn.plain if i % 2 == 0 or tn.style != "solid" else tn.zone
        tones = tn.accent if acc else plain
        edge = mix(tones[2], c["ink"], 0.25) if acc else tn.edge
        g = box_faces(0, 0, w, d, z, th, tones, edge, ' data-accent="1"' if acc else "")
        if spec.get("labels") == "face":  # the name lies on the slab, as if printed on it
            # along the front-left edge: the strip the slab above never covers
            fx, fy = P(w / 2, d - 0.62, z + th)
            ink_ = c["accent-ink"] if acc else (c["canvas"] if tn.style == "ink" else c["ink"])
            a_, b_, c2, d2 = 0.8944, 0.4472, -0.8944, 0.4472
            e_, f_ = (
                fx - (a_ * fx + c2 * fy),
                fy - (b_ * fx + d2 * fy),
            )  # rotate about the anchor itself
            g.append(
                f'<text transform="matrix({a_},{b_},{c2},{d2},{e_:.1f},{f_:.1f})" x="{fx:.1f}" y="{fy + 7:.1f}" font-size="21" '
                f'fill="{ink_}" text-anchor="middle" font-weight="700" letter-spacing="1.5" data-role="token">'
                f"{escape(lay['label'].upper())}</text>"
            )
        rx, ry = P(w, 0, z + th / 2)
        ty_ = ry + 5
        g.append(
            f'<path d="M{rx + 6:.1f},{ry:.1f} H{lx - 10:.1f}" stroke="{c["line"]}" stroke-width="1.5" data-draw="1"/>'
        )
        g.append(f'<circle cx="{rx + 6:.1f}" cy="{ry:.1f}" r="3" fill="{c["line"]}"/>')
        face = spec.get("labels") == "face"
        tw = 0.0
        if not face:
            g.append(
                text(lx, ty_, lay["label"], 22, c["ink"], max(600, ty["label-weight"]), "start")
            )
            tw = text_w(lay["label"], 22, True)
        if lay.get("detail"):
            dy = ty_ + (0 if face else 25)
            g.append(
                text(
                    lx,
                    dy,
                    lay["detail"],
                    19 if face else 17,
                    c["ink" if face else "muted"],
                    400,
                    "start",
                    small,
                )
            )
            tw = max(tw, text_w(lay["detail"], 19 if face else 17))
        pts += [P(0, 0, z + th), P(0, d, z), P(w, d, z), (lx + tw, ty_ + 32), (lx, ty_ - 22)]
        parts.append(f'<g data-step="{i + 1}" data-kind="node">{"".join(g)}</g>')
    return parts, pts


def render(spec: dict, t: dict) -> str:
    c = t["color"]
    tn = Tones(t, spec.get("style", "solid"))
    if spec.get("kind") == "bars":
        spec = bars_to_scene(spec)
    parts, pts = (stack if spec.get("kind") == "stack" else scene)(spec, t, tn)
    if (
        spec.get("grid") and spec.get("kind", "scene") == "scene"
    ):  # a dotted ground, drawn under everything
        ext = [(o["at"], o.get("size", [2, 2])) for o in spec["objects"]] + [
            (z["at"], z["size"]) for z in spec.get("zones", [])
        ]
        # dots only within two units of something drawn: a ground that hugs the scene instead
        # of a full diamond that dwarfs it
        rects = [(a[0], a[1], a[0] + sz[0], a[1] + sz[1]) for a, sz in ext]
        span = range(int(min(r[0] for r in rects)) - 2, int(max(r[2] for r in rects)) + 3)
        spanj = range(int(min(r[1] for r in rects)) - 2, int(max(r[3] for r in rects)) + 3)
        dots = [
            (i, j)
            for i in span
            for j in spanj
            if any(
                max(x0 - i, i - x1, 0) <= 2 and max(y0 - j, j - y1, 0) <= 2
                for x0, y0, x1, y1 in rects
            )
        ]
        d_ = "".join(f"M{P(i, j)[0]:.1f},{P(i, j)[1]:.1f}h0" for i, j in dots)
        parts.insert(
            0,
            f'<path d="{d_}" fill="none" stroke="{mix(c["canvas"], c["ink"], 0.3)}" stroke-width="3" stroke-linecap="round"/>',
        )
        pts += [P(i, j) for i, j in dots]
    m = t["space"]["margin"] * 0.75
    x0, y0 = min(p[0] for p in pts) - m, min(p[1] for p in pts) - m
    x1, y1 = max(p[0] for p in pts) + m, max(p[1] for p in pts) + m
    W, H = x1 - x0, y1 - y0
    font = escape(t["type"]["sans"], {'"': "&quot;"})
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.0f} {H:.0f}" width="{W:.0f}" height="{H:.0f}" '
        f'font-family="{font}" data-design-system="{escape(t["name"])}" data-inline="1" data-motion="drop">\n'
        f"<title>{escape(spec['title'])}</title><desc>{escape(spec.get('subtitle') or spec['title'])}</desc>\n"
        f'<defs><marker id="iso-arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="8" markerHeight="8" '
        f'markerUnits="userSpaceOnUse" orient="auto"><path d="M1,1 L9,5 L1,9" fill="none" stroke="{c["line"]}" '
        f'stroke-width="1.6" stroke-linejoin="round"/></marker></defs>\n'
        f'<rect width="{W:.0f}" height="{H:.0f}" fill="{c["canvas"]}"/>\n'
        f'<g transform="translate({-x0:.1f},{-y0:.1f})">\n' + "\n".join(parts) + "\n</g>\n</svg>\n"
    )


SAMPLES = {
    "scene": {
        "title": "Every client query crosses one gateway",
        "kind": "scene",
        "zones": [{"label": "Subgraphs", "at": [10, 0], "size": [4, 12]}],
        "objects": [
            {"id": "app", "label": "Client app", "at": [0, 5], "icon": "phone"},
            {
                "id": "gw",
                "label": "Gateway",
                "detail": "auth, query plan",
                "at": [4, 5],
                "height": 1.6,
                "icon": "shield",
                "accent": True,
            },
            {"id": "products", "label": "Products", "at": [11, 1], "icon": "package"},
            {"id": "orders", "label": "Orders", "at": [11, 5], "icon": "table"},
            {"id": "search", "label": "Search", "at": [11, 9], "icon": "search"},
            {"id": "db", "label": "Postgres", "at": [17, 5], "shape": "cylinder", "height": 1.4},
        ],
        "links": [
            {"from": "app", "to": "gw"},
            {"from": "gw", "to": "products"},
            {"from": "gw", "to": "orders"},
            {"from": "gw", "to": "search"},
            {"from": "orders", "to": "db"},
        ],
    },
    "office": {
        "title": "A request leaves a laptop and lands in the rack",
        "kind": "scene",
        "style": "line",
        "grid": True,
        "objects": [
            {"id": "user", "label": "Developer", "at": [0, 4], "shape": "person", "height": 1.6},
            {"id": "laptop", "label": "Client", "at": [4, 4], "shape": "screen", "height": 1.5},
            {
                "id": "gw",
                "label": "Gateway",
                "detail": "one query in",
                "at": [8, 4],
                "height": 1.4,
                "icon": "shield",
                "accent": True,
            },
            {"id": "rack", "label": "Subgraphs", "at": [12, 4], "shape": "server", "height": 2.4},
            {"id": "jobs", "label": "Workers", "at": [8, 9], "shape": "cubes", "height": 1.8},
            {"id": "db", "label": "Postgres", "at": [16, 4], "shape": "cylinder", "height": 1.4},
        ],
        "links": [
            {"from": "user", "to": "laptop"},
            {"from": "laptop", "to": "gw"},
            {"from": "gw", "to": "rack"},
            {"from": "gw", "to": "jobs", "dashed": True},
            {"from": "rack", "to": "db"},
        ],
    },
    "stack": {
        "title": "Every request crosses the gateway layer",
        "kind": "stack",
        "layers": [
            {"label": "Data", "detail": "Postgres, search index"},
            {"label": "Subgraphs", "detail": "one team per domain"},
            {"label": "Gateway", "detail": "auth, persisted queries", "accent": True},
            {"label": "Edge", "detail": "CDN, WAF, rate limits"},
        ],
    },
}


SAMPLES["bars"] = {
    "title": "Products is the busiest subgraph",
    "kind": "bars",
    "grid": True,
    "items": [
        {"label": "Products", "value": 4100, "display": "4.1k req/min", "accent": True},
        {"label": "Orders", "value": 2600, "display": "2.6k req/min"},
        {"label": "Search", "value": 1700, "display": "1.7k req/min"},
        {"label": "Reviews", "value": 800, "display": "0.8k req/min"},
    ],
}
SAMPLES["campus"] = {
    "title": "Orders travel from the shop through the gateway to the warehouse",
    "kind": "scene",
    "grid": True,
    "objects": [
        {"id": "team", "label": "Customers", "at": [0, 5], "shape": "team", "height": 1.6},
        {"id": "shop", "label": "Storefront", "at": [4, 5], "shape": "shop", "height": 1.8},
        {
            "id": "gw",
            "label": "Gateway",
            "detail": "one schema",
            "at": [8, 5],
            "shape": "gateway",
            "height": 2,
            "accent": True,
        },
        {
            "id": "db",
            "label": "Orders DB",
            "at": [8, 0],
            "shape": "database",
            "height": 1.8,
        },
        {"id": "wh", "label": "Warehouse", "at": [12, 5], "shape": "warehouse", "height": 1.8},
        {"id": "truck", "label": "Delivery", "at": [16, 5], "shape": "truck", "height": 1.4},
        # an object can bring its own parts: a tank on a plinth
        {
            "id": "tank",
            "label": "Event log",
            "at": [8, 10],
            "height": 1.8,
            "parts": [
                {"prim": "prism", "at": [0, 0, 0], "size": [1, 1, 0.15]},
                {"prim": "cyl", "at": [0.1, 0.1, 0.15], "size": [0.8, 0.8, 0.6]},
                {"prim": "cyl", "at": [0.1, 0.1, 0.75], "size": [0.8, 0.8, 0.25], "r1": 0.3},
            ],
        },
    ],
    "links": [
        {"from": "team", "to": "shop"},
        {"from": "shop", "to": "gw"},
        {"from": "gw", "to": "db"},
        {"from": "gw", "to": "wh"},
        {"from": "wh", "to": "truck"},
        {"from": "gw", "to": "tank", "dashed": True},
    ],
}


def self_test() -> int:
    global errors
    for theme in (None, "coral", "midnight", "paper-line", "wave-light"):
        for name, sample in SAMPLES.items():
            errors = []
            assert validate(sample), (name, errors)
            svg = render(sample, dt.load(theme))
            assert not errors, (name, errors)
            ET.fromstring(svg)  # noqa: S314 - our own generated markup
            assert svg.count('data-kind="node"') == len(
                sample.get("objects") or sample.get("layers") or sample["items"]
            ), name
            assert "data-accent" in svg and "<title>" in svg
    errors = []  # an object placed in front of another's label is refused at render time
    cov = json.loads(json.dumps(SAMPLES["office"]))
    cov["objects"][4]["at"] = [12, 8]
    assert validate(cov)
    render(cov, dt.load(None))
    assert any("covers the label" in e for e in errors), errors
    errors = []
    bad = json.loads(json.dumps(SAMPLES["scene"]))
    bad["objects"][1]["at"] = [0, 4]
    assert not validate(bad) and any("overlap" in e for e in errors), errors
    errors = []
    for style in ("solid", "line", "ink"):  # every library shape draws in every style
        tn = Tones(dt.load(None), style)
        for name, parts_ in LIBRARY.items():
            assert check_parts(parts_, name), (name, errors)
            body = "".join(compose(parts_, 0, 0, 2, 2, 2, tn, True, ' data-accent="1"'))
            ET.fromstring(f"<g>{body}</g>")  # noqa: S314 - our own generated markup
    # two pillars are painted before the lintel that rests on them, whatever the listing order
    gate = [
        (0, 0.15, 0.74, 1, 0.85, 1),
        (0, 0.25, 0, 0.24, 0.75, 0.74),
        (0.76, 0.25, 0, 1, 0.75, 0.74),
    ]
    assert paint_order(gate)[-1] == 0, paint_order(gate)
    assert (
        not check_parts([{"prim": "prism", "at": [0, 0, 0.5], "size": [1, 1, 0.8]}], "t") and errors
    )
    errors = []
    print("OK: self-test passed")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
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
        return self_test()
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
    if not validate(spec):
        print("\n".join(errors), file=sys.stderr)
        print(f"FAIL: {len(errors)} error(s)")
        return 1
    svg = render(spec, t)
    if errors:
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

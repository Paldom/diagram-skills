#!/usr/bin/env python3
"""iso_orbit.py — the same scene spec as iso_svg.py, as a real 3D view the reader can turn.

Writes one self-contained HTML file (inline SVG + ~100 lines of script, no network, no
dependencies): the scene's solids are kept as 3D geometry and re-projected on every frame, so
dragging, the arrow keys or the slider orbit the camera around it. It turns slowly on its own
until touched; with prefers-reduced-motion it stays still. Colours, fonts and the one accent
come from the design system.

Use iso_svg.py for a figure in an article (a fixed angle, a PNG, an animation); use this when
the reader should look around the scene. Kinds: scene and bars (a stack has one good angle).

Usage:
    python3 iso_orbit.py SPEC.json --out scene.html [--design-system PATH]
    python3 iso_orbit.py --self-test
Exit 1 with ERROR lines on an invalid spec.
"""

from __future__ import annotations

import argparse
import json
import sys
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import design_tokens as dt
import iso_svg

# Shapes iso_svg.py draws by hand, as the same three solids the library uses.
LEGACY = {
    "box": [{"prim": "prism", "at": [0, 0, 0], "size": [1, 1, 1]}],
    "slab": [{"prim": "prism", "at": [0, 0, 0], "size": [1, 1, 1]}],  # height is set to 0.3 below
    "cylinder": [{"prim": "cyl", "at": [0, 0, 0], "size": [1, 1, 1]}],
    "stack": iso_svg.LIBRARY["layers"],
    "server": iso_svg.LIBRARY["rack"],
    "screen": [
        {"prim": "prism", "at": [0.3, 0.3, 0], "size": [0.4, 0.4, 0.08]},
        {"prim": "prism", "at": [0, 0.42, 0.08], "size": [1, 0.16, 0.92]},
    ],
    "person": [
        {"prim": "cyl", "at": [0.25, 0.25, 0], "size": [0.5, 0.5, 0.62], "r1": 0.55},
        {"prim": "sphere", "at": [0.32, 0.32, 0.6], "size": [0.36, 0.36, 0.3]},
    ],
    "cubes": [
        {"prim": "prism", "at": [x, y, 0], "size": [0.44, 0.44, h]}
        for (x, y), h in zip(
            ((0, 0), (0.56, 0), (0, 0.56), (0.56, 0.56)), (1.0, 0.55, 0.75, 0.4), strict=True
        )
    ],
}


def solids(spec: dict, tn: iso_svg.Tones) -> tuple[list[dict], list[dict], list[list]]:
    """Every object as world-space solids, plus its label anchor and the ground links."""
    c = tn.c
    shade = c["ink"] if dt.luminance(c["canvas"]) >= 0.2 else c["canvas"]
    dark = tuple(iso_svg.mix(f, shade, 0.45) for f in tn.plain)
    out, labels, centre = [], [], {}
    for o in spec["objects"]:
        (x, y), (w, d) = o["at"], o.get("size", [2, 2])
        shape = o.get("shape", "box")
        h = 0.3 if shape == "slab" else float(o.get("height", 1))
        parts = (
            o.get("parts")
            or spec.get("shapes", {}).get(shape)
            or iso_svg.LIBRARY.get(shape)
            or LEGACY[shape]
        )
        acc = bool(o.get("accent"))
        flat = []
        for p in parts:
            rp = p.get("repeat")
            for k in range(rp["n"] if rp else 1):
                flat.append(
                    {
                        **p,
                        "at": [a + k * s for a, s in zip(p["at"], rp["step"], strict=True)]
                        if rp
                        else p["at"],
                    }
                )
        has_key = any(p.get("tone") == "key" for p in flat)
        for p in flat:
            tone = p.get("tone")
            lit = acc and (tone == "key" or (not has_key and tone is None))
            tones = (
                tn.accent
                if lit
                else (dark if tone in ("dark", "key") and tn.style == "solid" else tn.plain)
            )
            (ax, ay, az), (sw, sd, sh) = p["at"], p["size"]
            out.append(
                {
                    "k": p["prim"],
                    "b": [x + ax * w, y + ay * d, az * h, sw * w, sd * d, sh * h],
                    "top": p.get("top", [0, 0, 1, 1]),
                    "r": [p.get("r0", 1), p.get("r1", 1)],
                    "lo": tones[2],
                    "hi": tones[0],
                    "edge": iso_svg.mix(tones[2], c["ink"], 0.25) if lit else tn.edge,
                }
            )
        centre[o["id"]] = [x + w / 2, y + d / 2]
        labels.append(
            {"at": [x + w / 2, y + d / 2], "label": o["label"], "detail": o.get("detail", "")}
        )
    links = [
        [centre[ln["from"]], centre[ln["to"]], bool(ln.get("dashed"))]
        for ln in spec.get("links", [])
    ]
    return out, labels, links


SCRIPT = r"""
const D = JSON.parse(document.getElementById('scene').textContent), svg = document.querySelector('svg');
const U = 44, NS = 'http://www.w3.org/2000/svg', g = document.getElementById('world');
const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
let az = 0, auto = !still, drag = null;
const xs = D.solids.flatMap(s => [s.b[0], s.b[0] + s.b[3]]), ys = D.solids.flatMap(s => [s.b[1], s.b[1] + s.b[4]]);
const cx = (Math.min(...xs) + Math.max(...xs)) / 2, cy = (Math.min(...ys) + Math.max(...ys)) / 2;
const rgb = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
const mix = (a, b, k) => 'rgb(' + rgb(a).map((v, i) => Math.round(v + (rgb(b)[i] - v) * k)).join(',') + ')';
function turn(p) {  // rotate about the scene's centre, then the same 2:1 projection as the still figure
  const c = Math.cos(az), s = Math.sin(az), x = p[0] - cx, y = p[1] - cy;
  const X = x * c - y * s, Y = x * s + y * c;
  return {x: (X - Y) * U, y: (X + Y) * U / 2 - p[2] * U, d: X + Y + p[2] * 0.9, w: [X, Y, p[2]]};
}
function faces(s) {
  const [x, y, z, w, d, h] = s.b, out = [];
  if (s.k === 'prism') {
    const t = s.top, b = [[x, y, z], [x + w, y, z], [x + w, y + d, z], [x, y + d, z]];
    const u = [[x + t[0] * w, y + t[1] * d, z + h], [x + t[2] * w, y + t[1] * d, z + h], [x + t[2] * w, y + t[3] * d, z + h], [x + t[0] * w, y + t[3] * d, z + h]];
    for (let i = 0; i < 4; i++) out.push([b[i], b[(i + 1) % 4], u[(i + 1) % 4], u[i]]);
    out.push(b, u);
  } else if (s.k === 'cyl') {
    const n = 20, r = Math.min(w, d) / 2, ox = x + w / 2, oy = y + d / 2, ring = (k, zz) => [...Array(n)].map((_, i) => [ox + r * k * Math.cos(i * 2 * Math.PI / n), oy + r * k * Math.sin(i * 2 * Math.PI / n), zz]);
    const b = ring(s.r[0], z), u = ring(s.r[1], z + h);
    for (let i = 0; i < n; i++) { const q = [b[i], b[(i + 1) % n], u[(i + 1) % n], u[i]]; q.side = true; out.push(q); }
    out.push(b, u);
  }
  return out;
}
function draw() {
  const items = [];
  for (const s of D.solids) {
    const mid = turn([s.b[0] + s.b[3] / 2, s.b[1] + s.b[4] / 2, s.b[2] + s.b[5] / 2]);
    if (s.k === 'sphere') { items.push({d: mid.d, ball: s, mid}); continue; }
    for (const f of faces(s)) {
      const P = f.map(turn), a = P[0].w, b = P[1].w, e = P[P.length - 1].w;
      // the face normal (after the turn) picks its tone, as in the still figure: top lightest,
      // one side mid, the other darkest — never by position
      const v1 = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], v2 = [e[0] - a[0], e[1] - a[1], e[2] - a[2]];
      let n = [v1[1] * v2[2] - v1[2] * v2[1], v1[2] * v2[0] - v1[0] * v2[2], v1[0] * v2[1] - v1[1] * v2[0]];
      const len = Math.hypot(...n) || 1; n = n.map(v => Math.abs(v) / len);
      const fill = mix(s.lo, s.hi, Math.min(1, n[2] * 1.0 + n[1] * 0.55 + n[0] * 0.15));
      items.push({d: P.reduce((t, p) => t + p.d, 0) / P.length + mid.d * 2, pts: P, fill, edge: f.side ? fill : s.edge});
    }
  }
  items.sort((p, q) => p.d - q.d);  // painter's order: far solids first, then far faces
  let h = '';
  for (const l of D.links) {
    const a = turn([...l[0], 0]), b = turn([...l[1], 0]);
    h += `<line x1="${a.x}" y1="${a.y}" x2="${b.x}" y2="${b.y}" stroke="${D.line}" stroke-width="2" ${l[2] ? 'stroke-dasharray="6 6"' : ''}/>`;
  }
  for (const it of items) {
    if (it.ball) { const r = Math.min(it.ball.b[3], it.ball.b[4]) / 2 * U * 1.2; h += `<circle cx="${it.mid.x}" cy="${it.mid.y}" r="${r}" fill="${mix(it.ball.lo, it.ball.hi, .6)}" stroke="${it.ball.edge}"/>`; }
    else h += `<polygon points="${it.pts.map(p => p.x.toFixed(1) + ',' + p.y.toFixed(1)).join(' ')}" fill="${it.fill}" stroke="${it.edge}" stroke-linejoin="round"/>`;
  }
  for (const l of D.labels) {
    const p = turn([...l.at, 0]);
    h += `<text x="${p.x}" y="${p.y + 62}" text-anchor="middle" font-size="20" font-weight="600" fill="${D.ink}" stroke="${D.canvas}" stroke-width="5" paint-order="stroke" stroke-linejoin="round">${l.label}</text>`;
    if (l.detail) h += `<text x="${p.x}" y="${p.y + 84}" text-anchor="middle" font-size="16" fill="${D.muted}" stroke="${D.canvas}" stroke-width="5" paint-order="stroke" stroke-linejoin="round">${l.detail}</text>`;
  }
  g.innerHTML = h;
}
const slider = document.getElementById('az');
function set(v) { az = v; slider.value = String(Math.round(((v * 180 / Math.PI) % 360 + 360) % 360)); draw(); }
slider.addEventListener('input', () => { auto = false; az = slider.value * Math.PI / 180; draw(); });
svg.addEventListener('pointerdown', e => { auto = false; drag = {x: e.clientX, az}; svg.setPointerCapture(e.pointerId); });
svg.addEventListener('pointermove', e => { if (drag) set(drag.az + (e.clientX - drag.x) * 0.008); });
svg.addEventListener('pointerup', () => { drag = null; });
svg.addEventListener('keydown', e => { if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') { auto = false; set(az + (e.key === 'ArrowLeft' ? -0.12 : 0.12)); } });
(function tick() { if (auto) set(az + 0.004); requestAnimationFrame(tick); })();
draw();
"""


def render(spec: dict, t: dict) -> str:
    c = t["color"]
    if spec.get("kind") == "bars":
        spec = iso_svg.bars_to_scene(spec)
    tn = iso_svg.Tones(t, spec.get("style", "solid"))
    sol, labels, links = solids(spec, tn)
    for lb in labels:  # labels are written into the page by the script: escape them here
        lb["label"], lb["detail"] = escape(lb["label"]), escape(lb["detail"])
    span = max(
        max(s["b"][0] + s["b"][3] for s in sol) - min(s["b"][0] for s in sol),
        max(s["b"][1] + s["b"][4] for s in sol) - min(s["b"][1] for s in sol),
    )
    half = (span * 0.75 + 3) * iso_svg.U  # the widest the turning scene gets, plus room for labels
    top = max(s["b"][2] + s["b"][5] for s in sol) * iso_svg.U + half / 2 + 20
    data = json.dumps(
        {
            "solids": sol,
            "labels": labels,
            "links": links,
            "ink": c["ink"],
            "canvas": c["canvas"],
            "muted": c["muted"],
            "line": c["line"],
        }
    ).replace("</", "<\\/")
    title = escape(spec["title"])
    font = t["type"]["sans"].replace("<", "").replace("}", "")  # goes into CSS, not an attribute
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<style>
body{{margin:0;background:{c["canvas"]};color:{c["ink"]};font-family:{font};display:grid;place-items:center;min-height:100vh}}
figure{{margin:0;width:min(100vw,1200px)}}
svg{{width:100%;height:auto;display:block;touch-action:none;cursor:grab;font-family:{font}}}
svg:focus-visible,input:focus-visible{{outline:2px solid {c["ink"]};outline-offset:2px}}
figcaption{{display:flex;gap:16px;align-items:center;padding:8px 24px 24px;color:{c["muted"]};font-size:16px}}
input{{flex:1;accent-color:{c["ink"]}}}
</style></head><body>
<figure>
<svg viewBox="{-half:.0f} {-top:.0f} {2 * half:.0f} {top + half / 2 + 110:.0f}" role="img" aria-label="{title}" tabindex="0" data-design-system="{escape(t["name"])}"><g id="world"></g></svg>
<figcaption><label for="az">Turn</label><input id="az" type="range" min="0" max="359" value="0" aria-label="Turn the scene, in degrees"><span>drag, or use the arrow keys</span></figcaption>
</figure>
<script type="application/json" id="scene">{data}</script>
<script>{SCRIPT}</script>
</body></html>
"""


def self_test() -> int:
    for theme in (None, "coral", "midnight"):
        for name in ("scene", "office", "campus", "bars"):
            iso_svg.errors.clear()
            spec = iso_svg.SAMPLES[name]
            assert iso_svg.validate(spec), (name, iso_svg.errors)
            html = render(spec, dt.load(theme))
            data = json.loads(
                html.split('id="scene">')[1].split("</script>")[0].replace("<\\/", "</")
            )
            n = len(spec.get("objects") or spec["items"])
            assert len(data["labels"]) == n and len(data["solids"]) >= n, name
            assert (
                "http://" not in html.replace("http://www.w3.org", "") and "https://" not in html
            ), "no network"
    iso_svg.errors.clear()
    evil = json.loads(json.dumps(iso_svg.SAMPLES["scene"]))
    evil["objects"][0]["label"] = "<img src=x>"
    assert "<img" not in render(evil, dt.load(None)), "labels must be escaped"
    assert set(LEGACY) == set(iso_svg.SHAPES), "every hand-drawn shape needs its solids"
    print("OK: self-test passed")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("spec", nargs="?", type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--design-system", default=None)
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if not a.spec or not a.out:
        ap.error("SPEC and --out are required")
    try:
        spec = json.loads(a.spec.read_text(encoding="utf-8"))
        t = dt.load(a.design_system)
    except (OSError, ValueError, dt.TokenError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    if not iso_svg.validate(spec) or spec.get("kind") == "stack":
        msgs = iso_svg.errors or ["ERROR: a stack has one good angle — draw it with iso_svg.py"]
        print("\n".join(msgs), file=sys.stderr)
        print(f"FAIL: {len(msgs)} error(s)")
        return 1
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(render(spec, t), encoding="utf-8")
    print(f"OK: wrote {a.out} (design system: {t['name']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())

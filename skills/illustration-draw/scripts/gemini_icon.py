#!/usr/bin/env python3
"""gemini_icon.py — optional: generate a 3D line-art icon with a Gemini image model.

The procedural icons in icons.py are the default and the consistency
guarantee. Use this only for a subject icons.py does not cover (a product, a
mascot, a hero illustration). It builds the prompt from the active design
system (ink colour, canvas, stroke, isometric vs flat line) so the result
matches the rest of the diagram, then calls the Gemini API.

Needs network and a key, so it runs only with --allow-network:
    export GEMINI_API_KEY="..."   # https://aistudio.google.com/apikey ; never commit it

Usage:
    python3 gemini_icon.py "a vector database" --out db.jpg --allow-network
        [--model gemini-3-pro-image] [--design-system PATH] [--size 1K]
    python3 gemini_icon.py "requests flowing through one API gateway" --kind illustration --out hero.jpg --allow-network
    python3 gemini_icon.py "a database" --kind render --out db.jpg --allow-network [--light studio|rim|top]
    python3 gemini_icon.py "an API gateway between apps and services" --kind render-scene --out hero.jpg --allow-network
    python3 gemini_icon.py "a vector database" --print-prompt
    python3 gemini_icon.py --self-test

Kinds: icon and illustration are flat line art that matches the diagrams; render (one object)
and render-scene (a wide scene) are rendered 3D images in one material, soft matte clay, lit
with --light studio | rim | top, in the theme's palette — hero art or object illustrations to
place beside a diagram, never a diagram themselves.

Models: gemini-3-pro-image (Nano Banana Pro, best line quality),
gemini-3.1-flash-image (Nano Banana 2, faster/cheaper). Every image carries
Google's SynthID watermark. The API returns JPEG only; the image is raster: place it with <image> only in
HTML/slide output — svg_lint rejects rasters inside the static SVG subset, by
design. Exit 1 on any failure; the key is never printed.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import design_tokens as dt  # noqa: E402

ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/interactions"
MODELS = ("gemini-3-pro-image", "gemini-3.1-flash-image", "gemini-3.1-flash-lite-image")


# One material, so every render belongs to the same family: soft matte clay.
CLAY = (
    "soft matte clay with smooth, even surfaces and gently rounded edges, like a clean "
    "clay-render product shot: no fingerprints or lumps, no gloss, no glass, no metal, no transparency"
)
LIGHTS = {
    "studio": "soft diffused studio lighting from the upper left, a gentle contact shadow under the object",
    "rim": "a soft key light from the front and a brighter rim light from behind that outlines the form",
    "top": "a single soft top light with a short shadow directly beneath, calm and even",
}


def prompt_for(subject: str, t: dict, kind: str = "icon", light: str = "studio") -> str:
    c, ic = t["color"], t["icon"]
    if kind in (
        "render",
        "render-scene",
    ):  # a rendered 3D image: clay, real light, the theme's palette
        what = (
            f"A wide rendered 3D scene of {subject}: 4 to 6 simple objects arranged with clear space between them and ONE focal object"
            if kind == "render-scene"
            else f"A single rendered 3D object: {subject}, three-quarter view from slightly above, centered with generous padding"
        )
        return (
            f"{what}. Material: {CLAY}. Lighting: {LIGHTS[light]}. "
            f"Palette: neutral {c['surface']} for the forms, the focal part in {c['accent']}, small details in {c['ink']}, "
            f"on a plain seamless {c['canvas']} backdrop. Minimalist product-render look with simple geometric shapes, "
            f"physically plausible shading and soft shadows, shallow perspective. No text, no letters, no logos, no people, "
            f"no UI screens, no busy background, no extra props."
        )
    if kind == "illustration":
        return (
            f"A wide minimalist technical illustration of {subject}: isometric 3D line art "
            f"with 6 to 8 simple objects and ONE clear focal object, joined by single thin "
            f"connector lines. Uniform 2 px monoline strokes in {c['ink']}, flat {c['surface']} "
            f"faces, only the focal object filled with {c['accent']}. No miniature screens or "
            f"dashboards, no repeated rails or trusses, no bundled cables, no shading, no "
            f"gradients, no shadows, no people, no text, no logos. Plain flat {c['canvas']} "
            f"background with generous empty space, like an architect's line drawing."
        )
    view = (
        "isometric 3D line art, 30-degree axes, the object seen from above-front"
        if ic["style"] == "isometric-line"
        else "3D-feeling outline icon, slight three-quarter view"
    )
    return (
        f"A single icon of {subject}. Style: {view}; uniform monoline stroke in {c['ink']} of "
        f"about {ic['stroke'] * 2:.0f} px at 1024 px, rounded caps and joins, no fill except a "
        f"flat {c['surface']} on the faces, no shading, no gradient, no shadow, no text, no "
        f"logo. Centered with generous padding on a plain flat {c['canvas']} background. "
        "Minimalist technical-illustration look, like a line-art icon set; crisp vector-like "
        "edges."
    )


def generate(
    subject: str,
    t: dict,
    model: str,
    size: str,
    kind: str = "icon",
    light: str = "studio",
) -> bytes:
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        raise RuntimeError(
            "GEMINI_API_KEY is not set — create a key at https://aistudio.google.com/apikey and "
            "`export GEMINI_API_KEY=...` in your shell profile (never commit it)"
        )
    body = {
        "model": model,
        "input": [{"type": "text", "text": prompt_for(subject, t, kind, light)}],
        "response_format": {
            "type": "image",
            "mime_type": "image/jpeg",  # the only format the API returns (2026-09)
            "aspect_ratio": "16:9" if kind in ("illustration", "render-scene") else "1:1",
            "image_size": size,
        },
    }
    req = urllib.request.Request(  # noqa: S310 - fixed https endpoint above
        ENDPOINT,
        data=json.dumps(body).encode(),
        headers={"x-goog-api-key": key, "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=180) as r:  # noqa: S310 - fixed https endpoint
            data = json.load(r)
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode(errors="replace")[:300]
        raise RuntimeError(f"Gemini API HTTP {exc.code}: {detail}") from None
    except urllib.error.URLError as exc:
        raise RuntimeError(f"cannot reach the Gemini API: {exc.reason}") from None
    img = find_image(data)
    if not img:
        raise RuntimeError("the response carried no image (blocked prompt or quota?)")
    return base64.b64decode(img)


def find_image(data) -> str | None:
    """The base64 image, wherever this API version nests it: steps[].content[] items of
    type "image" (2026-09), or the older output_image.data."""
    if isinstance(data, dict):
        if data.get("type") == "image" and isinstance(data.get("data"), str):
            return data["data"]
        if isinstance(data.get("output_image"), dict) and data["output_image"].get("data"):
            return data["output_image"]["data"]
        for v in data.values():
            hit = find_image(v)
            if hit:
                return hit
    elif isinstance(data, list):
        for v in data:
            hit = find_image(v)
            if hit:
                return hit
    return None


def self_test() -> int:
    t = dt.load(None)
    p = prompt_for("a database", t)
    assert t["color"]["ink"] in p and "no text" in p
    assert "wide" in prompt_for("a gateway", t, "illustration")
    r = prompt_for("a database", t, "render", "rim")
    assert "clay" in r and "rim light" in r and t["color"]["accent"] in r and "No text" in r
    assert "scene" in prompt_for("an API platform", t, "render-scene")
    assert find_image({"outputs": [{"output_image": {"data": "QQ=="}}]}) == "QQ=="
    assert find_image({"x": 1}) is None
    shape = {
        "steps": [
            {"type": "thought", "signature": "x"},
            {"content": [{"type": "image", "data": "Qg=="}]},
        ]
    }
    assert find_image(shape) == "Qg=="
    print("OK: self-test passed")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("subject", nargs="?")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--model", default=MODELS[0], choices=MODELS)
    ap.add_argument("--size", default="1K", choices=["1K", "2K", "4K"])
    ap.add_argument("--design-system", default=None)
    ap.add_argument(
        "--kind", choices=["icon", "illustration", "render", "render-scene"], default="icon"
    )
    ap.add_argument(
        "--light", choices=sorted(LIGHTS), default="studio", help="render kinds: the lighting"
    )
    ap.add_argument("--allow-network", action="store_true")
    ap.add_argument("--print-prompt", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if not a.subject:
        ap.error("a subject is required")
    try:
        t = dt.load(a.design_system)
        if a.print_prompt:
            print(prompt_for(a.subject, t, a.kind, a.light))
            return 0
        if not a.allow_network:
            raise RuntimeError("calling the Gemini API needs --allow-network (it sends the prompt)")
        if not a.out:
            raise RuntimeError("--out is required")
        png = generate(a.subject, t, a.model, a.size, a.kind, a.light)
    except (RuntimeError, dt.TokenError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    out = a.out if a.out.suffix.lower() in (".jpg", ".jpeg") else a.out.with_suffix(".jpg")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(png)
    print(f"OK: wrote {out} ({len(png) / 1024:.0f} KB JPEG, {a.model}, SynthID-watermarked)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

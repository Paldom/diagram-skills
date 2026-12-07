# Spec options, card anatomy, and generated visuals

Loaded on demand from `SKILL.md`. Everything here is optional; `build_svg.py --schema` prints the exact shape.

## Card anatomy and spec options

Every card uses one lockup: step number top-left (a badge on icon-less themes),
icon top-right, label and detail anchored bottom-left, one label size per row.
Figures are always inline: `title` and `subtitle` become `<title>`/`<desc>`,
never drawn (top-level `eyebrow`, `footer` and `show_title` are rejected).
Optional spec keys: `numbered` (step numbers, default on for `flow`), `layout: "bus"` for `hub`
(a horizontal bar with stops above and below — use it for buses, queues,
platforms), `takeaway` (the conclusion as a ruled sentence under the figure; `takeaway_style: "band"` draws it as a full-width ink bar instead), item
`chips` (up to 3 mono identifiers such as `main` or `dev → stg → prod`).
Tiered comparisons: per column `badge` (S/M/L) and `eyebrow` ("Ships in
days"). `matrix` is a ruled table: 2–4 `rows`, each a `header` and 1–4
`cells` (`label`, `detail`, one `accent` fill; no card chrome). The highlight
is whatever the design system says: a yellow card in Studio, an inverted card
in paper-line, coral and studio-ink, a bright green card in wave, an indigo card
in wave-light.

## Relation-first archetypes (v8)

Pick by the relation the takeaway states. `build_svg.py --sample` is not
needed: every shape below has a working sample in `SAMPLES` (print one with
`python3 -c 'import build_svg, json; print(json.dumps(build_svg.SAMPLES["cycle"]))'`).

| Archetype | Shape of the spec |
| --- | --- |
| `cycle` | `items` 3–6 (`label`, `detail`, one `accent`), optional `center`; arcs run clockwise and the last returns to the first |
| `before_after` | `before` / `after` headings, `pairs` 2–6 `{before, after, before_detail?, after_detail?, accent?}` — old cards quiet, new cards on the surface |
| `swimlane` | `lanes` 2–4 names, `steps` 3–8 in order `{label, lane, detail?, accent?}` — same lane moves right, a hand-off drops in the same column |
| `decision` | `root` `{question, branches: [{label, to}]}` down to leaves `{answer, detail?, accent?}` (≤ 4 levels, ≤ 7 answers) |
| `tree` | `root` `{label, detail?, accent?, children}` (≤ 4 levels, ≤ 5 children each, ≤ 7 leaves) |
| `quadrant` | `axes {x: [low, high], y: [low, high]}`, optional `quadrants` (4 corner names), `points` 3–10 `{label, x, y, accent?}` with x, y in 0–1 |
| `metrics` | `kpis` 1–4 `{label, value, delta?, accent?}` and/or `bars.items` 2–8 `{label, value, display?, accent?}` — only numbers the brief supplies |
| `layers` | `items` 2–5, outermost first; a highlighted ring fills only its label band |

## Variants (v9, opt-in with `"variant"`)

`compare` defaults to `table` and a radial `hub` to `orbit` (picked by the owner in v9); `variant: "cards"` / `"classic"` bring the earlier looks back. The other variants are opt-in.

| Archetype | Variant | What changes |
| --- | --- | --- |
| `compare` | `table` | a table with shared criteria: add `criteria: ["Shape", "Strength", …]` (one per row, ≤ 14 chars); the accent option becomes one lifted column with a check |
| `compare` (tiers) | `steps` | columns climb like a staircase, joined by risers — use when the options are ordered sizes or stages |
| `compare` (tiers) | `cards` | tiers are quiet by default (no header fill, no rules between rows, neutral bullets); `cards` brings the fuller chrome back |
| `hub` | `orbit` | a round hub with stations on a dotted orbit; spokes stop short of the hub |
| `flow` | `note` | the `takeaway` sentence hangs under the highlighted card: the conclusion belongs to that step |
| `flow` | `numerals` | no cards: each step is an open column under a large numeral on one rail; the accent is a bar under the highlighted numeral |
| `flow` | `words` | the steps as words on one baseline joined by arrows, a highlighter behind the key word; for up to four short labels |

## Isometric scenes and exploded stacks (`iso_svg.py`)

2:1 dimetric (ground edges at ±26.57°), one light from the top-left: top face
lightest, left mid, right darkest; labels stay upright. `kind: "scene"` takes
`objects` (`id`, `label`, `detail?`, `at: [x, y]`, `size: [w, d]` default
`[2, 2]`, `height` 0.25–4, `shape`, `icon?`, one `accent`), optional `zones` (flat labelled platforms) and `links` (`from`,
`to`, `dashed?`; they run on the ground, bend with rounded corners in the gap
and stop where the target's top face begins; a link that would run through a
label is an error that says which object to move). Keep 2–7 objects for a spot illustration (12 is the
cap) and at least 2 grid units between them. `kind: "stack"` takes 2–6
`layers`, bottom first, labelled on the right. Objects carry `data-step`, so
`diagram-animate` assembles the scene back to front (entrance `drop`).
`kind: "bars"` is a 3D column chart: 2–6 `items` (`label`, `value`,
`display?`, one `accent`), heights linear from zero, each value printed under
its label.
Looks: `style: "line"` draws a wireframe where the accent is the one filled
object, `style: "ink"` heavy dark slabs; `grid: true` adds a dotted ground that
hugs the scene (dots within two units of an object); on a stack, `labels: "face"` prints each name on its slab (the
detail stays on the leader).
Shapes: `box`, `cylinder`, `slab`, `stack`, `server`, `screen`, `person`,
`cubes`, and a library composed from three solids — infrastructure
(`database`, `bucket`, `queue`, `cache`, `layers`, `container`, `rack`,
`gateway`, `firewall`, `balancer`, `cloud`, `chip`, `model`, `pipeline`,
`vault`), devices (`laptop`, `phone`, `router`, `robot`), people and business
(`team`, `document`, `files`, `building`, `factory`, `shop`, `warehouse`,
`package`, `barchart`, `coins`, `desk`, `truck`, `flag`) and plain solids
(`pyramid`, `cone`, `sphere`, `tree`). When none fits, give the object its own
`parts` (1–12), or name a reusable shape under top-level `shapes: {name:
[parts]}`. A part lives in a 0..1 cube that is scaled to the object's `size`
and `height`:

| Key | Meaning |
| --- | --- |
| `prim` | `prism` (a box), `cyl` (a cylinder) or `sphere` |
| `at`, `size` | `[x, y, z]` and `[w, d, h]` inside the cube; parts touch, never interpenetrate |
| `top` (prism) | the top rectangle `[x0, y0, x1, y1]` within the part: `[0.5, 0.5, 0.5, 0.5]` is a pyramid, `[0, 0.5, 1, 0.5]` a gable roof, `[0, 0, 0, 1]` a ramp |
| `r0`, `r1` (cyl) | bottom and top radius scale: `r1: 0` is a cone |
| `repeat` | `{n: 2–6, step: [dx, dy, dz]}` copies the part |
| `tone` | `key` (takes the accent when the object is the accent), `dark`, `glass` |
| marks on a prism | `lines: n`, `vlines: n`, `windows: [cols, rows]`, `panel: "left" \| "right" \| "top"`, `toplines: n`, `tape: true`, `light: true`, `icon: name` |

Parts are painted back to front automatically. Keep a shape to a handful of
parts: at a 2 × 2 footprint an object is about 100 px wide.
`iso_orbit.py SPEC.json --out scene.html` renders a scene or `bars` spec as a
real 3D view: one self-contained HTML file (inline SVG and script, no
network) whose solids are re-projected as the reader drags, presses the arrow
keys or moves the slider; it turns slowly until touched and stays still under
reduced motion. It keeps the isometric look: the same three tones per face. For materials, lighting or a free camera, route to a
3D engine instead (see `diagram-brief`'s router).

## Infographic blocks (`infographic_svg.py`)

| Kind | Keys | Honesty rule the compiler enforces |
| --- | --- | --- |
| `stat` | `label`, `value` (a string, printed as given), `context?`, `supporting?` ≤ 3 `{value, label, accent?}` | no number is computed or reformatted |
| `pictogram` | `total` 2–100, `filled`, `unit` ("1 icon = 1 team"), `label`, `icon?` | exactly `total` icons, `filled` of them strong; the count is printed |
| `proportion` | `parts` 2–6 `{label, value, accent?}`, `unit?`, `total?` | segment widths are linear; a stated `total` must equal the sum |
| `bars` | `items` 2–8 `{label, value, display?, accent?}` | bars start at zero on one scale |
| `steps` | `items` 2–7 `{label, detail?, accent?}` | — |
| `statrow` | `items` 2–4 `{value, label, accent?}` | big numbers side by side, each under a rule; the accent is a highlighter stripe behind the number (a bar under it on dark-accent themes); a unit after a space ("180 ms") is set smaller |
| `rows` | `items` 2–6 `{label, detail?, value, note?, accent?}` | a claim on the left, the number it earns on the right |
| `cards` | `items` 3–9 `{label, detail?, icon?, accent?}`, `columns?` 2–4 | a numbered concept grid |
| `path` | `items` 3–8 `{label, detail?, accent?}` | a serpentine journey: numbered stops on one rail that turns at each row's end |
| `versus` | `left`, `right`: `{label, headline ≤ 22, sub?, points: 2–5 strings ≤ 38}`; `layout: "cards"` adds a big `value` (≤ 6 chars) per side and an arrow badge | a split panel: dashes on the plain half, accent checks on the inked half |
| `explainer` | `items` 2–6 `{label, detail, icons: 2–4 names, accent?}` | explainer rows: a term, what it means, a small glyph pipeline that shows it |
| `dumbbell` | `from_label`, `to_label`, `unit?`, `items` 2–7 `{label, from, to, accent?}` | before/after dots on one scale that starts at zero; both values printed |
| `radar` | `max`, `axes` 3–8, `series` 1–2 `{label, values}` | every axis shares the 0–`max` scale; every value is printed in a table beside the shape |
| `poster` | `headline` (drawn), `sections` 2–5 blocks with `heading?`, `takeaway?` (one sentence that closes the poster, a ruled sentence like a diagram's; `takeaway_style: "band"` for an ink band), `source?` | at most 2 accents; the source line is drawn |

## More diagram kinds (`diagram_svg.py`)

Same canvas, tokens and CLI as the infographic blocks; each can also be a
poster section. `--sample NAME` prints a working spec.

| Kind | Keys | Rule the compiler enforces |
| --- | --- | --- |
| `sequence` | `participants` 2–5 `{id, label}`, `messages` 2–10 `{from, to, label ≤ 28, reply?, accent?}` | a label must fit between two lifelines; replies are dashed |
| `gantt` | `scale` 2–12 column names, `bars` 2–9 `{label, start, end, accent?}` in column units, `milestones?` ≤ 3 `{label, at}` | `start < end ≤ len(scale)` |
| `line` | `x` 2–24 labels, `series` 1–3 `{label, values, accent?}`, `unit?` | the y axis starts at zero; end values are printed |
| `venn` | `sets` 2–3 `{label, detail?}`, `overlap` ≤ 28 chars | the overlap is the one accent |
| `funnel` | `items` 2–6 `{label, value, detail?, display?, accent?}`, `unit?` | widths are linear to the values; values must not grow |
| `pyramid` | `items` 2–6 `{label, detail?, accent?}`, apex first | ranks, not data: no numbers implied |
| `spans` | `spans` 2–10 `{label, start, duration, depth? 0–3, accent?}`, `unit?` | one scale from zero to the last end; durations printed |
| `heatmap` | `rows` 2–8, `columns` 2–8, `cells[row][col]` numbers ≥ 0 or true/false, `unit?` | tint is linear from zero to the largest value |
| `kanban` | `columns` 2–5 `{label, cards: 1–5 {label, tag?, accent?}}` | the count per column is printed |
| `journey` | `stages` 3–7 `{label, mood 1–5, detail?, accent?}`, `scale?: [low, high]` | mood is plotted on five fixed levels |
| `state` | `states` 2–7 `{id, label ≤ 12, terminal?, accent?}` in their main order, `transitions` 1–10 `{from, to, label? ≤ 18}` | next-step arrows are straight, forward jumps arc above, ways back arc below (dashed); a transition from a state to itself is a retry loop |
| `mindmap` | `center`, `branches` 3–8 `{label, leaves?: ≤ 4 strings ≤ 18, accent?}` | — |
| `bridge` | `start` and `end` `{label, value}`, `steps` 1–7 `{label, delta, accent?}`, `unit?` | start plus the deltas must equal the stated end; the total never drops below zero |
| `delta` | `items` 2–8 `{label, status: kept \| changed \| removed \| added, to?, accent?}`, `labels?: [before, after]` | — |

A poster is the one standalone format: its `headline` is drawn because it
travels without an article around it. Write "Illustrative numbers" as the
`source` when they are.

## Icons and visuals beyond the built-in set

`icons.py` is the consistency guarantee: same stroke, same grid, recoloured by
the design system. For a subject it lacks, or for a hero image,
`scripts/gemini_icon.py` asks a Gemini image model (`gemini-3-pro-image`, Nano
Banana Pro), prompting with the design system's ink, canvas, accent and icon
style:

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/gemini_icon.py" "a vector database" --out db.jpg --allow-network
python3 "${CLAUDE_SKILL_DIR}/scripts/gemini_icon.py" "requests flowing through one gateway" \
  --kind illustration --out hero.jpg --allow-network --design-system paper-line
```

For a **rendered 3D image** — soft matte clay with real lighting, as hero art
or an object illustration beside a diagram, never as the diagram — use the
render kinds. The prompt takes the theme's canvas, surface, ink and accent:

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/gemini_icon.py" "a database" --kind render \
  --out db.jpg --allow-network --design-system midnight
python3 "${CLAUDE_SKILL_DIR}/scripts/gemini_icon.py" "an API gateway between apps and services" \
  --kind render-scene --light rim --out hero.jpg --allow-network
```

Every render is clay, so a set of them reads as one family; `--light` is
`studio` (default), `rim` or `top`. `render` is one object (1:1),
`render-scene` a wide scene (16:9). A render carries no text and no numbers:
labels and data stay in the compiled diagram next to it.

It needs `GEMINI_API_KEY` (create one at aistudio.google.com/apikey, `export`
it in the shell profile, never commit it; a key set in `~/.zshrc` is visible to
`zsh -ic '...'`), sends only the prompt, and returns a SynthID-watermarked JPEG
(the API's only image format). Use the output in HTML, slides or posts — the
static-SVG lint rejects raster images — and prefer procedural icons inside
cards: generated icons are richer but less uniform at 28 px.

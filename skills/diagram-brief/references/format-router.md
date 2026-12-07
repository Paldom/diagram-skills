# Format router: which medium for which idea

The destination decides the medium; the idea's shape decides the type. Facts
verified against primary sources on 2026-09-14.

## Precedence (read first)

1. **Operation words outrank format words.** "Review / critique / check / rate /
   fix" → `diagram-review`, whatever the diagram is.
2. **An explicit requirement wins over the destination.** "must be mermaid",
   "a flowchart", "sequence diagram", "DOT" → `mermaid-draw`; "an SVG", "social
   card", "hero image", "slide visual" → `illustration-draw`. Note the tradeoff
   if the destination cannot show it.
3. **Otherwise route by destination**, table below. An *inferred* preference
   (a prettier engine, a richer tool) never beats the destination.
4. **Relation first, shape second.** Name the one relation the takeaway
   states, then take the row below. Specificity wins: branches beat `flow`,
   two or more actors beat `flow`, a return to the start is a `cycle`, numbers
   that are the point are `metrics`. `flow` needs an explicit order in the
   takeaway and `compare` explicit alternatives. The brief names **two
   candidate types and why the runner-up lost**, and across one article no type
   appears more than twice unless the brief says why.
5. **Native when it fits, delegate when it doesn't — in the same theme.** The
   compilers draw the native column; `mermaid-draw` the Mermaid column; the
   rest goes to **diagram-design** (`npx skills add cathrynlavery/diagram-design`,
   54 types) after exporting the theme with `to_diagram_design.py --design-system
   <theme> --write --marker .` (in `diagram-design-system`; ask before it writes
   `~/.diagram-design/profiles/` and the project marker). Editable output goes to
   drawio-skill; an explorable architecture, a diagram of a real codebase or a
   narrated trace to archify (10 types, fixed palette — it cannot take the
   theme, so never when the result must be brand-exact). Never bend a missing
   type into a near archetype: the card archetypes (flow, compare, hub, stack,
   matrix, tiers, …) are samples of the look, not defaults to force content
   into.
6. **Complexity gate:** more than ~12 entities never fits one view. Split by
   level (context → container → component, the C4 idea) or by phase, and say so
   in the brief. No layout engine keeps 25 nodes readable.

## Destination → medium

| Destination | Medium | Skill / tool | Why |
| --- | --- | --- | --- |
| README, docs page, PR or issue body, wiki, Notion, Obsidian | Mermaid diagram-as-code | `mermaid-draw` | Renders natively in GitHub, GitLab, Notion, Obsidian, VS Code; diffable text in the same PR; validated before it ships |
| Dependency tree, package graph, anything with many nodes and one direction | Graphviz DOT | `mermaid-draw` (DOT section) | Graphviz owns the layout entirely; needs `dot` installed, else fall back to a ≤ 12-node Mermaid flowchart |
| LinkedIn / X post, article hero, newsletter, talk slide, one-pager | Slide-like SVG → PNG | `illustration-draw` | Mermaid's default look reads as "Mermaid slop" outside Markdown; a compiled SVG on a fixed grid with one accent reads as designed |
| Architecture for a post, slide or docs image: boundaries, cards with icons, an ordered flow | Architecture SVG → PNG | `illustration-draw` (`arch_svg.py`) | Graphviz lays it out, the design system paints it; numbered badges + legend tell the order |
| Exported Mermaid image (docs site, slide) rather than a Markdown embed | beautiful-mermaid SVG/PNG | `mermaid-draw` (`render_themed.py`) | Same source, design-system look, no "Mermaid slop" |
| Any of the above as a GIF or video (explainer, feed post) | Animated SVG + GIF/MP4 | draw first, then `diagram-animate` | Reveal in reading order; `pipeline` pans across a wide diagram |
| Editable diagram a team will keep changing in a tool | Handoff | drawio-skill, FigJam, or Claude Design (see below) | Ownership of layout moves to the tool; regeneration would destroy manual edits |
| Interactive architecture a reader explores | Handoff | archify (light) | Zoom, trace, search in one HTML file; heavy for a README |
| Editorial figure where the typography is the look | Handoff | diagram-design | Most editorial result; fact-check every label |
| A diagram type this repo does not draw (see precedence 5) | Delegate | diagram-design, with the theme exported as its profile | 54 types; the profile keeps the palette, fonts and one accent; fact-check every label |
| Characters, scenes, brand illustration, photos, a full deck | Handoff | Claude Design `/design`, or a deck skill | Outside a minimalist technical diagram; do not fake it with boxes |

## Relation → diagram type

| The takeaway's relation | Native archetype (`illustration-draw`) | Mermaid (`mermaid-draw`) | Delegate |
| --- | --- | --- | --- |
| order: steps in sequence | `flow` | `flowchart LR` | — |
| loop: the last step feeds the first | `cycle` | — | — |
| change: old → new, migration | `before_after`; a system's parts kept / changed / removed / added are a `delta` (`diagram_svg.py`) | — | — |
| branch: if / otherwise, choose-when | `decision` | `flowchart TD` with a diamond | — |
| ownership: hand-offs between actors | `swimlane` (≤ 4 lanes, ≤ 8 steps) | — | diagram-design swimlane when bigger |
| hierarchy: breaks down into | `tree` (≤ 15 nodes); a topic with branches and leaves is a `mindmap` (`diagram_svg.py`) | — | diagram-design org chart / tree when bigger |
| containment: runs inside, wraps | `layers` | — | — |
| overlap: what two or three sets share | `venn` (`diagram_svg.py`) | — | diagram-design Venn beyond 3 sets |
| tiers / levels | `stack`; a ranked hierarchy is a `pyramid` (`diagram_svg.py`) | `flowchart TB` + subgraphs | — |
| one center, satellites | `hub` (`layout: bus` for a bus or queue) | `flowchart` | — |
| alternatives side by side | `compare` (tiers with badges) | — | — |
| groups × items | `matrix` (ruled table); cards in state columns are a `kanban` (`diagram_svg.py`) | — | — |
| rows × columns of values or yes/no (permissions, support) | `heatmap` (`diagram_svg.py`, ≤ 8 × 8) | — | diagram-design heatmap for real datasets |
| position on two axes | `grid` (exactly 2×2) or `quadrant` (3–10 points) | — | — |
| magnitude: the numbers are the point | `metrics` (KPI tiles, ranked bars) | — | diagram-design bar / waterfall bridge for real data |
| trend: a value over ordered time | `line` (`diagram_svg.py`, 1–3 series, zero-based) | — | the dataviz skill or diagram-design for dense series |
| where the time went in one request or run | `spans` (`diagram_svg.py`, a trace waterfall) | — | archify for a narrated trace |
| time: dated milestones | `timeline` | `timeline` | — |
| durations on a shared scale (roadmap) | `gantt` (`diagram_svg.py`, ≤ 9 bars) | `gantt` | diagram-design Gantt for dependencies |
| reduction: counts shrink stage by stage | `funnel` (`diagram_svg.py`, widths linear to the values) | — | — |
| experience over stages (how it felt) | `journey` (`diagram_svg.py`, 1–5 mood curve) | `journey` | — |
| flow volume between parts | — | — | diagram-design Sankey |
| messages between parties over time | `sequence` (`diagram_svg.py`, ≤ 5 participants, ≤ 10 messages) for a post or slide | `sequenceDiagram` (≤ 7 participants) in Markdown | — |
| named states and transitions | `state` (`diagram_svg.py`, ≤ 7 states on one line) for a post or slide | `stateDiagram-v2` in Markdown or beyond 7 states | — |
| a total that moves: start, signed steps, end | `bridge` (`diagram_svg.py`, a cost bridge; the end must equal the sum) | — | diagram-design waterfall for real data |
| magnitude with a 3D look | `iso_svg.py` `kind: "bars"` (≤ 6 columns, values printed) | — | — |
| tables, keys, cardinality | — | `erDiagram` | diagram-design DB schema |
| data through stages, with payloads and latencies | pipeline explainer (`pipeline_svg.py`) | — | — |
| systems, boundaries, ordered calls | architecture (`arch_svg.py`); `iso_svg.py` scene for a ≤ 7-object spot illustration | `flowchart LR` + subgraphs | archify (explorable, diagram of a real repo, PR/diff diagram, narrated trace), drawio (editable) |
| a headline number, a count of things, parts of a whole, a ranking, a long-form explainer | `infographic_svg.py` (`stat`, `pictogram`, `proportion`, `bars`, `steps`, `poster`) | — | diagram-design for real datasets (line, scatter, heatmap, treemap); AntV Infographic for template variety |
| depth: layers pulled apart, a physical arrangement | `iso_svg.py` (`stack` exploded, `scene`) | — | diagram-design exploded axonometric; a 3D engine when materials, lighting or a free camera matter (Three.js skills such as `CloudAI-X/threejs-skills`, Blender via `blender-mcp`) |
| a rendered 3D image in clay with real lighting (hero art, an object beside a diagram) | `gemini_icon.py --kind render` / `render-scene` (optional; needs a key and `--allow-network`; a raster, never the diagram itself) | — | a 3D engine (Three.js skills, Blender via `blender-mcp`) for an editable or animated scene |
| depth the reader turns: an orbiting 3D view of a scene | `iso_orbit.py` (the `iso_svg.py` scene spec as one self-contained HTML file: drag, arrow keys or slider) | — | a 3D engine for materials, lighting or a free camera |
| a dependency graph with many nodes | — | DOT (`digraph`) | — |
| causes, maps, boards: fishbone, Wardley, kanban, journey, radar | — | — | diagram-design |

## Handoff targets (verified 2026-09-14)

- **Claude Design** (Anthropic Labs, launched 2026-04-17): designs, prototypes,
  slides, one-pagers. In Claude Code: the built-in `/design <brief>` skill
  (v2.1.234+) drafts artboards and publishes a canvas artifact; the MCP server is
  `claude mcp add --scope user --transport http claude-design
  https://api.anthropic.com/v1/design/mcp`, with `/design-login` and
  `/design-sync`. Sources: anthropic.com/news/claude-design-anthropic-labs,
  code.claude.com/docs/en/artifacts. Hand over the brief verbatim; the pick stays
  with the human.
- **FigJam via the Figma connector** (`figma-generate-diagram` skill): takes
  Mermaid, supports flowchart, sequence, state, gantt, ER only; no emoji/HTML in
  labels; in Claude Code it returns a FigJam *link*, edits happen in FigJam
  (help.figma.com/hc/en-us/articles/37883260397975).
- **Reference styles** — diagram-design (editorial), archify (light,
  interactive), drawio-skill (editable): install commands, how to feed each
  one `design-system.md`, and the measured caveats are in the catalog's
  "Reference styles" section. Hand over the brief and the design system
  verbatim; review what comes back.

## Evidence behind the routing

- Layout is the model's weak spot, not syntax: on PlanarBench the number of edges
  predicts failure far better than the number of vertices (r = −0.85 vs −0.47,
  arXiv 2606.02010). Delegate placement to Dagre/ELK (Mermaid), Graphviz (DOT),
  or the fixed grid (illustration compiler); never ask for coordinates.
- "Mermaid slop": syntactically valid Mermaid whose auto-routed edges cross,
  hierarchy is flat, and labels are generic — the reason presentation surfaces
  route to the illustration skill (explainx.ai/blog/what-is-mermaid-slop-ai-diagram-explained-2026).
- Mermaid 12.0.0 (npm, 2026-09-10) changed the defaults to the ELK layout and the
  `neo` look; unpinned diagrams re-render differently across hosts — hence the
  config pin in `mermaid-draw`.
- D2 lays out more cleanly but GitHub does not render it ("D2 is better, but it's
  not supported by GitHub. Go where your users are", news.ycombinator.com/item?id=45713312).

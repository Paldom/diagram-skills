<p align="center">
  <img src="assets/icon.svg" alt="diagram-skills icon" width="128"/>
</p>

# Diagram Skills

Agent skills that turn a title, a few notes, or a hot take into a minimalist technical diagram — the right format for the destination, no AI slop, checked before it reaches you.

[![CI](https://github.com/Paldom/diagram-skills/actions/workflows/ci.yml/badge.svg)](https://github.com/Paldom/diagram-skills/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![skills.sh](https://skills.sh/b/Paldom/diagram-skills)](https://skills.sh/Paldom/diagram-skills)

## Gallery

Figures are **inline**: no drawn title, so they sit under your article's own
heading (the takeaway becomes the SVG `<title>` and your alt text). Each image below was compiled from a
short JSON spec. The theme shown is the one that suits that diagram best; any of the
[eight themes](#themes) works.

### Architecture

<p align="center">
  <img src="assets/examples/arch-studio.png" alt="Architecture diagram, studio theme: a user and client app call Auth, then a yellow-highlighted GraphQL gateway that validates against a schema registry and resolves through Orders and Products subgraphs, which read Postgres and a search index; numbered step badges 1-4 and a legend" width="100%"/>
  <br/><sub>Gateway architecture (studio): Graphviz lays it out, the theme paints it; numbered steps and a legend give the order.</sub>
</p>
<p align="center">
  <img src="assets/examples/graph-build-coral.gif" alt="Build animation, coral theme: the camera opens on the edge layer while the other layers wait as ghosts, each layer fills in turn, and the view settles on the whole GraphQL platform inside its Terraform outline" width="100%"/>
  <br/><sub>Layered platform with a PowerPoint-style build (coral): <code>diagram-animate --preset build</code>.</sub>
</p>

### Cards

<table>
  <tr>
    <td width="50%"><img src="assets/examples/flow-coral.png" alt="Flow card, coral: Commit, Build once (navy highlight), Deploy, flat hairline cards with red square step numbers and plain arrows"/><br/><sub><b>flow</b>: steps in order</sub></td>
    <td width="50%"><img src="assets/examples/compare-coral.png" alt="Compare table, coral: REST, GraphQL as one lifted navy column, and gRPC, three rows each"/><br/><sub><b>compare</b>: 2-3 options side by side</sub></td>
  </tr>
  <tr>
    <td colspan="2"><img src="assets/examples/tiers-coral.png" alt="Tiers card, coral: three sizes of GraphQL adoption with S, M and L square badges, mono kickers and square coral bullets"/><br/><sub><b>tiers</b>: compare with badges and kickers</sub></td>
  </tr>
  <tr>
    <td colspan="2"><img src="assets/examples/timeline-studio.png" alt="Timeline, studio: seven milestones from Prototype to EU region on one track, GA highlighted in yellow, dashed after GA for planned work"/><br/><sub><b>timeline</b>: solid up to the highlight, dashed after</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="assets/examples/grid-studio.png" alt="2x2 grid, studio: Postgres highlighted in the complex-queries, low-write-volume quadrant; Kafka plus views, SQLite, Cassandra in the others"/><br/><sub><b>grid</b>: a 2×2 trade-off</sub></td>
    <td width="50%"><sub>Also: <b>stack</b> (layers), <b>hub</b> (center + satellites), <b>hub-bus</b>, <b>matrix</b> (a ruled table), and variants with chips and a takeaway bar. See <a href="skills/illustration-draw/">illustration-draw</a>.</sub></td>
  </tr>
</table>

### More diagram types

Chosen by the relation the takeaway states, not by habit: a loop, a change, a
hand-off, a branch, a hierarchy, a position, a number, a boundary.

<table>
  <tr>
    <td width="50%"><img src="assets/examples/type-cycle-coral.png" alt="Cycle, coral: Propose, Compose, Ship, Measure (highlighted), Retire on an ellipse joined clockwise by arrows around 'schema lifecycle'"/><br/><sub><b>cycle</b>: the last step feeds the first</sub></td>
    <td width="50%"><img src="assets/examples/type-before_after-coral.png" alt="Before and after, coral: REST today versus With GraphQL in four aligned pairs, 12 requests per screen becomes one query per screen (highlighted)"/><br/><sub><b>before_after</b>: old → new, pair by pair</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="assets/examples/type-swimlane-coral.png" alt="Swimlane, coral: Subgraph team edits the schema and opens a PR, Schema registry runs composition and the breaking-change check (highlighted), Gateway hot-reloads"/><br/><sub><b>swimlane</b>: hand-offs between actors</sub></td>
    <td width="50%"><img src="assets/examples/type-decision-coral.png" alt="Decision tree, coral: Several teams own data? yes leads to One graph for clients? yes Federation (highlighted), no Separate APIs; no leads to One schema"/><br/><sub><b>decision</b>: if / otherwise, down to answers</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="assets/examples/type-tree-coral.png" alt="Tree, coral: GraphQL platform splits into Gateway (Auth, Query planner), Subgraphs (highlighted: Products, Orders, Search) and Tooling (Registry, Tracing)"/><br/><sub><b>tree</b>: breaks down into</sub></td>
    <td width="50%"><img src="assets/examples/type-quadrant-coral.png" alt="Quadrant, coral: six practices placed by effort and impact; DataLoader highlighted among the quick wins"/><br/><sub><b>quadrant</b>: points on two axes</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="assets/examples/type-metrics-coral.png" alt="Metrics, coral: KPI tiles p95 latency 180 ms from 420 ms (highlighted), 1 request per screen from 12, payload 38 KB -61%, over ranked bars of requests per subgraph"/><br/><sub><b>metrics</b>: when the numbers are the point</sub></td>
    <td width="50%"><img src="assets/examples/type-layers-coral.png" alt="Layers, coral: nested boundaries Edge, Gateway (highlighted band), Subgraphs, and Data at the core"/><br/><sub><b>layers</b>: runs inside, wraps</sub></td>
  </tr>
</table>

`diagram_svg.py` adds fourteen more kinds from the same kind of spec:
`sequence`, `gantt`, `line`, `venn`, `funnel`, `pyramid`, `spans`, `heatmap`,
`kanban`, `journey`, `state`, `mindmap`, `bridge` and `delta`.

<table>
  <tr>
    <td width="50%"><img src="assets/examples/dg-sequence-studio.png" alt="Sequence diagram, studio: App, Gateway, Registry and Subgraphs on lifelines, six messages with dashed replies, the registry lookup highlighted"/><br/><sub><b>sequence</b>: messages between parties over time</sub></td>
    <td width="50%"><img src="assets/examples/dg-gantt-coral.png" alt="Gantt chart, coral: five bars across four quarters, Persisted queries highlighted, a milestone at the end of Q3"/><br/><sub><b>gantt</b>: durations on a shared scale</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="assets/examples/dg-venn-wave.png" alt="Venn diagram, wave: Client needs, Domain model and Team ownership overlap; the schema sits in the highlighted intersection"/><br/><sub><b>venn</b>: what the sets share</sub></td>
    <td width="50%"><img src="assets/examples/dg-funnel-studio.png" alt="Funnel, studio: Proposed 120, Composed 84, Shipped 51 (highlighted), Adopted 23, bar widths linear to the values"/><br/><sub><b>funnel</b>: counts that shrink stage by stage</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="assets/examples/dg-spans-coral.png" alt="Trace waterfall, coral: a 180 ms request broken into spans, the Products subgraph at 126 ms highlighted"/><br/><sub><b>spans</b>: where the time went</sub></td>
    <td width="50%"><img src="assets/examples/dg-journey-wave-light.png" alt="Journey, wave-light: five stages with a mood curve from 1 to 5 that dips at First change (highlighted)"/><br/><sub><b>journey</b>: an experience across stages</sub></td>
  </tr>
</table>

### Isometric

<table>
  <tr>
    <td width="60%"><img src="assets/examples/iso-scene-coral.png" alt="Isometric scene, coral: a client app, a highlighted gateway block, three subgraph blocks on one platform and a Postgres cylinder, joined by ground arrows"/><br/><sub><b>scene</b>: objects on a grid, drawn in code (<code>iso_svg.py</code>)</sub></td>
    <td width="40%"><img src="assets/examples/iso-stack-ink-studio.png" alt="Exploded isometric stack, studio: four dark slabs with their names printed on them, Gateway highlighted in yellow, details on leader lines"/><br/><sub><b>stack</b>, <code>style: ink</code>, names on the slabs</sub></td>
  </tr>
</table>
<p align="center">
  <img src="assets/examples/iso-scene-line-wave.png" alt="Wireframe isometric scene on a dotted ground, wave theme: outlined blocks with one green gateway block, dashed arrows" width="80%"/>
  <br/><sub><code>style: line</code> with <code>grid</code>: a wireframe where the highlight is the one filled object.</sub>
</p>
<p align="center">
  <img src="assets/examples/iso-scene-coral.gif" alt="The isometric scene assembling back to front: the platform, then each block dropping into place, then the arrows" width="70%"/>
  <br/><sub>Scenes assemble back to front.</sub>
</p>
<table>
  <tr>
    <td width="50%"><img src="assets/examples/iso-campus-studio.png" alt="Isometric scene, studio: customers, a storefront, a highlighted gateway, a database, a warehouse, a truck and a tank, joined by arrows on a dotted ground"/><br/><sub>A scene from library shapes: team, shop, gateway, database, warehouse, truck.</sub></td>
    <td width="50%"><img src="assets/examples/iso-library-coral.png" alt="Twelve isometric shapes, coral: document, phone, files, model, router, building, pipeline, robot, factory, vault, team, laptop"/><br/><sub>36 named shapes built from three solids; an object can also bring its own <code>parts</code>.</sub></td>
  </tr>
</table>

`iso_orbit.py` writes the same scene spec as a self-contained HTML file with a
real 3D view the reader turns by dragging, with the arrow keys or a slider.

### Infographics

<p align="center">
  <img src="assets/examples/info-stat-studio.png" alt="Stat block, studio: 180 ms p95 latency as the hero number with its context and three supporting numbers; the source line reads Illustrative numbers" width="100%"/>
</p>
<table>
  <tr>
    <td width="50%"><img src="assets/examples/info-pictogram-coral.png" alt="Pictogram, coral: 13 of 20 teams, twenty person icons with thirteen strong, 1 icon = 1 team"/><br/><sub><b>pictogram</b>: an exact count, a fixed unit</sub></td>
    <td width="50%"><img src="assets/examples/info-proportion-coral.png" alt="Proportion bar, coral: Products 45% highlighted, Orders 28%, Search 18%, Reviews 9%, each labelled directly"/><br/><sub><b>proportion</b>: parts of a whole, labelled directly</sub></td>
  </tr>
</table>

<table>
  <tr>
    <td width="50%"><img src="assets/examples/info-path-studio.png" alt="Serpentine path, studio: six numbered stops on one rail that turns at the end of the row, Ship highlighted"/><br/><sub><b>path</b>: a journey on one rail</sub></td>
    <td width="50%"><img src="assets/examples/info-cards-wave.png" alt="Numbered concept cards, wave: six cards with a number, an icon, a name and one line; Persisted queries highlighted in green"/><br/><sub><b>cards</b>: a numbered concept grid</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="assets/examples/info-versus-studio.png" alt="Split panel, studio: REST per screen with three dashed points on the plain half, One GraphQL query with three checked points on the inked half"/><br/><sub><b>versus</b>: before and after, side by side</sub></td>
    <td width="50%"><img src="assets/examples/info-dumbbell-coral.png" alt="Dumbbell chart, coral: p95 latency per screen, a hollow REST dot and a solid GraphQL dot on one scale from zero, Product page 420 ms to 180 ms highlighted"/><br/><sub><b>dumbbell</b>: two values per row on one zero-based scale</sub></td>
  </tr>
</table>

`infographic_svg.py` also draws `statrow`, claim `rows`, ranked `bars`, a
`dumbbell` and a `radar`, `steps`, `explainer` rows, a `versus` split panel,
and a long-form `poster`. It prints numbers as given and never invents one.

### Explainers and animation

<p align="center">
  <img src="assets/examples/pipeline-explainer-coral.png" alt="Pipeline explainer, coral: a GraphQL query with a highlighted field and its note, the gateway stage, a query plan with a batched lookup and a cost note, the resolvers stage, the product dashboard it asked for, and a timing bar of 85 ms" width="100%"/>
  <br/><sub>Pipeline explainer (<code>pipeline_svg.py</code>): payloads, stages, the result and the timing in one strip.</sub>
</p>
<p align="center">
  <img src="assets/examples/pipeline-explainer-studio.gif" alt="Animated pipeline explainer, studio: code types line by line, highlighted tokens get leader notes one at a time, the camera moves stage by stage while finished stages dim, and it ends on the dashboard and the timing bar" width="80%"/>
  <br/><sub>The same explainer, animated: the camera walks it one stage at a time (studio).</sub>
</p>
<p align="center">
  <img src="assets/examples/hub-bus-midnight.gif" alt="Reveal animation, midnight theme: services appear around an event bus in reading order, connectors draw, the periwinkle Billing card lands last" width="60%"/>
  <br/><sub>Any compiled SVG reveals in reading order (midnight).</sub>
</p>

### Diagrams as code

<table>
  <tr>
    <td width="50%"><img src="assets/examples/sequence-paper-line.png" alt="Mermaid sequence diagram, paper-line theme: Client, API gateway, Order service and Payment provider exchanging six messages"/><br/><sub>Mermaid, rendered with beautiful-mermaid in the theme</sub></td>
    <td width="50%"><img src="assets/examples/deps-paper-line.png" alt="Graphviz dependency graph, paper-line theme: an engine, a storage adapter and backing services with hairline boxes"/><br/><sub>Graphviz DOT, same tokens</sub></td>
  </tr>
</table>

### Standard sizes

<table>
  <tr>
    <td width="60%"><img src="assets/examples/size-timeline-social.png" alt="Timeline at 1200 by 627: a horizontal track"/><br/><sub><code>--canvas social</code> 1200×627</sub></td>
    <td width="40%"><img src="assets/examples/size-timeline-square.png" alt="The same timeline at 1080 by 1080: a vertical track with dates left of the line"/><br/><sub><code>--canvas square</code> 1080×1080 reflows</sub></td>
  </tr>
</table>

Cards compile to `social` 1200×627, `square` 1080×1080 or `wide` 1920×1080 and reflow
to each size (square turns timelines vertical and comparisons into rows). Without
`--canvas`, a figure is as tall as its content. Architecture, explainers and Mermaid
keep their natural size; `--canvas` fits them onto a preset and warns when text would
drop under 12 px. Animations pad to the same presets (`animate.py --canvas`).

### Beyond these types: diagram-design

<table>
  <tr>
    <td width="55%"><img src="assets/examples/sankey-coral.png" alt="Sankey diagram in the coral profile: Web, Mobile and Partners traffic flows into the Gateway and out to Products (highlighted), Orders, Search and Reviews, with requests per minute"/><br/><sub>Sankey</sub></td>
    <td width="45%"><img src="assets/examples/swimlane-coral.png" alt="Swimlane in the coral profile: Subgraph team edits the schema and opens a PR, Schema registry runs composition and breaking-change checks (red focal step), Gateway hot-reloads the supergraph"/><br/><sub>Swimlane</sub></td>
  </tr>
</table>

Types these skills don't draw (Sankey, treemap, fishbone, big swimlanes and org
charts, charts of real datasets, …) are routed to
[diagram-design](https://github.com/cathrynlavery/diagram-design), in the same theme:
`to_diagram_design.py` exports the theme as its profile.

## Quick start

```bash
npx skills add Paldom/diagram-skills
```

Then either give your agent the whole job:

```text
/illustrate LinkedIn visual: gateways should only do auth, rate limiting and routing
```

or ask for one step in plain English and the matching skill activates on its description:

```text
which diagram format fits explaining our event-driven order pipeline?
add a mermaid flowchart of the deploy pipeline to the README
make a social card for my article on cache invalidation
is docs/architecture.svg readable, or too busy?
```

What you need on the machine: Python 3 (the scripts are stdlib-only). Optional, used
when present: Graphviz `dot` (architecture diagrams, styled DOT), an SVG
rasterizer (`rsvg-convert`, `resvg`, Chrome, or macOS QuickLook) to look at
renders, Node ≥ 22.12 + Chrome + ffmpeg for beautiful-mermaid exports and
GIF/MP4 animation, `mmdc` for GitHub-faithful Mermaid renders, and
[`acpx`](https://github.com/openclaw/acpx) with a logged-in Claude Code or Codex
to draw in a separate model session. npm packages are pinned by lockfile and
installed only when you pass `--allow-install`; nothing is sent to hosted
renderers.

### Optional: rendered 3D images

<table>
  <tr>
    <td width="25%"><img src="assets/examples/render-db-clay-studio.jpg" alt="Rendered 3D database in matte clay, studio palette: three stacked discs, the middle one yellow, soft studio light and a contact shadow"/><br/><sub>clay, studio light</sub></td>
    <td width="25%"><img src="assets/examples/render-gateway-clay-midnight.jpg" alt="Rendered 3D gateway arch in dark matte clay with a blue inner arch, on a dark backdrop"/><br/><sub>clay, midnight</sub></td>
    <td width="50%"><img src="assets/examples/render-scene-clay-studio.jpg" alt="Rendered 3D scene in clay: a yellow gateway arch with tubes running from four spheres on the left to simple solids on the right"/><br/><sub><code>render-scene</code>: a wide hero image in the theme's palette</sub></td>
  </tr>
</table>

With a Gemini key (see below), `gemini_icon.py --kind render` generates a 3D
object or scene in soft matte clay, lit with `studio`, `rim` or `top`
lighting, in the theme's colours. It is hero art to
place beside a diagram; labels and numbers stay in the compiled figure.

### Optional: AI-generated 3D line-art icons

The 35 built-in outline icons are procedural and always match the design
system. For a subject they do not cover, `illustration-draw` can ask a Gemini
image model (Nano Banana Pro, `gemini-3-pro-image`) for a 3D line-art icon — or
a wide hero illustration — in the design system's colours. It needs an API key:

create a key at [aistudio.google.com/apikey](https://aistudio.google.com/apikey)
and put it in your shell profile, never in the repo —
`echo 'export GEMINI_API_KEY="your-key"' >> ~/.zshrc && source ~/.zshrc`.
Then ask for it ("generate a 3D line icon of a vector database with Gemini",
"a paper-line hero illustration of our data pipeline");
the script refuses to call the API without an explicit `--allow-network`, sends
only the prompt, and the JPEG carries Google's SynthID watermark.

### Other ways to install

```bash
npx skills add Paldom/diagram-skills -a codex -a pi   # target specific agents
gh skill install Paldom/diagram-skills                # GitHub CLI >= 2.90
```

```text
/plugin marketplace add Paldom/diagram-skills
/plugin install diagram-skills@diagram-skills
```

## Skills

| Skill | Ask it when | Invoke |
| --- | --- | --- |
| [illustrate](skills/illustrate/) | You have an idea and want the finished visual: brief → format → drawn in a subagent → reviewed | `/illustrate <idea>` |
| [diagram-brief](skills/diagram-brief/) | "which diagram format fits…", "should this be mermaid or an illustration?", "brief a visual for…" | `/diagram-brief` |
| [mermaid-draw](skills/mermaid-draw/) | "add a flowchart to the README", "sequence diagram of the login flow", "DOT graph of the dependencies" | `/mermaid-draw` |
| [illustration-draw](skills/illustration-draw/) | "social card for my article", "infographic of our adoption numbers", "isometric scene of the platform", "LinkedIn image comparing REST and gRPC" | `/illustration-draw` |
| [diagram-review](skills/diagram-review/) | "is this diagram readable?", "critique docs/arch.svg", "does this look like AI slop?" | `/diagram-review` |
| [diagram-design-system](skills/diagram-design-system/) | "make our diagrams on-brand", "design system from my moodboard folder", "switch to the coral theme" | `/diagram-design-system` |
| [diagram-animate](skills/diagram-animate/) | "animate this diagram as a GIF", "camera pan across the pipeline", "MP4 of the flow step by step" | `/diagram-animate` |

## How they compose

`/illustrate` runs the engines in order; each also works alone.

1. **[Required]** `diagram-brief` writes the takeaway, the few entities, and the
   route: Markdown destinations get Mermaid, feeds and slides get a compiled
   SVG, illustration-grade work is handed to Claude Design or FigJam.
2. **[Required]** `mermaid-draw` or `illustration-draw` produces the artifact.
   Mermaid gets a pinned config, quoted labels, a node cap, and a
   lint → parser → render loop. Illustrations are compiled from a small JSON
   spec onto a fixed grid, so the model never places a coordinate.
3. **[Required]** `diagram-review` lints, renders at delivery and feed size, and
   runs an analyze-then-judge checklist against the brief. It returns PASS,
   FIX with the exact edits, or REDRAW with the split — never a score.
4. **[Optional]** A second model reviews through `acpx`, ranking candidates
   rather than scoring them.
5. **[Optional]** `diagram-animate` turns the reviewed SVG into an animated SVG,
   GIF, and MP4: reveal in reading order, connectors that draw, badges that
   pop, and a camera pan for wide pipelines.

Underneath all of them sits **one design system**. `design-system.md` holds the
tokens (palette, fonts, radius, borders, a subtle neumorphic lift, icon style,
motion) and the prose rules; every renderer, the lint and the animator read
it. Point at another file and everything restyles on the next render:

```text
/diagram-design-system build our diagram design system from ./moodboard
draw the architecture of the agent gateway using ./brand/design-system.md
```

Or set it once: `export DIAGRAM_DESIGN_SYSTEM=~/brand/design-system.md`, or drop
a `design-system.md` into the project root.

For looks this repo does not draw itself, the router hands off to three
reference skills — **diagram-design** (editorial), **archify** (light,
interactive) and **drawio-skill** (editable) — and tells each how to take the
same design system.

## Themes

Eight themes ship; each is one short Markdown file that lists only what it
changes from Studio.

| Theme | Look | Highlight |
| --- | --- | --- |
| `studio` (default) | cool grey canvas, white borderless cards, outline icons in tiles, a subtle neumorphic lift | pale-yellow card behind dark ink |
| `studio-ink` | Studio, six lines long — the smallest custom-theme example | ink card, white text |
| `paper-line` | warm paper, hairline borders, curved connectors, isometric line icons, flat | ink-inverted card (black, paper text) |
| `coral` | editorial red-line: white page, flat square cards with a hairline, red step numbers, icons and bullets, plain arrows, mono labels | navy card, white text |
| `coral-blocks` | solid salmon blocks in a peach group, navy connectors, red step badges | navy card, white text |
| `midnight` | near-black canvas, slate cards with hairlines, flat | periwinkle card, dark text |
| `wave` | warm near-white page, soft grey borderless cards, very dark green ink, mono step numbers, flat | bright green card, dark green text |
| `wave-light` | pale periwinkle page, white 20 px cards on a soft indigo shadow, lavender groups, sky-blue pills | deep indigo card, white text |

<p align="center">
  <img src="assets/examples/themes.png" alt="The same flow card in all eight themes: studio (yellow highlight), studio-ink (ink card), paper-line (black card), coral (navy card, red badges), coral-blocks (salmon blocks), midnight (periwinkle card on near-black), wave (bright green card on a near-white page), wave-light (indigo card on periwinkle)" width="100%"/>
</p>

The v8 diagram types in every theme (cycle, decision, metrics; rows of four:
studio, studio-ink, paper-line, coral / coral-blocks, midnight, wave, wave-light):

<p align="center">
  <img src="assets/examples/types-themes.png" alt="Cycle, decision tree and metrics diagrams, each rendered in all eight themes: studio with a yellow highlight, studio-ink and paper-line with dark highlights, coral with a navy highlight and red numbers, coral-blocks in salmon, midnight in periwinkle on near-black, wave in bright green, wave-light in indigo" width="100%"/>
</p>

### The newest themes: wave and wave-light

<table>
  <tr>
    <td width="50%"><img src="assets/examples/graph-platform-wave.png" alt="Layered architecture, wave theme: user, client app and auth feed a GraphQL gateway highlighted in bright green, which resolves to Orders and Products subgraphs and their data sources, with numbered steps and a legend"/><br/><sub>Architecture in <code>wave</code>: soft grey cards, one bright green highlight</sub></td>
    <td width="50%"><img src="assets/examples/metrics-wave.png" alt="Metrics, wave theme: p95 latency 180 ms from 420 ms highlighted in bright green, requests per screen and payload tiles, over ranked bars of requests per subgraph"/><br/><sub>Metrics in <code>wave</code>: mono labels, dark green bars</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="assets/examples/cycle-wave-light.png" alt="Cycle, wave-light theme: propose, compose, ship, measure (highlighted indigo card) and retire around a schema lifecycle, white cards on a pale periwinkle page"/><br/><sub>Cycle in <code>wave-light</code>: white cards lifted on periwinkle</sub></td>
    <td width="50%"><img src="assets/examples/layers-wave-light.png" alt="Layers, wave-light theme: nested boundaries Edge, Gateway as an indigo band, Subgraphs and Data in pale lavender panels"/><br/><sub>Layers in <code>wave-light</code>: lavender groups, one indigo band</sub></td>
  </tr>
</table>
<p align="center">
  <img src="assets/examples/hub-bus-wave-light.gif" alt="Reveal animation, wave-light theme: services appear around an event bus in reading order, connectors draw, the indigo Billing card lands last" width="60%"/>
  <br/><sub>The reveal animation in <code>wave-light</code>.</sub>
</p>

Pick one by name anywhere a design system is accepted — `--design-system coral`,
`DIAGRAM_DESIGN_SYSTEM=midnight`, or `"extends": "paper-line"` inside another
theme.

**Add your own.** Copy the closest theme, keep the `"extends"` line, and change
only the tokens you need — a brand variant is often six lines:

````markdown
# Design system: acme
```design-tokens
{ "name": "acme", "extends": "studio",
  "color": { "accent": "#FFD9A8", "ink": "#1D1B2E" },
  "type": { "sans": "'IBM Plex Sans', Helvetica, Arial, sans-serif" } }
```
````

Save it as `themes/acme.md` in your project (or in `~/.config/diagram-skills/themes/`,
or any folder listed in `$DIAGRAM_THEMES`) and it resolves by name like the
built-in ones. Or ask for it: `/diagram-design-system make a theme from ./moodboard`
measures a moodboard folder and writes the file for you. Every theme is checked on
load — unknown keys and text below WCAG 4.5:1 contrast are errors, not warnings.

A paste-ready `/goal` that runs the pipeline over a batch of ideas is in
[docs/setup-prompt.md](docs/setup-prompt.md).

## Repository structure

```
skills/                  # distributed skills, one folder per skill (SKILL.md + evals/ + scripts/ + references/)
docs/                    # authoring guide, eval methodology, README standard, deployment, setup prompt
scripts/                 # the gate: validator, eval scorer, self-checks
skills.sh.json           # skills.sh repo-page customization (groupings)
.claude/                 # agentic dev setup: hooks + bundled add-skill / publish-repo skills
.claude-plugin/          # plugin + marketplace manifests (makes this repo installable)
.local/                  # gitignored working area: sources, research, PROMPT.md
```

## Working on this repo with an agent

This repo is agent-native: canonical agent instructions live in
[AGENTS.md](AGENTS.md) (CLAUDE.md imports it), hooks validate and lint every write,
`make check` runs the full gate, and CI enforces the same on every PR. The bundled
`add-skill` skill walks the eval-first authoring workflow in
[docs/skill-authoring.md](docs/skill-authoring.md); the README shape is
[docs/readme-standard.md](docs/readme-standard.md). `make hooks` installs the
commit-time layer. Maintainers drive sessions with their own gitignored
`.local/PROMPT.md`.

## Contributing

Contributions welcome — see [CONTRIBUTING.md](CONTRIBUTING.md) for the skill-proposal
process, the authoring workflow, and the PR checklist. Please note the
[Code of Conduct](CODE_OF_CONDUCT.md).

## Support

Questions, ideas, or something not working? Start with [SUPPORT.md](SUPPORT.md) —
bugs and skill proposals have [issue templates](../../issues/new/choose), and
security concerns go through [SECURITY.md](SECURITY.md) (never a public issue).

## License

[MIT](LICENSE) © 2026 Paldom

<!-- attribution:start -->
---

[![Built with skillskit](https://img.shields.io/badge/built%20with-skillskit-F5A623)](https://github.com/Paldom/skillskit)

Scaffolded with [skillskit](https://github.com/Paldom/skillskit) — eval-first Agent
Skills tooling. This line is yours to delete; nothing checks for it.
<!-- attribution:end -->

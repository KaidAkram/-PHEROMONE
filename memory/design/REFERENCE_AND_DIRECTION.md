# PHEROMONE redesign research — read-only reference pass

## Evidence and limits

- Read Sites `SKILL.md`, `references/design/presentation-led.md`, and `references/preview/local.md` from the installed Sites plugin.
- Web-tool pages successfully read: <https://tubaozkan.com/>, <https://tubaozkan.com/point-of-view>, <https://tubaozkan.com/featured>.
- Real Chromium reference capture attempted with `python -u memory/design/reference_capture.py`, headless, `--disable-gpu`, viewport `1440x1000`.
- Observed exit code **1**: `Page.goto: net::ERR_NETWORK_ACCESS_DENIED at https://tubaozkan.com/`.
- No rendered reference screenshot, measured CSS color, measured typeface, or computed spacing was obtained. Do not describe the proposal below as a pixel-matched copy or measured reconstruction. The outbound browser restriction is separate from PHEROMONE's local browser QA.
- No application files were changed in this pass. The research script and this note are the only new files.

## Verified reference lessons

The reference homepage uses a clear personal proposition, a small set of destinations, and short descriptions of what each destination contains. Its point-of-view page organizes an argument around five distinct stages of an experience, with a heading, a concise position, and supporting explanation at each stage. The featured prototype explicitly distinguishes functioning interactions from pre-generated image content. These are content/interaction observations from the accessible page text, not claims about rendered appearance.

Transfer those principles to PHEROMONE: one clear project proposition, deliberate progressive disclosure, meaningful navigation, directly inspectable examples, and visible distinctions between live solves, recorded traces, counterfactual calculators, and illustrative geometry. Preserve the requested muted navy/off-white, architectural matrix direction as PHEROMONE's original visual implementation.

## Original design direction: an architectural research atlas

Use one restrained scientific workspace, not a collage of glowing dashboard cards. A route graph is the central visual artifact. Typography, thin rules, aligned numeric columns, and a single strong scene should carry the identity. The city should resemble a precisely constructed physical study model on a drafting table.

### Tokens and type (proposed, not reference measurements)

Keep installed local fonts: Space Grotesk for display, Inter for paragraphs and controls, JetBrains Mono for numeric values/IDs. No new font dependency is needed.

| Role | Proposed value |
| --- | --- |
| Page background | `#0C1421` |
| Stage background | `#111E30` |
| Quiet raised surface | `#142237` |
| Primary text | `#E7EAE4` |
| Secondary text | `#ABB6C2` |
| Rules | `rgba(205,219,232,.19)` |
| Main action / validated state | `#8CD4BB` |
| Comparative / selection accent | `#A9C3EB` |
| Budget/qualification accent | `#D8B37A` |
| Error | `#F09A9A` |

Use Inter body `16–18px`, line-height `1.65`. Task-critical labels and controls should be at least `14px`, not the current widespread 10–12px. Reserve `12–13px` mono for genuinely secondary metadata. Desktop home headline `64–80px`, mobile `40–48px`; route headings `36–48px`; section headings `26–32px`. Equation containers need visible overflow handling and sufficient line-height. Confirm actual contrast and rendered text after implementation; these values are a proposal.

Remove radial glow washes, the page-wide dot texture, ubiquitous gradient panels, and decorative live-status blinking. Use one elevation and one soft shadow only where they communicate layering. Keep distinct route colors plus dash patterns and R1/R2 identifiers; do not collapse route distinction to palette aesthetics.

### Global shell

- A calm `64–72px` header: small original 3x3 mark and PHEROMONE at left, five clear route links, then one meaningful API/replay state and the spatial/quality control. Remove duplicated presenter CTA and rotating benchmark ticker from the header.
- Shared content width `1440px`, desktop gutters `40–56px`, tablet `24px`, phone `16–20px`. Section spacing `72–104px` desktop and `40–56px` phone.
- A thin-rule caption system replaces rows of badges: source, algorithm, seed, and whether the view is live/recorded/illustrative. A badge is reserved for state requiring attention.
- Button text states the action plainly. Keep keyboard focus highly visible. Dialogs must trap focus, restore it on close, and dismiss with Escape; presenter shortcuts must ignore Ctrl/Meta modifiers and modal focus.

## Route-by-route composition

### Home — eight acts, varied evidence rather than eight similar cards

Opening: a quiet 5/7 editorial split. Left: project category, two-line thesis, one precise explanation, Lab and Presenter actions. Right: a large architectural city study with a simple `City / Spatial index` control and 2D/3D mode. Below: one artifact-driven comparison, not a row of asserted statistics.

Preserve all eight acts, but give each a distinct purpose and composition: problem overview; capacity consequence; clearly labeled biological metaphor; actual recorded decision with probability table; actual trail update; identical-instance baseline comparison; multi-seed evidence; audience entry to Lab. Alternate a wide scene, a narrow explanation, a formula/table proof, and a compare view to create rhythm.

The 3x3 spatial index should be an original set of thin-line prisms on one plane. Its cells connect to real PHEROMONE sections: Problem, Masking, AS/ACS, Local Search, Exact Proof, Lab, Research, Presenter, Docs. Hover/focus changes one cell's height and shows a concise caption. Use CSS geometry or one shared scene; do not allocate another permanent WebGL context. Mobile gets an intelligible flat index, not an oversized skewed miniature.

### Lab — a serious workbench

Use three columns at desktop: controls about `280px`, large stage, inspector about `320px`. Keep one permanent stage and a thin instrument bar. Control groups should be `Instance`, `Algorithm`, `Budget`, and `Run`. Put uncommon ACO options in a disclosure; show effective, backend-accepted values.

Separate temporal truth explicitly: `Current decision` reflects the scrubbed event; `Best found at this event` reflects replay; `Final validated result` is a separate end-of-run object. Do not fill early replay KPIs with final costs. Render live convergence from received iteration events before a final result exists.

Editor remains part of the workbench with a clearly selected map editing state. While a solve is active, either freeze the run instance and show edits as a new pending scenario or disable conflicting edits. Never mix old stream events with a changed graph. Compare must check full objective/instance identity, not only a reusable string ID.

### Research — editorial evidence explorer

Lead with a concise research question and scope. Present four progressive theory modules beside a single visual proof. Then the six-figure stage with readable captions and adjacent interpretation. Preserve all data tables, regime filters, and stress results, but use wide horizontal space, clear numeric alignment, compact disclosures, and descriptive state counts.

Put fixed-iteration and equal-time evidence side by side in interpretation, without conflating their costs or timing environments. Treat solver status, valid incumbent availability, and deadline outcome as separate fields. Keep failed/limited runs visible. Statistical test labels, effect definitions, and families must match the audited calculations.

### Presenter — 18 chapters, one cinematic stage

Preserve all eighteen chapters and supported shortcuts. Use one uncluttered full-viewport scene, a narrow chapter identity line, a concise headline, and a small lower cue. Move theory into a controlled right drawer taking roughly 36–40% of the width and reframe the camera when open, so the drawer does not cover the subject.

Keep the chapter matrix readable and navigable. Preserve `mode=capture` when changing chapters. Capture mode should deliberately frame the model and source caption; it should not depend on transient timers.

Probability calculators must derive their records from a real selected event. Show recorded probability separately from a labeled counterfactual recomputation. If all starting trails are equal, explain why changing alpha cancels rather than pretending the control demonstrates learned memory. Use a later nonuniform-trail decision when teaching alpha sensitivity. The displayed entropy formula must be the kernel's actual global upper-triangle pheromone entropy.

### Docs — readable reproducibility guide

Use an article-like layout with a narrow sticky index and generous code blocks. Preserve architecture, exact contracts, verified CLI commands, provenance, citations, and boundary disclosures. Use copy actions with visible success feedback, real supported command names, and links only where the destination is actually available from the served app.

## Original 3D modeling improvements

1. Replace scattered random boxes with a seeded, coherent miniature urban composition: 4–6 block families, low buildings near delivery pins, stepped heights toward the perimeter, and a clear central distribution depot. Use instancing; avoid introducing separate meshes per decorative edge.
2. Model a recognizable depot from original primitives: a broad warehouse volume, a saw-tooth or flat roof, 3–4 loading-bay cutouts/doors, a shallow yard, and a modest depot emblem. It remains an illustration of the graph depot, not an operational facility simulation.
3. Give buildings deliberate profiles (warehouse, office slab, courtyard block) instead of arbitrary cuboids. Keep 70–80% visually subdued; customer/depot markers and computed routes must remain dominant.
4. Use a matte blue-gray plinth with thin drafting rules and a few perimeter datum marks. Avoid pretending decorative streets are the cost network. Label graph connections explicitly and keep zero-distance / EXPLICIT layout caveats accessible.
5. Improve trucks with a low-poly cab, distinct cargo body, four dark wheel forms, windscreen, and one accent stripe. Group/instance shared geometry and materials. Playback stays illustrative and separate from compute time. Route segment timing may follow authoritative costs, but should not imply street travel or calibrated speeds.
6. Route lines sit just above the model plane with restrained width and distinct dash patterns. Limit trail overlays by a disclosed threshold or top-K selection; offer an uncluttered route-only view.
7. Camera: compose an oblique 35–40 degree study view, clear depot silhouette, predictable overhead option, and negative space for captions. Reduce abrupt changes and avoid behind-building labels. Fit the actual node bounds rather than imposing one camera framing on every instance.
8. Labels: screen-space collision avoidance, selected/current node priority, optional demand labels, and a reliable keyboard-accessible list. Wide all-node labels should be a deliberate inspection mode, not always-on clutter.
9. Lighting: one broad soft key, low ambient fill, restrained warm depot accent. Prioritize silhouette and material legibility over bloom/glare. Use adaptive shadow quality and stop hidden-canvas animation.
10. Respect actual host limits. Do not claim a frame-rate target was met without fresh measurements. Keep WebGL fallback, a real 2D map, reduced motion, and explicit low-quality mode. Lazy-load traces and 3D by actual dynamic boundaries, not only `manualChunks` filenames.

## Implementation and verification order

First finish the read-only audit and freeze its evidence. Resolve scientific data/replay correctness before attaching new visuals. Then implement shared tokens/shell, the reusable stage/model, Home, Lab, Research/Docs, and the presenter. Keep numeric copy bound to audited artifacts. Run TypeScript/build checks, rerun live flows, compare all six requested viewport sizes, and inspect real screenshots for text/KaTeX clipping, label collisions, focus states, and scene composition. Preserve prior screenshots and benchmark artifacts; label all newly generated outputs.

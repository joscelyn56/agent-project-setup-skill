# System Flows (docs/flows/)

Narrative, end-to-end walkthroughs: each follows what actually happens across one request or lifecycle, traced
from source with `file:line` references. They complement the flat reference docs, which catalogue each subsystem
in isolation.

## Layout

```
docs/flows/
├── README.md                 ← generated index
├── 01-<slug>/
│   ├── <slug>.md             ← generated: readable reference
│   ├── <slug>.html           ← generated: styled, self-contained, light/dark, prints to PDF
│   └── <slug>.excalidraw     ← generated: editable diagram (opens at excalidraw.com)
└── 02-<slug>/ …
```

Each flow is generated from a JSON spec, and the spec is **embedded in the flow's `.excalidraw`** (the title
element's `customData.flowSpec`). So the repository holds only the three generated files per flow, nothing in them
names the generator, and any agent that can see the repo — local, cloud or on another machine — can recover the
spec exactly. There are no separate spec files to keep.

Commands (`SKILL_DIR` is the skill's folder):
- `python3 SKILL_DIR/scripts/flowkit.py --example` — a minimal spec; the script's docstring documents every field.
- `python3 SKILL_DIR/scripts/flowkit.py SPEC.json docs/flows/NN-slug` — generate (or regenerate) one flow.
- `python3 SKILL_DIR/scripts/flowkit.py --extract docs/flows/NN-slug > SCRATCH/NN-slug.json` — get the spec back.
- `python3 SKILL_DIR/scripts/flowkit.py --index docs/flows` — rewrite `docs/flows/README.md` from the embedded specs.

Agents should read only a flow's `.md`: the `.html` carries the full stylesheet and the `.excalidraw` carries the
diagram plus the embedded spec, so either can cost several thousand tokens. The AGENTS.md "Context rules" say so,
and the generated `docs/flows/README.md` repeats it. Extract a spec only when changing the flow.

Generated files are never edited by hand. To change a flow: extract its spec to a scratch file outside the repo,
edit it, generate into the same folder, re-run `--index`, and delete the scratch file. Write new specs in a
scratch location too, never in the repo.

**Older flows without an embedded spec:**
- If the spec files still exist from the earlier setup (`~/.claude/projects/<project path with every "/" replaced
  by "-">/flow-specs/NN-slug.json`), regenerate each flow from them; that embeds the spec. Then tell the user the
  old folder is no longer needed (don't delete it yourself).
- Otherwise rebuild the spec from the flow's `.md` (text) and `.excalidraw` (nodes = rectangles with their bound
  text and stroke colour → kind; edges = arrows' start/end bindings) and regenerate, rather than hand-editing.

## Choosing flows

4–8 flows covering the system's spine: how a request is authenticated and reaches a handler; the core domain
lifecycle(s) (e.g. order → payment → fulfilment; pipeline run; membership); background/scheduled work; real-time
or async delivery; anything with a state machine. Number them in reading order, starting with the spine.
Use distinct `color`s (blue, indigo, teal, amber, wine, cyan) per flow.

## Writing a spec

Voice and structure (each flow):
- **lede** — one paragraph, the spine of the flow start to end, with arrows (→) and **bold** key steps.
- **meta** — `Source` (main files), `Branch`, plus one or two facts (transport, statuses, threshold…).
- **summary** — one line for the index table.
- **sections**, typically in this order:
  - optional `cards` — the 2–4 core concepts (who can do what, route groups, the core data structure);
  - `spine` "The flow" — numbered stages; each with `title`, `who` (route/function/actor), a `body` of 1–3
    sentences, and `facts`: `Trigger`, `Writes` (tables/keys/files), `Code` (`file.go:123` anchors);
  - `table` — status/reference tables (state machine, message types, thresholds, status codes);
  - `callouts` "Caveats worth knowing" — real discrepancies, surprising behaviour, known gaps; `warn: true` for
    ones that are bugs or risks;
  - `e2e` "One-line end-to-end · <concrete scenario>" — 6–9 steps, `bold` the decisive one.
- **diagram** — `columns` are lanes left→right (actor → service → checks/async → delivery → stores/external);
  12–20 `nodes` with short 1–3 line labels (`\n` for line breaks) and a `kind`: `source` (actors/inputs),
  `process`, `decision` (checks/guards), `store`, `external` (third-party services), `terminal` (end states,
  errors). `edges` with short labels; `dashed: true` for async or after-the-fact effects. Optional `notes`.

Layout tips (the engine stacks nodes per column in spec order, pulls a node down to the row of the node feeding
it, and routes column-skipping or box-crossing edges through the gaps between columns):
- List nodes in flow order so feeders are placed first.
- Prefer edges between adjacent columns; put stores in the last column.
- Fan-out from one decision node to several end states in the same column is fine — they route through the gutter.
- After generating, render and look. If arrows bunch up, reorder nodes or move one to another column.

## Accuracy

Every `file:line` must point at the right line at the time of writing: grep for the function/statement and copy
the line number. After any code change touching a flow, re-check its anchors. Caveats must be true of the current
code — read the code path, don't infer.

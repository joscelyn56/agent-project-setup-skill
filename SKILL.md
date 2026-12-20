---
name: project-setup
description: Set up or refresh a repo's agent docs — lean AGENTS.md (+ CLAUDE.md pointer) with a post-change checklist, CHANGES.md, docs/, System Flow diagrams, and token-saving context rules. Use to onboard a codebase, write AGENTS.md/CLAUDE.md, a changelog or flow diagrams, or cut agents' token usage.
---

# Project setup

This skill gives every project the same documentation setup, whichever coding agent or model is working on it. It
creates that setup in a new repo, or brings an existing one up to date. The goal is that any future session, in
any agent harness, opening only the project's instructions file, knows how the system works, what rules it must not
break, and what to update after every change.

`SKILL_DIR` below means the folder that holds this file. Run its scripts with `python3 SKILL_DIR/scripts/...`.

The pieces (create the ones that are missing, refresh the ones that exist):

| Piece | Where | Reference |
|---|---|---|
| Operational guide + mandatory checklist | `AGENTS.md`, plus `CLAUDE.md` containing only `@AGENTS.md` | `references/agents-md.md` |
| Changelog, one `## Phase N — Title` per change, newest first | `CHANGES.md` | `references/docs-and-changes.md` |
| Reference docs (api, architecture, data model, auth, …) + index | `docs/` | `references/docs-and-changes.md` |
| System Flows: narrative end-to-end walkthroughs with diagrams | `docs/flows/` | `references/flows.md` |
| Working preferences the user accepts (optional) | the agent's memory, never the repo | `references/preferences.md` |
| Context budget: what every session loads, and rules that keep agents from over-reading | AGENTS.md, ignore files | `references/agents-md.md` |

Read each reference file when you reach that step, not all up front.

## Workflow

1. **Survey before writing.** Read the entry point, routing, schema/models, config/env loading, tests, CI,
   Docker/deploy files, and any existing AGENTS.md, CLAUDE.md, GEMINI.md, `.cursor/rules`, `.github/copilot-instructions.md`,
   README, CHANGES.md, docs/. Note the branch (`git branch --show-current`). Everything you write must be traced
   from the source: a wrong doc is worse than none, because future sessions will trust it. Keep a list of real
   discrepancies you find (dead code, unsent notifications, stale comments, bugs) — they go in "Caveats" sections
   and in your final message, not silently fixed.

2. **Existing setup? Refresh, don't clobber.** If an instructions file or docs already exist, keep their
   project-specific rules and history, restructure into the standard layout, and correct anything the code
   contradicts. If the project has a full CLAUDE.md and no AGENTS.md, move its content into AGENTS.md and leave
   CLAUDE.md as the one-line pointer. Never delete CHANGES.md entries (archive old ones to `docs/changes/` when
   the file is long). Tell the user what you changed and why.

3. **AGENTS.md** — follow `references/agents-md.md`. Lean and operational, within its token budget: a "Where to
   look" map, structure, architecture, mandatory constraints, env vars, patterns, quiet build verification, context
   rules, then the checklist. Split large areas into nested AGENTS.md files; add agent ignore files the project's
   agents already use. Adapt the checklist to the files the project actually has.

4. **CHANGES.md and docs/** — follow `references/docs-and-changes.md`. Start CHANGES.md with an entry for this
   setup (and for any recent uncommitted or just-committed work in the session). Write the reference docs a
   newcomer would need; pick topics from what the code contains.

5. **System Flows** — follow `references/flows.md`. Choose 4–8 end-to-end flows, write one spec each in a scratch
   location outside the repo, and generate:
   ```bash
   python3 SKILL_DIR/scripts/flowkit.py /scratch/NN-slug.json docs/flows/NN-slug
   python3 SKILL_DIR/scripts/flowkit.py --index docs/flows
   ```
   The spec is embedded in the generated `.excalidraw`, so the scratch file can be thrown away afterwards. Then
   look at the output (see "Verify").

6. **Preferences** — follow `references/preferences.md`: offer the optional working preferences that aren't saved
   yet, and save only the ones the user accepts, where this agent keeps memory across sessions.

7. **Verify.**
   - Re-check every `file:line` reference and every factual claim you are unsure of against the source (grep the
     symbol, read the line). Fix the spec (`--extract`, edit, regenerate), not the generated files.
   - Look at one generated `.html` in a browser if you can; render each `.excalidraw`
     (`python3 SKILL_DIR/scripts/excalidraw_to_svg.py IN.excalidraw OUT.svg`, then view the SVG, or on macOS
     `qlmanage -t -s 1800 -o <dir> OUT.svg` for a PNG) and check that no arrow crosses a box and labels don't
     collide. Adjust node order/columns/edges in the spec and regenerate if needed. If you cannot view images,
     say so in your report rather than claiming the diagrams were checked.
   - If the project has a build/test command, run it — the setup must not break anything.
   - **Context report.** Run
     `python3 SKILL_DIR/scripts/context_report.py . --skills <this agent's skills folder> [--memory <its memory folder>]`
     and fix every warning about this project (AGENTS.md over budget, flow renderings not excluded, CHANGES.md too
     long). Long descriptions of other skills belong to the user: report them, don't edit them. On a refresh, run it
     before you change anything as well, so you can report the before and after numbers.

8. **Report.** Summarise what was created/changed, give the context report's per-session total (before → after on
   a refresh; `python3 SKILL_DIR/scripts/savings_report.py .` prints the comparison), list the discrepancies found
   in the code, and stop. Do not commit unless the user asks for that commit.

## Things this skill does not do

- **Embed itself in the repo.** Nothing committed may mention this skill, `flowkit.py`, or any home-folder path:
  the repo holds only the documents. (The spec inside each `.excalidraw` is plain data and names no tool.)
- **Permission settings.** Don't copy or widen an agent's permission allowlists (e.g. `.claude/settings*.json`,
  `.codex/config.toml`), and don't edit deny rules — that changes what the agent may do without asking, which is
  the user's call. If such a file is invalid or looks wrong, tell the user exactly what is wrong and let them fix it.
- **Code changes.** This is documentation and setup. If you find bugs, report them (and offer to fix them as a
  separate step).
- **Inventing history.** CHANGES.md starts at this setup; earlier work is "see git log" unless the user wants a
  reconstructed history.

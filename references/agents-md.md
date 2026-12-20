# AGENTS.md — structure and checklist

`AGENTS.md` is the project's instructions file: the open convention that most coding agents load at the start of
every session (Codex, Cursor, GitHub Copilot, Gemini CLI when configured, Amp, Jules, Zed and others). Claude Code
reads `CLAUDE.md` instead, so the project also gets a `CLAUDE.md` whose whole content is the import line:

```markdown
@AGENTS.md
```

Keep all content in AGENTS.md, so there is one copy to maintain. Add the same kind of pointer for another agent only
when the project already uses it and that agent can't be configured to read AGENTS.md (e.g. a `GEMINI.md` holding
`@AGENTS.md`). Never duplicate the content into several files.

AGENTS.md is loaded into every session and resent with every turn, so it must be **lean, operational and true**.
It is the index of rules and locations; detail lives in `docs/`, history in `CHANGES.md`.

**Budget: about 150 lines and 2,000 tokens** (check with `scripts/context_report.py`). Every line here is paid on
every turn of every session, while a line in docs/ is paid only when an agent needs it. So: catalogue-style detail
(every route, every table column, every env var default) goes to docs/ with a one-line pointer here; prefer a rule
plus a link over a paragraph; cut anything an agent can learn from one grep.

**Nested AGENTS.md** — in a monorepo or a repo with large, separate areas (`api/`, `web/`, `infra/`), give each
area a short AGENTS.md of its own (structure, constraints, build commands for that area). Agents load it only when
working inside that folder, and the root file keeps only what applies everywhere plus a list of the nested files.

## Layout

```markdown
# <Project> Project

<2–3 sentences: what the system is and does.> This file is the lean operational reference — keep it current
(see the checklist at the end). Change history lives in `CHANGES.md`; detailed reference docs live in `docs/`.

## Where to look
| Task | Read first |
|---|---|
| <common task, e.g. add an endpoint> | <the 1–3 files or docs that answer it, e.g. `routes.go`, `handlers/`, `docs/api.md`> |
<6–12 rows covering the changes this project actually gets. This map is what saves agents from exploring: keep it
current, and point at docs/ rather than repeating them.>

## Project Structure
- Language/framework/version; entry point(s)
- One bullet per top-level directory that matters, with what lives there
- `docs/` (index `docs/README.md`), `docs/flows/` (System Flows), `CHANGES.md`
- Deployment files

## Architecture
### <Subsystem> — one subsection per real subsystem (request flow, data layer, auth, real-time, jobs, integrations,
shutdown…). Name the key types/functions and files. State non-obvious behaviour (caching, idempotency, ordering).

## Key Constraints
### <Area> (mandatory) — rules a change must not break: authorization model, transactional/correctness rules,
import/layering rules (e.g. "pkg/x must not import services/"), security rules, data rules. Write each as a rule
plus the reason when the reason isn't obvious.
### Environment variables — table: Variable | Required | Purpose (defaults if any)

## Key Patterns
- House conventions a new change should follow (response helpers, service shape, naming, how to broadcast, etc.)

## Build & Run
<run commands>

## Build Verification
- Build, vet/lint, format check, tests (with race detector where relevant), integration-test prerequisites
  (databases, services, env) and how to tell a skipped run from a passing one.
- Give the **quiet form** of each command, the one that prints little on success and only failures otherwise
  (e.g. `go test ./... 2>&1 | grep -v '^ok'`, `pytest -q --no-header -rfE`, `npm test --silent`, `cargo test -q`,
  `make -s`). Test runs for a single package or file where the tool allows it.

## Context rules
- Read files by line range and search (grep/ripgrep) before opening whole files; use "Where to look" first.
- `docs/flows/`: read the `.md` of a flow. Never read its `.html` or `.excalidraw` (generated, large).
- `CHANGES.md`: read only the top entry unless asked for history.
- Don't paste full command output back; summarise it and quote only the failing lines.
- One task per session; start a new session for unrelated work. Save decisions to memory instead of re-explaining.

## Necessary Actions — MANDATORY CHECKLIST (after every fix, feature or refactor)
<see below>
```

## The checklist

End AGENTS.md with this list, keeping only items that apply and naming the project's real files:

1. **Comment the changes** — doc comments on new/changed exported functions; inline comments explaining WHY for
   non-obvious logic, concurrency and security decisions.
2. **Tests** — add or update tests for the behaviour changed; run the full Build Verification list.
3. **Update AGENTS.md Architecture** — new packages, services, tables, routes, background jobs.
4. **Update AGENTS.md Key Constraints** — new rules, env vars, import restrictions or patterns.
5. **Update CHANGES.md** — detailed entry; heading `## Phase N — Title` (next number); newest first, inserted
   directly under the `# <Project> Changelog` header; every entry has a phase number.
6. **Update docs/** — list the reference docs by name and what each covers; applies to bug fixes and refactors
   too whenever routes, schema, middleware, packages or behaviour change. New topic → new file + line in
   `docs/README.md`.
7. **Update docs/flows/ (System Flows)** — list the flows by folder. When a change touches a flow's subject,
   update all three files of that flow together and re-verify every `file:line` reference against current source.
   A new end-to-end flow gets a new numbered folder and a row in `docs/flows/README.md`. (Say nothing here about
   the skill or the generator — AGENTS.md is committed; how to regenerate lives in the skill and the preferences.)
8. **Update `.env.sample`** (or the project's equivalent) — every new env var, with a comment and default.
9. Project-specific sync items (e.g. "keep both schema copies in sync", "regenerate API client").
10. **Save to memory** — decisions and user feedback that the code and git history don't show, in the agent's
    persistent memory (never in the repo).
11. **Commits** — the project's commit rules: its existing convention plus any commit preferences the user accepted
    (`references/preferences.md`). Leave this item out when there are none.

12. **Keep the context lean** — AGENTS.md stays within budget (move detail to docs/), "Where to look" covers any
    new area, and CHANGES.md is archived when it passes ~300 lines (see `docs/changes/`).

Add a project's README, DEMO, infra or role-map documents to the list only when the project has them.

## Agent ignore files

Where the project already uses an agent with its own ignore file (`.cursorignore`, `.aiignore` for JetBrains Junie/AI Assistant, `.aiexclude` for Gemini/Android
Studio, `.aiderignore`, …), add the generated flow renderings and other large generated files (lockfiles, build
output, fixtures, vendored code) to it:

```
docs/flows/*/*.html
docs/flows/*/*.excalidraw
```

Don't create ignore files for agents the project doesn't use. These files only stop agents reading; they never
change what an agent may do, so they are not permission settings.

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

AGENTS.md is loaded into every session, so it must be **lean, operational and true**. It is the index of rules and
locations; detail lives in `docs/`, history in `CHANGES.md`. Aim for roughly 120–250 lines; large systems may need
more, but push catalogue-style detail (every route, every table column) into docs/.

## Layout

```markdown
# <Project> Project

<2–3 sentences: what the system is and does.> This file is the lean operational reference — keep it current
(see the checklist at the end). Change history lives in `CHANGES.md`; detailed reference docs live in `docs/`.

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
11. **Commits** — only when explicitly asked for that commit; plain descriptive messages, no phase/plan labels,
    no `Co-Authored-By` or other AI-attribution trailers.

Add a project's README, DEMO, infra or role-map documents to the list only when the project has them.

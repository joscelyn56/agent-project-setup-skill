# CHANGES.md and docs/

## CHANGES.md

```markdown
# <Project> Changelog

## Phase 2 — <Title of the newest change>

- **<What was wrong or what was added, in bold, as a sentence.>** Then what changed and how, in plain words.
- Schema changes, new/changed endpoints, env vars, background jobs.
- **Tests:** what covers it. **Files:** the main files touched.

## Phase 1 — <Older change>
...

## Earlier history

Work before Phase 1 is recorded only in `git log`.
```

Rules:
- Newest first; a new entry goes directly under the `# … Changelog` header.
- Every entry has a phase number — the next integer (sub-phases like `12.B` only if the project already uses them).
- Phase numbers belong here and in docs, **never in commit messages**.
- Write for a reader who wasn't there: what was broken or missing, what it does now, what to know.
- **Keep it short enough to skim.** Agents read only the top entry. When CHANGES.md passes about 300 lines, move
  the older entries (keep the newest ~10 phases) to `docs/changes/<year>.md`, newest first, with their headings
  unchanged, and replace them with one line under the last kept entry:
  `Older entries: [docs/changes/](docs/changes/).` Phase numbering continues; never renumber or drop entries.

## docs/

Flat reference docs: the exhaustive, per-topic reference (System Flows are the narrative layer on top). Pick the
topics the codebase actually has; typical set:

| File | Covers |
|---|---|
| `README.md` | Index table of all docs + pointers to `flows/` and, once it exists, `changes/` |
| `architecture.md` | Components/packages table, request flow, wiring, background work, shutdown |
| `api.md` | Every route/command: auth, request body, response shape, status codes, pagination, limits |
| `authentication.md` | Accounts, tokens, how credentials are sent, authorization matrix, rate limiting |
| `data-model.md` | Tables/collections, key columns, status state machines, caching keys/TTLs, migrations story |
| `realtime.md` / `jobs.md` / `integrations.md` | When the project has WebSockets/SSE, queues/schedulers, external services |
| `deployment.md` | Env var table (required/default/purpose), what degrades without optional services, Docker/compose/proxy, scaling, local dev and test prerequisites |

Write docs for on-demand reading: one topic per file, a short summary at the top, headings an agent can jump to
with a search, and no repetition of AGENTS.md. An agent should be able to answer a question by reading one section.

Style: tables for catalogues, short prose for behaviour, code formatting for identifiers. Every claim must match
the code — read the handler before documenting its status codes. Mention real oddities you find (unused types,
unenforced fields) rather than documenting intended behaviour the code doesn't have.

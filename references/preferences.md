# Working preferences (optional defaults)

Suggested working rules that fit this setup. They are defaults, not facts about the user: **offer them, and save
only the ones the user accepts.** Save them where the agent you are running in keeps memory between sessions, so
every future session follows them. Never put them in the repository.

## Ask first

1. Check what is already saved. Skip any default the user has already accepted, and never override an existing
   preference that says something different.
2. Show the rest as a short list, one line each (the "Summary" table below), and ask which to keep. Accept changes:
   the user may reword, drop or add rules.
3. If you can't ask (an unattended run), save none of them and list them in your final report instead.

| Default | Summary |
|---|---|
| commit-only-when-asked | Never commit, push, tag or open a PR without an explicit request |
| no-coauthor-line-in-commits | No `Co-Authored-By` or other AI-attribution lines in commits |
| no-phase-labels-in-commits | Plain descriptive commit messages; phase numbers stay in CHANGES.md |
| update-agents-md-after-work | Finish the AGENTS.md checklist before reporting work done |
| lint-fixes-behaviour-preserving | Lint cleanups must not change behaviour |
| autonomous-build-when-told | "Proceed till done" means no pauses between steps |

## Where to save them

Use the first of these that the current agent has:

1. **A persistent memory system** — save each preference there, one entry per preference, in that system's own
   format. Example, Claude Code: one file per preference in
   `~/.claude/projects/<project path with every "/" replaced by "-">/memory/` (e.g. `/home/me/src/app` →
   `-home-me-src-app`) using the frontmatter shown below, plus one line per file in that folder's
   `MEMORY.md` index under a `## Feedback` heading (create the index if missing).
2. **A user-level instructions file** that the agent loads in every project — add the preferences as a
   `## Working preferences` section, one bullet each (title, the rule, and its "Why"). Examples: Codex
   `~/.codex/AGENTS.md`; Gemini CLI `~/.gemini/GEMINI.md`. This file affects every project, so ask the user before
   writing to it the first time.
3. **Neither** (e.g. preferences live only in an app's settings screen, as with Cursor's User Rules) — give the
   user the text of the preferences, ready to paste, and say where it goes.

Memory indexes are loaded every session: keep each index line to one short sentence and the full text in the entry itself.

## The preferences

Each block below is written in the Claude Code memory format. For other agents keep the content (the rule, **Why**
and **How to apply**) and drop the frontmatter and `[[links]]`.

---
`feedback_commits.md`
```markdown
---
name: commit-only-when-asked
description: Never git commit, push, tag or open a PR unless the user asks for that specific one
metadata:
  type: feedback
---

Only run `git commit` when the user has explicitly asked for that specific commit. The same goes for `git push`, `git tag` and `gh pr create`.

**Why:** The user reviews work before it enters history; commits they didn't ask for make history unpredictable.
**How to apply:** "Go ahead" or "full approval" covers the task at hand (run, test, fix), never history changes. Leave changes uncommitted unless asked. Read-only git commands are always fine. See [[no-coauthor-line-in-commits]] and [[no-phase-labels-in-commits]].
```

`feedback_commit_coauthor.md`
```markdown
---
name: no-coauthor-line-in-commits
description: Never add a Co-Authored-By (or any AI-attribution) trailer to commit messages
metadata:
  type: feedback
---

Commit messages end with the body: no `Co-Authored-By:`, `Generated-by:`, `Assisted-by:` or similar lines, on every repo.

**Why:** Keeps commit history uniform and free of tool attribution.
**How to apply:** Every commit, however much of the code the agent wrote. See [[commit-only-when-asked]].
```

`feedback_commit_no_phase.md`
```markdown
---
name: no-phase-labels-in-commits
description: Commit messages carry no phase numbers or plan labels — just a plain descriptive message
metadata:
  type: feedback
---

Never put a phase number, plan label or finding code in a commit subject or body.

**Why:** Commit history should make sense on its own; phase numbers belong in CHANGES.md headings.
**How to apply:** Subject says what changed; body says what was wrong and what changed, in plain words. See [[no-coauthor-line-in-commits]].
```

`feedback_agents_md_update.md`
```markdown
---
name: update-agents-md-after-work
description: After every fix or feature, update AGENTS.md, CHANGES.md, docs/ and docs/flows/ (finish the AGENTS.md checklist) before reporting the work done
metadata:
  type: feedback
---

Before telling the user work is done, finish the "Necessary Actions" checklist at the end of AGENTS.md: AGENTS.md Architecture and Key Constraints, a new `## Phase N — Title` entry at the top of CHANGES.md, the relevant docs/ files, affected docs/flows/ flows, `.env.sample` for new env vars, and memory.

To update a flow, use the project-setup skill's flowkit.py: `--extract` the flow's embedded spec to a scratch file outside the repo, edit it, regenerate into the same `docs/flows/NN-slug` folder, then run `--index docs/flows`. Never hand-edit the generated files, and keep the skill, the script and scratch specs out of the repo.

**Why:** AGENTS.md is the main context for every session and docs/ and CHANGES.md are the project's record; stale docs mislead every session after them.
**How to apply:** Treat the checklist as blocking, for bug fixes and refactors too. Phase numbers go in CHANGES.md only, never in commits ([[no-phase-labels-in-commits]]).
```

`feedback_lint_behaviour_preserving.md`
```markdown
---
name: lint-fixes-behaviour-preserving
description: Lint/static-analysis findings are not bugs by default; cleanup fixes must not change behaviour
metadata:
  type: feedback
---

A lint finding is a hint, not proof of a bug: flagged code, especially code using reflection or generics, often works as intended.

**Why:** Working code may depend on the flagged behaviour; a "fix" that changes what is accepted, rejected or returned can break working setups.
**How to apply:** Before changing a flagged site, check whether reflection/generics are involved and confirm the rewrite is equivalent. In cleanup passes make only behaviour-preserving changes; behaviour changes go to the user as a decision. Call dead checks "dead", not "bugs".
```

`feedback_autonomous_build.md`
```markdown
---
name: autonomous-build-when-told
description: When the user says to proceed continuously till done, build straight through without stopping for approvals
metadata:
  type: feedback
---

When the user says something like "just proceed with the build continuously till you are done", carry out the whole implementation without pausing between steps.

**Why:** The user trusts the plan and wants throughput.
**How to apply:** Batch work and keep going; stop only when a failing build/test needs a design decision. This does not extend to commits — see [[commit-only-when-asked]].
```
---

`MEMORY.md` lines (Claude Code):
```markdown
## Feedback
- [Commit only when asked](feedback_commits.md) — no commit/push/tag/PR without an explicit request for that one
- [No co-author line](feedback_commit_coauthor.md) — never add Co-Authored-By or other AI attribution to commits
- [No phase labels in commits](feedback_commit_no_phase.md) — plain descriptive commit messages
- [Update AGENTS.md, CHANGES.md, docs/ and flows after work](feedback_agents_md_update.md) — finish the AGENTS.md checklist before reporting done
- [Lint fixes preserve behaviour](feedback_lint_behaviour_preserving.md) — findings aren't bugs by default; behaviour changes go to the user
- [Autonomous build when told](feedback_autonomous_build.md) — "proceed till done" means no pauses between steps
```

Include only the lines for the preferences the user accepted, and remove `[[links]]` to ones they didn't.

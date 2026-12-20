# project-setup

![Example flow diagram made by the skill, showing an online checkout from placing an order to the receipt, with code references such as orders.go:42. Below it, what the skill creates: AGENTS.md, docs/flows/, docs/ and CHANGES.md](assets/project-map.png)

An agent skill that sets up, audits or refreshes a repository's agent project setup. It works with any coding
agent or model that can read files and run Python:

- **AGENTS.md** — lean operational reference ending in a mandatory post-change checklist, read by most coding
  agents; plus a one-line **CLAUDE.md** (`@AGENTS.md`) so Claude Code reads the same file
- **CHANGES.md** — changelog, one `## Phase N — Title` entry per change, newest first
- **docs/** — reference docs (architecture, API, auth, data model, deployment, …)
- **docs/flows/** — System Flows: end-to-end walkthroughs, each as `.md` + styled `.html` + `.excalidraw` diagram
- **Preferences** — optional working preferences (such as "commit only when asked"); the agent asks which you want
  and saves those in its own memory
- **Context management** — keeps what every session loads small and stops agents over-reading, to cut token use:
  a token budget for AGENTS.md, a "Where to look" map, quiet test commands, context rules, nested AGENTS.md for
  large repos, changelog archiving, and agent ignore files for large generated files

Nothing about the skill is committed to the projects it sets up. Each flow's source spec is embedded in its
`.excalidraw` file, so any agent that can see the repository — local, in the cloud or on another machine — can
regenerate a flow without extra files.

## Install

The skill uses the `SKILL.md` format (name and description in the frontmatter, instructions below). Put
the `project-setup` folder somewhere permanent, then run one of these from inside it.

**Claude Code**

```bash
ln -s "$(pwd)" ~/.claude/skills/project-setup
```

**Codex CLI**

```bash
ln -s "$(pwd)" ~/.codex/skills/project-setup
```

**Other agents that support skills** — link this folder into that agent's skills folder (see its docs).

**Any other agent** — keep this folder anywhere and tell the agent:

> Read `/path/to/project-setup/SKILL.md` and follow it to set up this project.

Then ask the agent to "set up this project" (in Claude Code you can also type `/project-setup`).

## Layout

| Path | What |
|---|---|
| `SKILL.md` | Workflow the agent follows |
| `references/agents-md.md` | AGENTS.md structure and checklist |
| `references/docs-and-changes.md` | CHANGES.md and docs/ conventions |
| `references/flows.md` | System Flows format and spec writing |
| `references/preferences.md` | The optional preferences, and where each kind of agent saves them |
| `scripts/flowkit.py` | Builds a flow's `.md`, `.html` and `.excalidraw` from a JSON spec (`--example`, `--extract`, `--index`) |
| `scripts/flow.css` | Styling for the generated `.html` |
| `scripts/excalidraw_to_svg.py` | Renders a diagram to SVG for a quick visual check |
| `scripts/context_report.py` | Estimates the tokens a project costs every session and flags what is over budget |
| `scripts/savings_report.py` | Compares the instructions files before and after, with optional real measurements |

## Measuring token use

```bash
python3 scripts/context_report.py /path/to/repo --skills ~/.claude/skills
```

It lists what every session loads (instructions files with imports resolved, memory indexes, skill descriptions),
nested AGENTS.md files, CHANGES.md and the largest tracked files, then warns about anything over budget. Counts are
estimates (characters / 4), meant for comparing before and after.

## Checking the savings yourself

![Bar chart of the tokens one project's instructions and memory add to every session: 32,834 before, with a 404-line CLAUDE.md, and 4,906 after, with a short AGENTS.md and details moved to docs. Excludes the agent's own prompt and tools](assets/token-savings.png)

```bash
python3 scripts/savings_report.py /path/to/repo
```

It compares the instructions files from just before AGENTS.md was added with the ones you have now, and prints a
Markdown report (`--out FILE` saves it). Two options add real token counts, both for Claude Code:

- `--live` sends the same one-line request with the old files, the new files and no files, and reports the token counts
  the model's API returns. It makes three small requests on your account.
- `--sessions ~/.claude/projects/<project>` summarises what your past sessions used. It reads only the token counts.

The saving applies to the instructions files. An agent's own system prompt, tools and your conversation use tokens too,
so the saving is a smaller share of the whole session.

Requires Python 3 (standard library only).

## License

[MIT](LICENSE)

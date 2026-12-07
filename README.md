# project-setup

An agent skill that sets up, audits or refreshes a repository's agent project setup. It works with any coding
agent or model that can read files and run Python:

- **AGENTS.md** — lean operational reference ending in a mandatory post-change checklist, read by most coding
  agents; plus a one-line **CLAUDE.md** (`@AGENTS.md`) so Claude Code reads the same file
- **CHANGES.md** — changelog, one `## Phase N — Title` entry per change, newest first
- **docs/** — reference docs (architecture, API, auth, data model, deployment, …)
- **docs/flows/** — System Flows: end-to-end walkthroughs, each as `.md` + styled `.html` + `.excalidraw` diagram
- **Preferences** — standing working preferences saved in the agent's own memory

Nothing about the skill is committed to the projects it sets up. Each flow's source spec is embedded in its
`.excalidraw` file, so any agent that can see the repository — local, in the cloud or on another machine — can
regenerate a flow without extra files.

## Install

The skill uses the `SKILL.md` format (name and description in the frontmatter, instructions below). Run these from
the root of this repo.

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
| `references/preferences.md` | The standing preferences, and where each kind of agent saves them |
| `scripts/flowkit.py` | Builds a flow's `.md`, `.html` and `.excalidraw` from a JSON spec (`--example`, `--extract`, `--index`) |
| `scripts/flow.css` | Styling for the generated `.html` |
| `scripts/excalidraw_to_svg.py` | Renders a diagram to SVG for a quick visual check |

Requires Python 3 (standard library only).

#!/usr/bin/env python3
"""context_report — estimate the tokens a project costs an agent before it does any work.

Usage:
    python3 context_report.py [REPO] [--memory DIR]... [--skills DIR]... [--top N] [--budget TOKENS]

    REPO          repository root (default: current directory)
    --memory DIR  an agent memory folder whose MEMORY.md index is loaded every session (repeatable)
    --skills DIR  a skills folder; every */SKILL.md description is listed in every session (repeatable)
    --top N       how many of the largest tracked files to list (default 10)
    --budget T    token budget for the root instructions file (default 2000)

Token counts are estimates (characters / 4), good for comparing before and after, not for billing.
Sections:
  1. Loaded every session: root instructions files (with @imports resolved), memory indexes, skill descriptions.
  2. Loaded only in a subfolder: nested AGENTS.md files.
  3. Read on demand: CHANGES.md and the largest tracked files, with generated flow renderings marked, since an agent
     should read a flow's .md, never its .html or .excalidraw.
Ends with warnings for anything over its budget. Standard library only.
"""
import argparse
import os
import re
import subprocess

ROOT_FILES = ["AGENTS.md", "CLAUDE.md", "GEMINI.md", ".github/copilot-instructions.md", ".windsurfrules"]
IGNORE_FILES = [".cursorignore", ".aiignore", ".aiexclude", ".geminiignore", ".aiderignore"]
GENERATED = re.compile(r"^docs/flows/[^/]+/[^/]+\.(html|excalidraw)$")
IMPORT = re.compile(r"(?:^|\s)@([\w./~-]+\.md)\b")
CHANGES_LINES = 300
SKILL_DESC_TOKENS = 80


def tokens(text):
    return (len(text) + 3) // 4


def read(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return None


def with_imports(path, seen):
    """Text of path plus every @file.md it imports (Claude Code style), each file counted once."""
    real = os.path.realpath(path)
    if real in seen:
        return ""
    seen.add(real)
    text = read(path)
    if text is None:
        return ""
    out = [text]
    for m in IMPORT.finditer(text):
        target = os.path.expanduser(m.group(1))
        if not os.path.isabs(target):
            target = os.path.join(os.path.dirname(path), target)
        if os.path.isfile(target):
            out.append(with_imports(target, seen))
    return "".join(out)


def description(skill_md):
    """The description: line of a SKILL.md frontmatter (single-line form)."""
    text = read(skill_md) or ""
    m = re.match(r"---\n(.*?)\n---", text, re.S)
    if not m:
        return ""
    d = re.search(r"^description:\s*(.+)$", m.group(1), re.M)
    return d.group(1).strip() if d else ""


def tracked_files(repo):
    try:
        out = subprocess.run(["git", "-C", repo, "ls-files", "-z"], capture_output=True, check=True).stdout
        return [f for f in out.decode().split("\0") if f]
    except (OSError, subprocess.CalledProcessError):
        files = []
        for base, dirs, names in os.walk(repo):
            dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ("node_modules", "vendor")]
            files += [os.path.relpath(os.path.join(base, n), repo) for n in names]
        return files


def row(label, tok, extra=""):
    print("  %-60s %7s tok%s" % (label, "{:,}".format(tok), ("  " + extra) if extra else ""))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("repo", nargs="?", default=".")
    ap.add_argument("--memory", action="append", default=[])
    ap.add_argument("--skills", action="append", default=[])
    ap.add_argument("--top", type=int, default=10)
    ap.add_argument("--budget", type=int, default=2000)
    a = ap.parse_args()
    repo = os.path.abspath(a.repo)
    warn = []

    print("Context report for %s (estimates: characters / 4)\n" % os.path.basename(repo))
    print("1. Loaded every session")
    seen, baseline = set(), 0
    for name in ROOT_FILES:
        path = os.path.join(repo, name)
        if not os.path.isfile(path):
            continue
        text = with_imports(path, seen)
        t = tokens(text)
        baseline += t
        lines = (read(path) or "").count("\n")
        row(name, t, "%d lines%s" % (lines, "" if t else " (already counted via import)"))
        if name == "AGENTS.md" and (t > a.budget or lines > 150):
            warn.append("AGENTS.md is %d tokens / %d lines (budget %d tokens, 150 lines): move detail to docs/"
                        % (t, lines, a.budget))
    rules = os.path.join(repo, ".cursor", "rules")
    if os.path.isdir(rules):
        for n in sorted(os.listdir(rules)):
            t = tokens(read(os.path.join(rules, n)) or "")
            baseline += t
            row(".cursor/rules/" + n, t, "if always-applied")
    if not seen:
        warn.append("no AGENTS.md or other instructions file: agents will explore the repo to orient themselves")
    for d in a.memory:
        t = tokens(read(os.path.join(d, "MEMORY.md")) or "")
        baseline += t
        row("memory index " + os.path.join(os.path.basename(os.path.normpath(d)), "MEMORY.md"), t)
    skill_total = 0
    for d in a.skills:
        d = os.path.expanduser(d)
        if not os.path.isdir(d):
            continue
        for n in sorted(os.listdir(d)):
            desc = description(os.path.join(d, n, "SKILL.md"))
            if desc:
                t = tokens(desc)
                skill_total += t
                if t > SKILL_DESC_TOKENS:
                    warn.append("skill %r description is %d tokens (aim for under %d)" % (n, t, SKILL_DESC_TOKENS))
        row("skill descriptions in %s" % d, skill_total)
    baseline += skill_total
    print("  %-60s %7s tok\n" % ("TOTAL per session, before any work", "{:,}".format(baseline)))

    files = tracked_files(repo)
    nested = [f for f in files if f.endswith("/AGENTS.md")]
    if nested:
        print("2. Loaded only when working in that folder")
        for f in nested:
            row(f, tokens(read(os.path.join(repo, f)) or ""))
        print()

    print("3. Read on demand")
    changes = read(os.path.join(repo, "CHANGES.md"))
    if changes is not None:
        n = changes.count("\n")
        row("CHANGES.md (agents should read only the top entry)", tokens(changes), "%d lines" % n)
        if n > CHANGES_LINES:
            warn.append("CHANGES.md is %d lines: move older entries to docs/changes/" % n)
    sized = []
    for f in files:
        try:
            sized.append((os.path.getsize(os.path.join(repo, f)), f))
        except OSError:
            pass
    sized.sort(reverse=True)
    print("  Largest tracked files:")
    for size, f in sized[:a.top]:
        row("  " + f, (size + 3) // 4, "generated, don't read" if GENERATED.match(f) else "")
    gen = [f for _, f in sized if GENERATED.match(f)]
    if gen:
        gen_tok = sum((s + 3) // 4 for s, f in sized if GENERATED.match(f))
        row("  all generated flow renderings (%d files)" % len(gen), gen_tok)
        rules_text = "".join(read(p) or "" for p in seen)  # every instructions file loaded above
        skip_rule = re.search(r"^.*\.excalidraw.*\b(never read|don't read|do not read|skip)\b|"
                              r"^.*\b(never read|don't read|do not read|skip)\b.*\.excalidraw", rules_text, re.M | re.I)
        if not skip_rule:
            warn.append("no instructions file tells agents to skip docs/flows .html/.excalidraw files (%s tokens)"
                        % "{:,}".format(gen_tok))
    present = [n for n in IGNORE_FILES if os.path.isfile(os.path.join(repo, n))]
    print("  Agent ignore files: %s" % (", ".join(present) if present else "none"))

    print("\nWarnings:" if warn else "\nNo warnings.")
    for w in warn:
        print("  - " + w)


if __name__ == "__main__":
    main()

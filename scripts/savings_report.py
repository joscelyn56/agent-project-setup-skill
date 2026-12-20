#!/usr/bin/env python3
"""savings_report — compare what a project's instructions cost before and after a change, in Markdown.

Usage:
    python3 savings_report.py [REPO] [--before REF] [--after REF] [--live] [--sessions DIR] [--out FILE]

    REPO            repository root (default: current directory)
    --before REF    git ref of the old version (default: the parent of the commit that added AGENTS.md, or HEAD when
                    AGENTS.md is not committed yet)
    --after REF     git ref of the new version (default: the files on disk)
    --entry FILE    the instructions file your agent loads (default: CLAUDE.md, else AGENTS.md). @imports are followed.
    --live          also measure both versions with the Claude Code CLI. Sends the instructions files to the model in
                    three one-line requests, which count towards your usage.
    --model NAME    model for --live (default: haiku)
    --sessions DIR  also summarise the real usage in Claude Code's session logs (~/.claude/projects/<project>), split at
                    the date of the change. Reads token counts only; no message text is printed.
    --out FILE      write the report to FILE as well as printing it

Three kinds of evidence, weakest to strongest claim:
  1. Estimate (always): characters / 4 for the instructions files at each version. Repeatable by anyone with the repo.
  2. Measured (--live): the token counts the model's API returns. Everything else is held the same, so the difference
     is what the change saves at the start of a session.
  3. Session logs (--sessions): what real sessions used. Tasks, models and tools differ between sessions, so this shows
     scale; it does not prove cause.
Standard library only.
"""
import argparse
import concurrent.futures
import datetime
import glob
import json
import os
import posixpath
import shutil
import statistics
import subprocess
import sys
import tempfile

from context_report import IMPORT, tokens


def git(repo, *args):
    """stdout of a git command, or None when it fails."""
    r = subprocess.run(["git", "-C", repo] + list(args), capture_output=True)
    return r.stdout.decode("utf-8", "replace") if r.returncode == 0 else None


def loader(repo, ref):
    """A function path -> text for the files at ref, or on disk when ref is None."""
    def from_git(path):
        return git(repo, "show", "%s:%s" % (ref, path))

    def from_disk(path):
        full = os.path.realpath(os.path.join(repo, path))
        if not full.startswith(os.path.realpath(repo) + os.sep) or not os.path.isfile(full):
            return None
        with open(full, encoding="utf-8", errors="replace") as f:
            return f.read()
    return from_git if ref else from_disk


def loaded_files(load, entry):
    """{path: text} for entry and everything it @imports inside the repo, each file once."""
    files, queue = {}, [entry]
    while queue:
        path = queue.pop(0)
        if path in files:
            continue
        text = load(path)
        if text is None:
            continue
        files[path] = text
        for m in IMPORT.finditer(text):
            target = posixpath.normpath(posixpath.join(posixpath.dirname(path), m.group(1)))
            if not m.group(1).startswith(("/", "~")) and not target.startswith(".."):
                queue.append(target)
    return files


def version_files(load, entry):
    for name in ([entry] if entry else ["CLAUDE.md", "AGENTS.md"]):
        files = loaded_files(load, name)
        if files:
            return files
    return {}


def change_commit(repo, after):
    """The commit that first added AGENTS.md, as seen from after (or HEAD)."""
    out = git(repo, "log", "--diff-filter=A", "--format=%H", after or "HEAD", "--", "AGENTS.md")
    return out.split()[-1] if out and out.split() else None


def prompt_tokens(usage):
    return sum(usage.get(k) or 0 for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))


def live_run(files, model):
    """(prompt tokens, model id) the API reports for a one-line prompt in a folder holding only files."""
    with tempfile.TemporaryDirectory() as d:
        for path, text in files.items():
            full = os.path.join(d, path)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "w", encoding="utf-8") as f:
                f.write(text)
        cmd = ["claude", "-p", "Reply with OK.", "--model", model, "--output-format", "json", "--tools", "",
               "--strict-mcp-config", "--setting-sources", "project", "--disable-slash-commands",
               "--no-session-persistence"]
        r = subprocess.run(cmd, cwd=d, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=300)
    try:
        out = json.loads(r.stdout)
    except ValueError:
        raise RuntimeError((r.stderr or r.stdout).strip()[:300] or "no output")
    if out.get("is_error") or out.get("num_turns") != 1:
        raise RuntimeError(str(out.get("result") or "expected one turn, got %s" % out.get("num_turns"))[:300])
    return prompt_tokens(out["usage"]), ", ".join(out.get("modelUsage") or [model])


def session_stats(directory, cutoff):
    """(before, after) lists of {first, total, requests}; forked copies of one session are counted once."""
    best = {}
    for path in glob.glob(os.path.join(os.path.expanduser(directory), "*.jsonl")):
        usage, first_id, start = {}, None, None
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                try:
                    d = json.loads(line)
                except ValueError:
                    continue
                m = d.get("message")
                if d.get("type") != "assistant" or d.get("isSidechain") or not isinstance(m, dict):
                    continue
                if not m.get("usage") or not prompt_tokens(m["usage"]) or not d.get("timestamp"):
                    continue
                if first_id is None:
                    first_id, start = m.get("id"), d["timestamp"]
                usage[m.get("id")] = m["usage"]
        if first_id is None:
            continue
        item = {"first": prompt_tokens(usage[first_id]), "requests": len(usage),
                "total": sum(prompt_tokens(u) + (u.get("output_tokens") or 0) for u in usage.values()),
                "start": datetime.datetime.fromisoformat(start.replace("Z", "+00:00"))}
        if first_id not in best or item["requests"] > best[first_id]["requests"]:
            best[first_id] = item
    items = list(best.values())
    return [i for i in items if i["start"] < cutoff], [i for i in items if i["start"] >= cutoff]


def n(x):
    return "{:,}".format(int(round(x)))


def change(before, after):
    if not before:
        return "n/a"
    pct = 100.0 * (before - after) / before
    return "%.0f%% %s" % (abs(pct), "less" if pct >= 0 else "more")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("repo", nargs="?", default=".")
    ap.add_argument("--before")
    ap.add_argument("--after")
    ap.add_argument("--entry")
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--model", default="haiku")
    ap.add_argument("--sessions")
    ap.add_argument("--out")
    a = ap.parse_args()
    failed = None
    top = git(a.repo, "rev-parse", "--show-toplevel")
    if top is None:
        sys.exit("not a git repository: " + a.repo)
    repo = top.rstrip("\n")
    if git(repo, "rev-parse", "--verify", "--quiet", "HEAD") is None:
        sys.exit("this repository has no commits yet, so there is no old version to compare with")
    for ref in (a.before, a.after):
        if ref and git(repo, "rev-parse", "--verify", "--quiet", ref + "^{commit}") is None:
            sys.exit("unknown git ref: " + ref)

    commit = change_commit(repo, a.after)
    before_ref = a.before
    if not before_ref:
        before_ref = commit + "^" if commit else "HEAD"
        if git(repo, "rev-parse", "--verify", "--quiet", before_ref + "^{commit}") is None:
            sys.exit("AGENTS.md was there from the first commit; pass --before REF to choose the old version")
    before = version_files(loader(repo, before_ref), a.entry)
    after = version_files(loader(repo, a.after), a.entry)
    if not after:
        sys.exit("no CLAUDE.md or AGENTS.md in the new version")
    b_est, a_est = sum(map(tokens, before.values())), sum(map(tokens, after.values()))

    short = git(repo, "rev-parse", "--short", before_ref).strip()
    after_name = git(repo, "rev-parse", "--short", a.after).strip() if a.after else "files on disk"
    L = ["# Token savings report: %s" % os.path.basename(repo), "",
         "Before: `%s`. After: `%s`." % (short, after_name), "",
         "## 1. Instructions files (estimate)", "",
         "Loaded at the start of every session. Estimated as characters / 4.", "",
         "| File | Before | After |", "|---|---:|---:|"]
    for path in sorted(set(before) | set(after)):
        L.append("| `%s` | %s | %s |" % (path, n(tokens(before[path])) if path in before else "-",
                                         n(tokens(after[path])) if path in after else "-"))
    L += ["| **Total** | **%s** | **%s** (%s) |" % (n(b_est), n(a_est), change(b_est, a_est)), "",
          "Not included: the agent's own system prompt and tools, saved memory, and skill descriptions.", ""]

    if a.live:
        L += ["## 2. Measured by the model's API", ""]
        if not shutil.which("claude"):
            sys.exit("--live needs the Claude Code CLI (`claude`) on your PATH")
        live = None
        with concurrent.futures.ThreadPoolExecutor(3) as pool:
            runs = [pool.submit(live_run, f, a.model) for f in ({}, before, after)]
            try:
                live = [r.result() for r in runs]
            except (RuntimeError, subprocess.TimeoutExpired) as e:
                failed = str(e)
        if failed:
            print("live measurement failed: " + failed, file=sys.stderr)
            L += ["Not measured: the Claude Code CLI returned an error.", ""]
        else:
            (base, model), (b_live, _), (a_live, _) = live
            L += ["Prompt tokens reported for the same one-line request, with tools, MCP servers, skills and user settings",
                  "switched off. Model: `%s`." % model, "",
                  "| | Before | After |", "|---|---:|---:|",
                  "| Whole request | %s | %s |" % (n(b_live), n(a_live)),
                  "| Same request with no instructions files | %s | %s |" % (n(base), n(base)),
                  "| **Instructions files alone** | **%s** | **%s** (%s) |"
                  % (n(b_live - base), n(a_live - base), change(b_live - base, a_live - base)), "",
                  "**Saved at the start of each session: %s tokens.**" % n(b_live - a_live), ""]

    if a.sessions:
        L += ["## %d. Real sessions (Claude Code logs)" % (3 if a.live else 2), ""]
        if not os.path.isdir(os.path.expanduser(a.sessions)):
            sys.exit("no such folder: " + a.sessions)
        when = git(repo, "show", "-s", "--format=%cI", commit or before_ref)
        cutoff = (datetime.datetime.fromisoformat(when.strip().replace("Z", "+00:00")) if commit
                  else datetime.datetime.now(datetime.timezone.utc))
        sb, sa = session_stats(a.sessions, cutoff)
        L += ["Split at %s, when AGENTS.md was %s. Medians; subagents are left out, and totals count cached tokens"
              % (cutoff.strftime("%Y-%m-%d %H:%M"), "committed" if commit else "not committed yet"),
              "each time they are reused.", "",
              "| | Before | After |", "|---|---:|---:|", "| Sessions | %d | %d |" % (len(sb), len(sa))]
        for label, key in (("First request, everything included", "first"), ("Requests per session", "requests"),
                           ("Total tokens per session", "total")):
            L.append("| %s | %s | %s |" % (label, *(n(statistics.median(i[key] for i in s)) if s else "-"
                                                    for s in (sb, sa))))
        L.append("")
        if sb:
            first = statistics.median(i["first"] for i in sb)
            L += ["The estimated saving of %s tokens is about %.0f%% of a typical first request before the change."
                  % (n(b_est - a_est), 100.0 * (b_est - a_est) / first), ""]
        L += ["Sessions differ in task, model and tools, so use these numbers for scale, not as proof of the saving."
              + ("" if min(len(sb), len(sa)) >= 5 else " There are fewer than 5 sessions on at least one side."), ""]

    report = "\n".join(L).rstrip() + "\n"
    print(report, end="")
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(report)
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()

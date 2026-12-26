#!/usr/bin/env python3
"""Per-worktree local net Git-change record; no raw prompts or source contents."""
import argparse
import datetime
import json
import os
from pathlib import Path
import subprocess
import sys

def git(*args):
    return subprocess.check_output(["git", *args], stderr=subprocess.PIPE)

def timestamp():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def safe(s):
    if not s or len(s) > 240 or any(ord(c) < 32 for c in s):
        raise ValueError("Use a short, redacted single-line task summary; no secrets.")
    return s

def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action", required=True)
    start = sub.add_parser("start")
    for field in ("issue", "provider", "role", "instruction"):
        start.add_argument("--" + field, required=True, type=safe)
    start.add_argument("--model", default="not recorded", type=safe)
    start.add_argument("--effort", type=safe)
    finish = sub.add_parser("finish")
    finish.add_argument("--status", required=True, choices=["completed", "blocked", "failed", "aborted"])
    def nonnegative(value):
        number = int(value)
        if number < 0:
            raise argparse.ArgumentTypeError("Token count must be nonnegative")
        return number
    for kind in ("input", "output", "cached", "reasoning"):
        finish.add_argument("--" + kind + "-tokens", type=nonnegative)
    finish.add_argument("--estimated-cost", type=safe, help="Client-reported estimate, decimal string")
    finish.add_argument("--cost-currency", type=safe)
    args = p.parse_args()
    if args.action == "finish":
        import re
        if bool(args.estimated_cost) != bool(args.cost_currency):
            p.error("Supply both estimated cost and currency or neither.")
        if args.estimated_cost and (not re.fullmatch(r"\d+(?:\.\d+)?", args.estimated_cost) or not re.fullmatch(r"[A-Z]{3}", args.cost_currency)):
            p.error("Expected nonnegative decimal cost and three-letter currency.")
    os.umask(0o077)
    root = Path(os.fsdecode(git("rev-parse", "--show-toplevel")).strip())
    os.chdir(root)
    local = root / ".local"
    if local.is_symlink():
        raise ValueError("Refusing symlink log directory")
    if subprocess.run(["git", "check-ignore", "-q", ".local/agent-activity.jsonl"]).returncode != 0:
        raise ValueError("Log path must be Git-ignored; check .gitignore.")
    local.mkdir(mode=0o700, exist_ok=True)
    if local.stat().st_mode & 0o077:
        raise ValueError(".local directory must be private (chmod 700 after review)")
    active, log = local / "active-task.json", local / "agent-activity.jsonl"
    if active.is_symlink() or log.is_symlink():
        raise ValueError("Refusing symlink log files")
    branch = git("symbolic-ref", "--short", "HEAD").decode().strip()
    head = git("rev-parse", "HEAD").decode().strip()
    if args.action == "start":
        if git("status", "--porcelain", "-z"):
            raise ValueError("Start on a clean worktree; preserve existing work.")
        record = dict(started_at=timestamp(), issue=args.issue, provider=args.provider,
                      model=args.model, role=args.role, instruction_summary=args.instruction,
                      effort=args.effort,
                      branch=branch, base_sha=head)
        with active.open("x", encoding="utf-8") as f:
            json.dump(record, f)
        print("Started local task log.")
        return
    record = json.loads(active.read_text())
    if branch != record["branch"]:
        raise ValueError("Branch changed; recover task in original worktree.")
    # --no-renames counts deletions/additions as separate paths; net, not generated churn.
    stats = git("diff", "--no-renames", "--numstat", "-z", record["base_sha"], "--").split(b"\0")
    added = deleted = binary = files = 0
    for row in filter(None, stats):
        a, d, _ = row.split(b"\t", 2)
        files += 1
        if a == b"-" or d == b"-":
            binary += 1
        else:
            added += int(a)
            deleted += int(d)
    untracked = len([x for x in git("ls-files", "--others", "--exclude-standard", "-z").split(b"\0") if x])
    record.update(ended_at=timestamp(), head_sha=head, status=args.status,
                  tracked_files_changed=files, lines_added=added, lines_deleted=deleted,
                  binary_files=binary, untracked_files_excluded=untracked)
    for kind in ("input", "output", "cached", "reasoning"):
        key = kind + "_tokens"
        count = getattr(args, key)
        if count is not None:
            record[key] = count
    if args.estimated_cost is not None:
        record["estimated_cost"] = args.estimated_cost
        record["cost_currency"] = args.cost_currency
    with log.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=True) + "\n")
    active.unlink()
    print(f"Recorded {files} tracked files, +{added}/-{deleted} lines, {binary} binary, {untracked} untracked excluded.")
if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        print(f"Log not completed: {type(exc).__name__}: {exc}", file=sys.stderr)
        sys.exit(1)

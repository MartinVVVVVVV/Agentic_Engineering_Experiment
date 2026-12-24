#!/usr/bin/env python3
"""Import a reviewed sibling standards snapshot into a project; no network or overwrites."""
import argparse
import hashlib
from pathlib import Path
import subprocess
import sys

DOCS = (
    "ENGINEERING-STACK.md", "CODING-STANDARDS.md", "SECURITY-PRACTICE.md",
    "COMMANDS.md", "AGENT-WORKFLOW.md", "ENGINEERING-OPERATING-MODEL.md",
    "TOOL-SUPPORT.md", "LEARNING-ACTIONS.md",
)
SKILLS = ("product-discovery", "working-backwards", "solution-rfc", "solution-design")
ROLES = ("product-analyst.md", "engineering-lead.md", "security-engineer.md")

def inspect_path(path):
    """Refuse symlink components and non-directory ancestors; do not follow links."""
    for parent in reversed(path.parents):
        if parent.is_symlink() or (parent.exists() and not parent.is_dir()):
            raise ValueError(f"Unsafe path component: {parent}")
    if path.is_symlink():
        raise ValueError(f"Refusing symlink: {path}")

def source_revision(source):
    if (source / ".git").exists():
        def git(*args):
            return subprocess.check_output(["git", "-C", str(source), *args], text=True).strip()
        if Path(git("rev-parse", "--show-toplevel")).resolve() != source:
            raise ValueError("Standards source must be the repository root.")
        if git("status", "--porcelain", "--untracked-files=all"):
            raise ValueError("Standards checkout is dirty. Review/commit changes and use an approved revision.")
        return git("rev-parse", "HEAD")
    return "exported snapshot (no Git commit available; human review required)"

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", choices=["full", "prototype", "skills"])
    parser.add_argument("target", type=Path)
    args = parser.parse_args()
    source = Path(__file__).resolve().parent
    target = args.target.absolute()
    inspect_path(target)
    target = target.resolve()
    if target == source or source in target.parents or target in source.parents:
        raise ValueError("Use a separate project directory, not the standards directory or its parent/child.")
    revision = source_revision(source)
    mapping = {}
    for skill in SKILLS:
        for client in (".claude", ".agents"):
            mapping[f"{client}/skills/{skill}/SKILL.md"] = f"{skill}.skill.md"
    if args.profile != "skills":
        mapping.update({name: name for name in ("AGENTS.md", "CLAUDE.md")})
        mapping.update({f"docs/engineering/{name}": name for name in DOCS})
        mapping.update({f".claude/agents/{name}": name for name in ROLES})
    planned = {}
    for dest, name in mapping.items():
        src = source / name
        inspect_path(src)
        if not src.is_file():
            raise ValueError(f"Missing standards source: {name}. Extract the complete reviewed bundle.")
        data = src.read_bytes()
        if (source / ".git").exists():
            # Match tracked HEAD bytes, not an ignored/untracked local substitute.
            tracked = subprocess.check_output(["git", "-C", str(source), "show", f"HEAD:{name}"])
            if tracked != data:
                raise ValueError(f"Standards source differs from checked-out commit: {name}")
        planned[dest] = data
    if args.profile != "skills":
        profile = ("# Engineering profile\n\n"
                   + ("Full — apply the complete engineering lifecycle.\n" if args.profile == "full" else
                      "Prototype — disposable synthetic learning only. Full standards and shared security policy apply; lifecycle exceptions are defined in root AGENTS.md. No production release. Promote only by human approval and reviewed profile change.\n"))
        planned["docs/engineering/PROFILE.md"] = profile.encode()
        lines = ["# Standards origin", "", "Snapshot: v0.9", f"Source revision: {revision}",
                 "", "Verify the source was reviewed/approved before use. Record the approved remote repository/tag in the project PR if available. The hashes identify exact imported bytes; they are not a signature.",
                 "", "| Imported project path | Source filename | SHA-256 |", "|---|---|---|"]
        for dest, name in sorted(mapping.items()):
            lines.append(f"| `{dest}` | `{name}` | `{hashlib.sha256(planned[dest]).hexdigest()}` |")
        planned["docs/engineering/STANDARDS-ORIGIN.md"] = ("\n".join(lines)+"\n").encode()
    # Preflight every file: no partial import because of known mismatches.
    for dest, data in planned.items():
        out = target / dest
        inspect_path(out)
        if out.exists() and (not out.is_file() or out.read_bytes() != data):
            raise ValueError(f"Existing file differs: {dest}. Preserve it; reconcile through a reviewed standards upgrade PR. No import performed.")
    for dest, data in planned.items():
        out = target / dest
        if out.exists():
            print(f"Preserved identical: {dest}")
        else:
            out.parent.mkdir(parents=True, exist_ok=True)
            with out.open("xb") as stream:
                stream.write(data)
            print(f"Imported: {dest}")
    print(f"Standards import complete — {args.profile}, {revision}.")

if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        print(f"Standards import stopped: {error}", file=sys.stderr)
        sys.exit(1)

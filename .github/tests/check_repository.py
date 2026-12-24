"""L0 repository checks: verify imported policy integrity and script syntax.

No application tests, dependency installs, network calls or secret reads.
Run from the repository root. Exit nonzero on any violation.
"""
import ast
import hashlib
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys


def main():
    root = Path(subprocess.check_output(["git", "rev-parse", "--show-toplevel"], text=True).strip())
    tracked = set(subprocess.check_output(["git", "ls-files", "-z"], cwd=root).decode().rstrip("\0").split("\0"))
    errors = []
    required = {
        "AGENTS.md", "CLAUDE.md", "README.md", ".gitignore",
        "docs/engineering/PROFILE.md", "docs/engineering/STANDARDS-ORIGIN.md",
        "docs/engineering/ENGINEERING-STACK.md", "docs/engineering/TOOL-SUPPORT.md",
        "docs/testing/TESTING-STRATEGY.md", ".github/dependabot.yml",
    }
    for missing in sorted(required - tracked):
        errors.append(f"Required file not tracked: {missing}")

    manifest = root / "docs/engineering/STANDARDS-ORIGIN.md"
    entries = {}
    if manifest.is_file() and not manifest.is_symlink():
        for line in manifest.read_text(encoding="utf-8").splitlines():
            if not line.startswith("| `"):
                continue
            match = re.fullmatch(r"\| `([^\x60]+)` \| `([^\x60]+)` \| `([a-f0-9]{64})` \|", line)
            if not match:
                errors.append("Malformed provenance row")
                continue
            name, _, digest = match.groups()
            path = PurePosixPath(name)
            if path.is_absolute() or ".." in path.parts or name not in tracked or name in entries:
                errors.append(f"Invalid or duplicate provenance path: {name}")
                continue
            entries[name] = digest
            target = root / name
            if not target.is_file() or target.is_symlink() or not target.resolve().is_relative_to(root):
                errors.append(f"Missing or unsafe import: {name}")
            elif hashlib.sha256(target.read_bytes()).hexdigest() != digest:
                errors.append(f"Imported standards hash mismatch: {name}")
    for name in sorted({"AGENTS.md", "CLAUDE.md", "docs/engineering/ENGINEERING-STACK.md",
                        "docs/engineering/TOOL-SUPPORT.md"} - entries.keys()):
        errors.append(f"Missing required provenance entry: {name}")

    python_count = shell_count = 0
    for name in sorted(tracked):
        if not name:
            continue
        path = root / name
        if path.is_symlink() or not path.is_file() or not path.resolve().is_relative_to(root):
            errors.append(f"Unsafe or missing tracked file: {name}")
            continue
        base = path.name
        if base == ".env" or (base.startswith(".env.") and base != ".env.example"):
            errors.append(f"Forbidden tracked environment file: {name}")
        if path.suffix == ".py":
            python_count += 1
            try:
                ast.parse(path.read_bytes(), filename=name)
            except (SyntaxError, ValueError):
                errors.append(f"Python syntax invalid: {name}")
        elif path.suffix == ".sh":
            shell_count += 1
            if subprocess.run(["bash", "-n", str(path)], cwd=root, capture_output=True).returncode:
                errors.append(f"Bash syntax invalid: {name}")
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(f"PASS: {len(entries)} provenance hashes, {python_count} Python and {shell_count} Bash syntax checks; required files and environment-file policy.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env bash
# One explicit execution after human review of exact dependency versions; no credentials.
set -euo pipefail
if [[ $# != 1 || ! -f "$1" ]]; then
  echo "Usage: bash scripts/quality/setup-dependencies.sh APPROVED_VERSIONS.json" >&2
  exit 2
fi
python3 - "$1" <<'PY'
import json, pathlib, re, shutil, subprocess, sys
v=json.loads(pathlib.Path(sys.argv[1]).read_text())
root=pathlib.Path.cwd()
required={"frontend":{"eslint","@eslint/js","typescript","typescript-eslint","prettier","vitest","@vitest/coverage-v8"},
          "backend":{"ruff","pytest","pytest-cov","hypothesis","testcontainers"}}
if set(v) != set(required):
    sys.exit("Expected frontend and backend version maps.")
for component, expected in required.items():
    if not isinstance(v[component],dict) or set(v[component])!=expected:
        sys.exit("Exact standard dependency names required; extras separately approved.")
    if any(not isinstance(x,str) or not re.fullmatch(r"[0-9]+(?:\.[0-9]+){1,3}(?:[a-z]+[0-9]+)?",x) for x in v[component].values()):
        sys.exit("Populate approved exact stable versions first.")
for tool in ("pnpm","uv"):
    if not shutil.which(tool): sys.exit(f"Install approved {tool} first.")
for path in ("frontend/package.json","backend/pyproject.toml"):
    if not (root/path).is_file(): sys.exit(f"Create real framework manifest {path} first.")
subprocess.run(["pnpm","add","--save-dev","--save-exact",*[f"{k}@{x}" for k,x in v["frontend"].items()]],cwd=root/"frontend",check=True)
subprocess.run(["uv","add","--dev",*[f"{k}=={x}" for k,x in v["backend"].items()]],cwd=root/"backend",check=True)
print("Review lockfiles and configure actual checks before committing. Partial failure requires reconciliation, not blind retry.")
PY

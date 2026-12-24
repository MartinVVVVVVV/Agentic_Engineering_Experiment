#!/usr/bin/env bash
# Engineering Stack scaffolder, snapshot v0.9 (2026-12-23)
# Bash 3.2+ compatible syntax (macOS default Bash). No downloads, package installs,
# Git initialisation, remotes, credentials, or runnable CI workflows.
set -euo pipefail

usage() {
  printf 'Usage: bash bootstrap-prototype.sh TARGET_DIRECTORY\n'
  printf 'Imports reviewed sibling standards/skills and creates missing templates; no overwrites.\n'
}
if [[ ${1:-} == "-h" || ${1:-} == "--help" ]]; then
  usage
  exit 0
fi
if [[ $# -ne 1 || -z "$1" ]]; then
  usage >&2
  exit 2
fi

# Import authoritative files from this script's reviewed standards bundle, not a stale embedded copy.
source_dir=$(cd -P "$(dirname "${BASH_SOURCE[0]}")" && pwd)
if [[ ! -f "$source_dir/import-standards.py" ]]; then
  printf 'Missing import-standards.py; extract the complete reviewed Engineering Stack bundle.\n' >&2
  exit 1
fi
python3 "$source_dir/import-standards.py" prototype "$1"
target=$1
case "$target" in
  /*) ;;
  *) target="$PWD/$target" ;;
esac

if [[ -L "$target" || ( -e "$target" && ! -d "$target" ) ]]; then
  printf 'Refusing non-directory/symlink target: %s\n' "$target" >&2
  exit 1
fi
mkdir -p "$target"
cd -P "$target"
printf 'Scaffolding: %s\n' "$PWD"

# All relative directory paths are fixed in the script, not user-controlled.
# Validate each parent so a pre-existing symlink inside the repo cannot redirect
# a template outside the selected repo. No overwrite even on rerun.
ensure_dir() {
  local path=$1 parent
  [[ "$path" == "." ]] && return 0
  parent=${path%/*}
  if [[ "$parent" != "$path" ]]; then
    ensure_dir "$parent"
  fi
  if [[ -L "$path" || ( -e "$path" && ! -d "$path" ) ]]; then
    printf 'Refusing symlink or non-directory: %s\n' "$path" >&2
    exit 1
  fi
  if [[ ! -d "$path" ]]; then
    mkdir "$path"
    printf 'Created directory: %s\n' "$path"
  fi
}

write_file() {
  local path=$1
  if [[ -L "$path" || ( -e "$path" && ! -f "$path" ) ]]; then
    printf 'Refusing symlink or non-regular file: %s\n' "$path" >&2
    exit 1
  fi
  if [[ -e "$path" ]]; then
    printf 'Preserved existing: %s\n' "$path"
    return 0
  fi
  # noclobber: refuse to truncate an existing regular file.
  ( set -o noclobber; cat > "$path" )
  printf 'Created file: %s\n' "$path"
}


# Validate the directory structure before writing templates.
for dir in docs \
  src \
  tests; do
  ensure_dir "$dir"
done
 
# Imported from reviewed source: AGENTS.md

# Imported from reviewed source: CLAUDE.md

write_file 'README.md' <<'ENGINEERING_ASSET_003_END'
# Prototype

Start with docs/PROTOTYPE.md, root AGENTS.md and docs/engineering/PROFILE.md. Shared standards, role specs and four skills are imported from the reviewed bundle; provenance is in docs/engineering/STANDARDS-ORIGIN.md. Prototype uses minimal source/tests, synthetic-only data, no production deployment, no mandatory full lifecycle. Choose approved runtime and run applicable quality/security gates. Human approves any promotion, changes the profile via reviewed PR, reconciles standards provenance and completes full engineering setup. First follow docs/engineering/TOOL-SUPPORT.md section 1 for Codex IDE/CLI, GitHub, Jira, Slack and optional Claude. Nothing is installed or configured by this script.
ENGINEERING_ASSET_003_END

write_file 'docs/PROTOTYPE.md' <<'ENGINEERING_ASSET_004_END'
# Prototype brief — human owned
Status: Draft | Owner: TBD | Date: TBD

- Hypothesis / problem:
- Smallest experiment:
- Intended outcome and success measure:
- Explicit exclusions and known limitations:
- Synthetic data and environment:
- Expected behaviour, tests and safety boundaries:
- Result / evidence:
- Human decision: discard / iterate / promote to full engineering process:
ENGINEERING_ASSET_004_END

write_file '.gitignore' <<'ENGINEERING_ASSET_005_END'
# General scaffold defaults; review per project.
.DS_Store
.env
.env.*
!.env.example
.venv/
__pycache__/
*.py[cod]
.pytest_cache/
.ruff_cache/
node_modules/
dist/
build/
coverage/
.coverage
.coverage.*
htmlcov/
test-results/
test-results.xml
playwright-report/
playwright/.cache/
# Curated docs/testing/results/*.md should remain versioned.

# Local agent/sync material; public repository is synthetic only.
.local/
.claude/settings.local.json
ENGINEERING_ASSET_005_END

write_file '.dockerignore' <<'ENGINEERING_ASSET_006_END'
# Keep credentials, VCS data and local caches out of Docker build context.
.git
.env
.env.*
**/.env
**/.env.*
**/.venv
**/node_modules
**/__pycache__
**/.pytest_cache
**/.ruff_cache
**/coverage
**/test-results
ENGINEERING_ASSET_006_END

write_file '.env.example' <<'ENGINEERING_ASSET_007_END'
# Non-secret names/placeholders only. No actual API keys/passwords.
APP_ENV=development
ENGINEERING_ASSET_007_END

write_file 'src/.gitkeep' <<'ENGINEERING_ASSET_008_END'

ENGINEERING_ASSET_008_END

write_file 'tests/.gitkeep' <<'ENGINEERING_ASSET_009_END'

ENGINEERING_ASSET_009_END

printf 'Complete. Next: TOOL-SUPPORT.md section 1 for agent workstation setup. No software installation, authentication, remote creation, Jira/Slack writes or workflow execution performed.\n'

#!/usr/bin/env bash
# Engineering Stack scaffolder, snapshot v0.9 (2026-12-23)
# Bash 3.2+ compatible syntax (macOS default Bash). No downloads, package installs,
# Git initialisation, remotes, credentials, or activated CI workflows.
set -euo pipefail

usage() {
  printf 'Usage: bash bootstrap-repo.sh TARGET_DIRECTORY\n'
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
python3 "$source_dir/import-standards.py" full "$1"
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
for dir in .agents/skills/product-discovery \
  .agents/skills/solution-rfc \
  .agents/skills/working-backwards \
  .claude/agents \
  .claude/skills/product-discovery \
  .claude/skills/solution-rfc \
  .claude/skills/working-backwards \
  .github/tests \
  .github/workflows \
  backend \
  backend/app \
  backend/tests/acceptance/features \
  backend/tests/acceptance/steps \
  backend/tests/integration \
  backend/tests/unit \
  docs/architecture \
  docs/architecture/rfcs \
  docs/data \
  docs/engineering \
  docs/engineering/handoffs \
  docs/operations \
  docs/product \
  docs/security \
  docs/testing \
  docs/testing/results \
  frontend \
  frontend/src \
  frontend/tests/acceptance/features \
  frontend/tests/acceptance/steps \
  frontend/tests/integration \
  frontend/tests/unit \
  scripts \
  scripts/jira \
  tests \
  tests/acceptance/features \
  tests/acceptance/steps \
  tests/contract \
  tests/e2e \
  tests/performance; do
  ensure_dir "$dir"
done
 
# Imported from reviewed source: AGENTS.md

# Imported from reviewed source: CLAUDE.md

# Imported from reviewed source: docs/engineering/ENGINEERING-STACK.md

# Imported from reviewed source: docs/engineering/COMMANDS.md

# Imported from reviewed source: docs/engineering/LEARNING-ACTIONS.md

# Imported from reviewed source: .claude/agents/product-analyst.md

# Imported from reviewed source: docs/engineering/AGENT-WORKFLOW.md

# Imported from reviewed source: docs/engineering/SECURITY-PRACTICE.md

write_file 'README.md' <<'ENGINEERING_ASSET_009_END'
# Project

First verify imported standards provenance and Full profile under docs/engineering/. Start with human-led product discovery, then PRFAQ and RFC. Use relevant product skill for coaching. See docs/engineering/ENGINEERING-STACK.md section 3.3; after RFC approval the Engineering Lead invokes solution-design skill and proposes solution design and Security Engineer reviews threats; after human approval use the Product Agent for Jira planning.

Start with [AGENTS.md](AGENTS.md), [engineering decisions](docs/engineering/ENGINEERING-STACK.md),
[commands](docs/engineering/COMMANDS.md), and the [testing strategy](docs/testing/TESTING-STRATEGY.md).

Scaffold only: reviewed dependency setup and CI templates are generated, not activated. Follow docs/engineering/TOOL-SUPPORT.md for Mac, Codex IDE/CLI, GitHub/Jira/Slack, optional Claude and project setup. Start from docs/engineering/ENGINEERING-OPERATING-MODEL.md.
Choose the language/framework, initialise Git if needed and populate the project-specific
documents before claiming the repository is ready.

Jira setup and sync are not configured. Validate a completed backlog locally; the blank plan intentionally fails until approved inputs are entered.
ENGINEERING_ASSET_009_END

write_file '.gitignore' <<'ENGINEERING_ASSET_010_END'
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
ENGINEERING_ASSET_010_END

write_file 'docs/product/STORY-TEMPLATE.md' <<'ENGINEERING_ASSET_011_END'
# Jira story description template (copy into Jira)

- Jira key (assigned by Jira), title, parent epic, requirement ID(s), approved RFC revision/link:
- As a [actor], I want [capability], so that [outcome]; business value:
- Business rules, terms, included behaviour and exclusions:
- Dependencies / assumptions / unresolved decisions:
- Data model changes (link ERD/dictionary), API/integration changes:
- Security/privacy/regulatory constraints; measurable NFRs and observability:
- Test requirements (unit, acceptance, integration, contract, E2E, performance/security as applicable; purpose and negative/boundary/edge cases):
- BDD acceptance criteria with stable scenario IDs (Given / When / Then, observable outcomes):
- Evidence links (feature/test/PR/CI when available):

## Definition of Ready — complete on the Jira issue only
- [ ] Requirement/RFC, story value, rules and acceptance criteria agreed.
- [ ] Positive, negative, edge and boundary behaviours considered.
- [ ] Applicable tests and acceptance layer identified; data/interface effects known.
- [ ] Relevant security/privacy, regulatory, NFR/observability needs defined.
- [ ] Dependencies, risks and open material questions resolved or explicitly approved.
- [ ] Human decision, reviewer/date and any exceptions recorded.

No duplicate live story or readiness file in Git. The Product Agent drafts; human approves Jira updates and readiness.
ENGINEERING_ASSET_011_END

write_file 'docs/testing/TESTING-STRATEGY.md' <<'ENGINEERING_ASSET_012_END'
# Testing strategy

Status: template — populate and approve for this repository.

## Scope and standards
Follow docs/engineering/ENGINEERING-STACK.md (testing decisions TEST-001 through TEST-011)
and AGENTS.md. Comprehensive unit tests, BDD → TDD, intended RED then GREEN,
mocking of external dependencies, code coverage, lint, integration/acceptance,
risk-based E2E/k6 and CI/CD quality gates.

## Project-specific decisions
- Owners and risk profile: TBD
- Language/framework and test runners: TBD
- Test layout and suite selectors: TBD
- Test data and mocking policy (synthetic, no production): TBD
- Coverage line/branch thresholds and exception process: TBD
- Lint/type/format rules: TBD
- BDD/acceptance and integration scope: TBD
- k6 target, workloads, thresholds and authorised environment: TBD
- Required GitHub checks and GHAS entitlement: TBD
- Artifact retention and sensitive-data handling: TBD
- Local and CI commands: see COMMANDS.md; configure actual repository scripts.

No check is approved/configured by this template alone.

AI applications: follow ENGINEERING-STACK.md section 2.10.1 for automated offline and approved live gold-dataset evaluations by environment. Record metrics, critical safety thresholds, versions, evidence, baseline and limitations.
ENGINEERING_ASSET_012_END

write_file 'docs/testing/TEST-PLAN.md' <<'ENGINEERING_ASSET_013_END'
# Test plan

Story/release: TBD | Commit/PR: TBD | Author/reviewer: TBD

## Scope
Business outcomes, BDD scenarios, system boundaries, affected risk areas.

## Unit test coverage matrix
| Category | Planned tests / justification if N/A | Evidence |
|---|---|---|
| Happy path | TBD | |
| Boundaries | TBD | |
| Edge cases | TBD | |
| Invalid inputs | TBD | |
| Error handling | TBD | |
| Business rules | TBD | |
| Security logic | TBD | |
| Regression | TBD | |
| Numerical precision | TBD | |

## Other suites and gates
- Mocking boundaries and real integration checks:
- Acceptance scenario paths:
- Lint / format / type check:
- Approved coverage targets:
- Integration / contract / E2E:
- Performance workload and k6 thresholds:
- Build / GHAS / CI gates:
- Evidence retention and reviewer:

## Red / green / refactor evidence
Record actual commands, intended failure assertion before implementation,
passing run after implementation and broader suite results. Record any justified
unchanged-behaviour exception. No invented results.
ENGINEERING_ASSET_013_END

write_file 'docs/testing/TRACEABILITY.md' <<'ENGINEERING_ASSET_014_END'
# Story-to-test traceability

| Requirement ID / RFC revision | Jira key | Acceptance criterion / Gherkin scenario | Test path | PR / commit | CI result / artifact | Status / exception |
|---|---|---|---|---|---|---|
| TBD | TBD | TBD | TBD | TBD | TBD | Not run |

Record changes, evidence and approved exceptions; Jira owns live status and story content. Keep public Git references sanitised.
ENGINEERING_ASSET_014_END

write_file 'docs/engineering/LESSONS-LEARNED.md' <<'ENGINEERING_LESSONS_END'
# Engineering lessons learned

Record actionable recurring, material or preventable failures; not a duplicate log of every failed test. Consult relevant lessons before planning a story. Keep CI logs and approved artifacts in GitHub, PR notes and durable result summaries in docs/testing/results/. No secrets or confidential details.

| Date / lesson ID | Jira / PR / run link | Observed cause (or hypothesis) | What to avoid | Preventive action / regression evidence | Owner / status |
|---|---|---|---|---|---|

Update an existing lesson rather than duplicating it. Use reviewed PRs for preventive tests/checks and policy changes; propose cross-project patterns to the central Engineering Stack. Follow engineering standard 2.7.2 and agreed security/retention policy.
ENGINEERING_LESSONS_END

write_file 'docs/testing/results/README.md' <<'ENGINEERING_ASSET_015_END'
# Curated test result summaries

Keep reviewed summaries, baselines, release evidence and approved exceptions here.
Store raw JUnit, coverage, k6 reports and logs in access-controlled CI artifacts;
link to the relevant run/artifact and comply with retention policy. Never commit
credentials, customer data or sensitive logs.

## Result record template
- Story/release key:
- Commit SHA / PR / CI run link:
- Environment and date:
- Commands and suites:
- RED assertion and GREEN outcome (if applicable):
- Pass / fail / skipped counts:
- Coverage line/branch, agreed thresholds, uncovered risks:
- Lint/type/format/build and security results:
- BDD/integration/E2E/k6 results and performance thresholds if applicable:
- Artifact links and retention (including failed and retest runs):
- Failure symptom, cause or hypothesis, fix and verification/regression test:
- Prevention / lessons record link (if applicable):
- Open risks, approved exceptions, reviewer/approval:
- Overall status: not run / pass / fail / blocked

Only record observed results. Copy this format into a suitably named summary
when meaningful evidence is produced.
ENGINEERING_ASSET_015_END

write_file '.github/workflows/README.md' <<'ENGINEERING_ASSET_016_END'
# GitHub Actions (not configured)

Add reviewed CI/CD and applicable GHAS workflow definitions after selecting the
language and locked dependencies. Required checks: lint, type/format if adopted,
unit tests + approved coverage, applicable BDD/integration, build and security.
Add risk-based E2E/k6 and retained test artifacts. Pin approved actions to verified
full commit SHAs; least privilege. Confirm rulesets and entitlements in GitHub.
No workflow YAML is generated until actual commands and checks are known.

ci.yml.template is a deliberately inactive quality workflow. Verify exact pinned action SHA/version, actual checks/scripts, applicability and GHAS settings, then activate via reviewed setup PR. Missing or failed required results block merge. See TOOL-SUPPORT.md.
ENGINEERING_ASSET_016_END

write_file '.github/tests/README.md' <<'ENGINEERING_ASSET_017_END'
# GitHub-specific tests
Place executable pipeline validation checks here, not application unit tests.
ENGINEERING_ASSET_017_END

write_file 'tests/performance/README.md' <<'ENGINEERING_ASSET_018_END'
# k6 performance tests
Place authorised smoke/load/stress/soak scripts here. Specify target,
synthetic workload, approved thresholds, rate/duration limits and CI stage.
Do not run against production or third-party systems without authorisation.
ENGINEERING_ASSET_018_END

write_file 'frontend/README.md' <<'ENGINEERING_ASSET_019_END'
# Frontend
Add chosen frontend framework/source and related unit, integration and acceptance
test files here. Keep executable Gherkin features and steps with their owning
component. No runtime/dependencies have been installed.
ENGINEERING_ASSET_019_END

write_file 'backend/README.md' <<'ENGINEERING_ASSET_020_END'
# Backend
Add chosen backend framework/source and related unit, integration and acceptance
test files here. Keep executable Gherkin features and steps with their owning
component. No runtime/dependencies have been installed.
ENGINEERING_ASSET_020_END

write_file 'tests/README.md' <<'ENGINEERING_ASSET_021_END'
# Cross-component tests
Use this directory for genuine cross-component acceptance, E2E, contract and
performance suites. Do not duplicate component unit or integration suites.
ENGINEERING_ASSET_021_END

write_file 'scripts/README.md' <<'ENGINEERING_ASSET_022_END'
# Project scripts
Keep approved reproducible build, testing, operational and bootstrap scripts here.
Review scripts before execution. Do not embed credentials or production targets.
ENGINEERING_ASSET_022_END

write_file 'docs/architecture/README.md' <<'ENGINEERING_ASSET_023_END'
# Architecture

Human-authored RFCs (with rationale, alternatives and decisions) live in rfcs/. No separate ADR. Use diagrams/contracts only as appropriate.
ENGINEERING_ASSET_023_END

write_file 'docs/security/README.md' <<'ENGINEERING_ASSET_024_END'
# Security

Record threat models, security decisions and GHAS configuration references here.
ENGINEERING_ASSET_024_END

write_file 'docs/operations/README.md' <<'ENGINEERING_ASSET_025_END'
# Operations

Record deployment, observability and incident-response decisions here.
ENGINEERING_ASSET_025_END

write_file 'frontend/src/.gitkeep' <<'ENGINEERING_ASSET_026_END'

ENGINEERING_ASSET_026_END

write_file 'frontend/tests/unit/.gitkeep' <<'ENGINEERING_ASSET_027_END'

ENGINEERING_ASSET_027_END

write_file 'frontend/tests/integration/.gitkeep' <<'ENGINEERING_ASSET_028_END'

ENGINEERING_ASSET_028_END

write_file 'frontend/tests/acceptance/features/.gitkeep' <<'ENGINEERING_ASSET_029_END'

ENGINEERING_ASSET_029_END

write_file 'frontend/tests/acceptance/steps/.gitkeep' <<'ENGINEERING_ASSET_030_END'

ENGINEERING_ASSET_030_END

write_file 'backend/tests/unit/.gitkeep' <<'ENGINEERING_ASSET_031_END'

ENGINEERING_ASSET_031_END

write_file 'backend/tests/integration/.gitkeep' <<'ENGINEERING_ASSET_032_END'

ENGINEERING_ASSET_032_END

write_file 'backend/tests/acceptance/features/.gitkeep' <<'ENGINEERING_ASSET_033_END'

ENGINEERING_ASSET_033_END

write_file 'backend/tests/acceptance/steps/.gitkeep' <<'ENGINEERING_ASSET_034_END'

ENGINEERING_ASSET_034_END

write_file 'tests/acceptance/features/.gitkeep' <<'ENGINEERING_ASSET_035_END'

ENGINEERING_ASSET_035_END

write_file 'tests/acceptance/steps/.gitkeep' <<'ENGINEERING_ASSET_036_END'

ENGINEERING_ASSET_036_END

write_file 'tests/e2e/.gitkeep' <<'ENGINEERING_ASSET_037_END'

ENGINEERING_ASSET_037_END

write_file 'tests/contract/.gitkeep' <<'ENGINEERING_ASSET_038_END'

ENGINEERING_ASSET_038_END

# Imported from reviewed source: docs/engineering/CODING-STANDARDS.md

write_file 'backend/app/.gitkeep' <<'ENGINEERING_ASSET_040_END'

ENGINEERING_ASSET_040_END

write_file '.dockerignore' <<'ENGINEERING_ASSET_041_END'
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
ENGINEERING_ASSET_041_END

write_file '.env.example' <<'ENGINEERING_ASSET_042_END'
# Non-secret names/placeholders only. No actual API keys/passwords.
APP_ENV=development
ENGINEERING_ASSET_042_END

write_file 'docs/product/PRODUCT-DISCOVERY.md' <<'ENGINEERING_ASSET_043_END'
# Product discovery — human-owned
Status: Draft | Owner: TBD | Reviewed by/date: TBD

Complete this yourself. Use the product-discovery skill to challenge and improve what you write, not to invent or approve it. Record evidence or mark assumptions.

## Customer and problem
- Target customer / user:
- Current journey, unmet need and pain:
- Evidence (sanitised sources, interviews, observations):
- Existing alternatives and why insufficient:

## Opportunity and outcome
- Desired customer outcome and value:
- Business value / viability hypothesis:
- Success metrics (baseline, target, measurement, timeframe; unknowns explicit):

## Boundaries and assumptions
- MVP and exclusions:
- Constraints, dependencies, risks and assumptions (including FS/security/data considerations):
- Open questions / evidence needed:
- Human decision: proceed / revise / stop:
ENGINEERING_ASSET_043_END

write_file 'docs/product/PRFAQ.md' <<'ENGINEERING_ASSET_044_END'
# Working Backwards — press release and FAQs
Status: Draft | Human owner: TBD | Reviewed by/date: TBD | Discovery reference/revision: TBD

Write in your own words as a hypothetical future launch, not a real announcement.

## Press release
- Headline and subheadline:
- Intended customer and problem:
- New experience, benefits and why better:
- How the customer starts:
- Evidence or expected outcome (label targets; no fabricated quotes or results):
- Availability / conditions:

## Customer FAQ
- Who is it for? What does it do and not do?
- How do I use it? What happens when it fails?
- What does it cost (if relevant)? How are support, privacy and security handled?

## Internal FAQ
- Why this product now? What evidence supports demand and value?
- What is the MVP, what is excluded, and how is success measured?
- Viability, cost, dependencies, operating model and risks?
- Risk, regulatory, security, data and accessibility considerations?
- Alternatives, assumptions, unresolved questions and how to validate them?

## Human decision
- Proceed / revise / stop:
- Date and material unresolved questions:
ENGINEERING_ASSET_044_END

write_file 'docs/architecture/rfcs/RFC-001.md' <<'ENGINEERING_ASSET_045_END'
# RFC-001 — product and high-level proposed solution
Status: Draft | Human author/owner: TBD | Reviewed by/date: TBD
Discovery and PRFAQ references/revisions: TBD

## Context, outcomes and boundaries
- Problem, objectives and measurable success criteria:
- MVP and exclusions:
- Assumptions, dependencies and constraints:

## Requirements
Use stable IDs. Describe testable behaviour or measurable qualities; do not recycle IDs.
| ID | Requirement / outcome | Acceptance measure / evidence | Priority |
|---|---|---|---|
| REQ-001 | TBD | TBD | TBD |

## Proposed high-level architecture
- System context, components, module/service boundaries and deployment topology:
- Architecture diagram (Mermaid, if useful):
- Interfaces/API/event contracts and external dependencies:
- Conceptual data model (entities, ownership, relationships and storage choice):
- Alternatives, rationale, trade-offs and material decisions (record here; no separate ADR):

## Success criteria and prioritisation
- Baseline, target, measure, timeframe, owner; distinguish outcomes from delivery indicators.
- MVP / priority rationale and order; Jira owns detailed delivery order.
- Technical Lead will propose linked implementation design in docs/architecture/SOLUTION-DESIGN.md after RFC approval; small changes may use an explicit section here.

## Quality, security and operation
- Performance, availability, resilience, accessibility and capacity targets:
- Authentication/authorisation, threat and trust boundaries, controls, privacy, classification, retention and audit:
- Applicable regulatory obligations to be verified; not assumed:
- Error/failure recovery, deployment, migration, rollback, observability and cost:
- Testing/verification strategy by risk and environment:

## Open questions and human decision
- Risks, unresolved decisions and blockers:
- Approved by/date/revision (human only):
- Decision: approve / revise / stop:
ENGINEERING_ASSET_045_END

write_file 'docs/product/backlog.yaml' <<'ENGINEERING_ASSET_046_END'
{
  "schema_version": 1,
  "rfc": "docs/architecture/rfcs/RFC-001.md",
  "rfc_revision": "TBD",
  "requirements": [],
  "items": []
}
ENGINEERING_ASSET_046_END

write_file 'docs/product/JIRA-AUTOMATION.md' <<'ENGINEERING_ASSET_047_END'
# Jira bulk backlog plan (local staging; not the live backlog)

Product Agent drafts backlog.yaml as JSON-compatible YAML (JSON syntax, no dependencies). Capture the approved RFC revision (full Git SHA), requirement IDs and an array of proposed issues. Each issue has a stable project-local external_id, type (Epic, Story, Task, Bug), title, short description, business value, priority, sequence, requirements (array of stable IDs), parent (epic external_id or null), depends_on (external_id array). Use Task + labels for enabler/spike where appropriate; optional labels and existing jira_key for reconciliation. Do not invent Jira keys.

Run `python3 scripts/jira/validate_backlog.py docs/product/backlog.yaml`. It checks shape, stable IDs, duplicate IDs/normalized titles, coverage of listed requirements, parents, dependencies and dependency cycles. Compare the listed requirements and revision with the actual approved RFC; the script cannot prove semantic completeness or approval. Review the dry-run summary, fix gaps, and record human approval of the exact file hash + target Jira site/project before any write.

Once a reviewed Jira API/MCP integration is approved, implement a separate deterministic sync:
1. Read-only reconciliation against target project; map external_id to stored Jira keys/unique marker/approved mapping; detect conflicts or duplicates; stop if ambiguous. Preview create/update/skip operations and dependency links. Check supported issue types and permissions/config.
2. Obtain explicit human approval of target + operations + hash. Refuse stale approval/different project, apply parents first, then children, then dependency links. Use stable markers and persist each returned Jira key; search after ambiguous timeout before any retry. No blind retries; no deletes or uncontrolled bidirectional synchronisation.
3. Reconcile returned keys, actual Jira state and failures. Stop/record partial writes; resume using stable IDs, not duplicate create. Jira controls live story text, priority and status. Archive/remove superseded staging plan after reconciliation; keep a minimal mapping/evidence in the existing traceability document or Jira.
4. Ask for separate permission to refine the next delivery batch and update Jira. No bulk elaboration by default. Record readiness and human approval on each Jira issue.

Credentials only through approved scoped runtime secret injection; never in files/arguments/prompts/logs. Use synthetic data; public GitHub content is sanitised. Jira integration not configured or tested; validator performs no network writes.

Project provisioning: read target site and project key first; if absent, request one approved admin project creation (key/name/template/lead/permissions) using supported MCP or authorised REST v3 POST /rest/api/3/project / UI. Re-read project and metadata; do not retry ambiguous writes blindly. Then normal scoped issue identity applies the approved batch via MCP/API, parent epics first, stories next, links last. Use unique stable external-ID label and mapping, compare actual state before every write; preserve divergent user edits, stop on conflicts. Project creation and batch sync require separate target-specific approval. See docs/engineering/TOOL-SUPPORT.md.

Apply the immediate-fix versus defect-ticket policy in ENGINEERING-STACK.md section 2.7.1. Separate Jira bugs/security/incident records only when required; blocking gates never waived by a ticket.
ENGINEERING_ASSET_047_END

write_file 'docs/data/ERD.md' <<'ENGINEERING_ASSET_048_END'
# Living entity relationship diagram
RFC / revision: TBD | Last reviewed: TBD

Keep one version-controlled domain/logical model across stories; update here with each approved data-impact change. Replace the example with approved entities, cardinality, identifiers, ownership and constraints. Physical PostgreSQL schema/migrations or DynamoDB table definitions remain implementation artefacts.

```mermaid
erDiagram
    ENTITY_EXAMPLE ||--o{ RELATED_EXAMPLE : relates_to
```

Example only; not an approved data model. For DynamoDB, also record the relevant access patterns, partition/sort keys and indexes in the RFC or this file as necessary; an ERD alone does not specify a DynamoDB design.
ENGINEERING_ASSET_048_END

write_file 'docs/data/DATA-DICTIONARY.md' <<'ENGINEERING_ASSET_049_END'
# Lightweight data dictionary
One row per meaningful persisted field; add detail only where needed. Reference approved rules/retention policy rather than duplicate them. No real data examples.

| Entity.field | Meaning / type | Required / constraint | Classification | Source / owner | Retention or special handling (if applicable) |
|---|---|---|---|---|---|
| TBD | TBD | TBD | TBD | TBD | TBD |

Update alongside ERD/schema changes; synthetic fixtures only.
ENGINEERING_ASSET_049_END

write_file 'scripts/jira/validate_backlog.py' <<'ENGINEERING_ASSET_050_END'
#!/usr/bin/env python3
"""Validate a proposed Jira plan locally; no dependencies, API calls or writes."""
import hashlib
import json
import re
import sys
from pathlib import Path

IDENT = re.compile(r"^[A-Z][A-Z0-9_-]{1,63}$")
KEY = re.compile(r"^[A-Z][A-Z0-9]+-[1-9][0-9]*$")
TYPES = {"Epic", "Story", "Task", "Bug"}

def validate(data):
    def require(ok, message):
        if not ok:
            raise ValueError(message)
    def identifiers(value, field):
        require(isinstance(value, list), f"{field} must be an array")
        require(all(isinstance(x, str) and IDENT.fullmatch(x) for x in value),
                f"{field} must contain stable IDs")
        require(len(set(value)) == len(value), f"{field} contains duplicates")
        return set(value)
    require(isinstance(data, dict) and type(data.get("schema_version")) is int
            and data["schema_version"] == 1, "schema_version must be 1")
    rfc = data.get("rfc")
    require(isinstance(rfc, str) and re.fullmatch(r"docs/architecture/rfcs/RFC-[A-Za-z0-9_-]+\.md", rfc),
            "rfc must be a repository RFC path")
    revision = data.get("rfc_revision")
    require(isinstance(revision, str) and re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", revision),
            "rfc_revision must be the approved full Git SHA")
    requirements = identifiers(data.get("requirements"), "requirements")
    require(bool(requirements), "requirements cannot be empty")
    items = data.get("items")
    require(isinstance(items, list) and items, "items must be a nonempty array")
    by_id, titles, keys, coverage = {}, set(), set(), set()
    for index, item in enumerate(items):
        require(isinstance(item, dict), f"item {index} must be an object")
        ext = item.get("external_id")
        require(isinstance(ext, str) and IDENT.fullmatch(ext) and ext not in by_id,
                f"invalid or duplicate external_id: item {index}")
        require(isinstance(item.get("type"), str) and item["type"] in TYPES, f"{ext}: invalid type")
        for field in ("title", "description", "business_value", "priority"):
            require(isinstance(item.get(field), str) and item[field].strip(),
                    f"{ext}: {field} required")
        title = " ".join(item["title"].casefold().split())
        require(title not in titles, f"{ext}: duplicate normalized title")
        titles.add(title)
        require(type(item.get("sequence")) is int and item["sequence"] > 0,
                f"{ext}: sequence must be a positive integer")
        mapped = identifiers(item.get("requirements"), f"{ext}.requirements")
        require(mapped <= requirements, f"{ext}: unknown requirement")
        require(bool(mapped), f"{ext}: link at least one requirement")
        if item["type"] != "Epic":
            coverage |= mapped
        identifiers(item.get("depends_on"), f"{ext}.depends_on")
        parent = item.get("parent")
        require(parent is None or (isinstance(parent, str) and IDENT.fullmatch(parent)),
                f"{ext}: invalid parent")
        require("parent" in item, f"{ext}: parent field required (null if none)")
        require(item["type"] != "Epic" or parent is None, f"{ext}: epic cannot have a parent")
        key = item.get("jira_key")
        if key is not None:
            require(isinstance(key, str) and KEY.fullmatch(key) and key not in keys,
                    f"{ext}: invalid or duplicate Jira key")
            keys.add(key)
        labels = item.get("labels", [])
        require(isinstance(labels, list) and all(isinstance(x, str) and x.strip() for x in labels),
                f"{ext}: labels must be nonempty strings")
        by_id[ext] = item
    require(coverage == requirements, f"requirements without delivery items: {sorted(requirements-coverage)}")
    graph = {}
    for ext, item in by_id.items():
        parent = item["parent"]
        if parent:
            require(parent in by_id and by_id[parent]["type"] == "Epic", f"{ext}: unknown/non-epic parent")
        links = set(item["depends_on"]) | ({parent} if parent else set())
        require(ext not in links and links <= by_id.keys(), f"{ext}: unknown/self dependency")
        graph[ext] = links
    # Iterative topological check, handles large backlogs without recursion.
    remaining = dict(graph)
    order = []
    while remaining:
        available = sorted((x for x, deps in remaining.items() if not deps),
                           key=lambda x: (by_id[x]["sequence"], x))
        require(bool(available), "cycle in parent/dependency graph")
        order.extend(available)
        for x in available:
            del remaining[x]
        for x in remaining:
            remaining[x] = remaining[x] - set(available)
    return order

def no_duplicate_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result

def main():
    if len(sys.argv) != 2:
        print("Usage: validate_backlog.py BACKLOG.yaml", file=sys.stderr)
        return 2
    try:
        raw = Path(sys.argv[1]).read_bytes()
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=no_duplicate_keys)
        order = validate(data)
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"Invalid plan: {exc}", file=sys.stderr)
        return 1
    print(f"Valid local plan: {len(order)} proposed issues; sha256={hashlib.sha256(raw).hexdigest()}")
    print("Dependency-respecting review order:", ", ".join(order))
    print("No Jira writes. Review RFC coverage, target project, duplicate markers and exact operations before approval.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
ENGINEERING_ASSET_050_END

# Imported from reviewed source: .claude/skills/product-discovery/SKILL.md

# Imported from reviewed source: .agents/skills/product-discovery/SKILL.md

# Imported from reviewed source: .claude/skills/working-backwards/SKILL.md

# Imported from reviewed source: .agents/skills/working-backwards/SKILL.md

# Imported from reviewed source: .claude/skills/solution-rfc/SKILL.md

# Imported from reviewed source: .agents/skills/solution-rfc/SKILL.md

ensure_dir 'docs/engineering'
# Imported from reviewed source: docs/engineering/ENGINEERING-OPERATING-MODEL.md

ensure_dir 'docs/engineering'
# Imported from reviewed source: docs/engineering/TOOL-SUPPORT.md

ensure_dir '.claude/agents'
# Imported from reviewed source: .claude/agents/engineering-lead.md

ensure_dir '.claude/agents'
# Imported from reviewed source: .claude/agents/security-engineer.md

ensure_dir 'docs/architecture'
write_file 'docs/architecture/SOLUTION-DESIGN.md' <<'ENGINEERING_EXT_5_END'
# Solution design — implementation contract
Status: Draft | Technical Lead: TBD | Approved RFC path + full revision: TBD | Human approval: TBD

- Requirements/priority and measurable success targets: link RFC; no duplication.
- Context, components, module boundaries and simplest vertical slice; Mermaid diagram if useful.
- Alternatives and why additional services/dependencies are necessary; material decisions go back to RFC.
- Interfaces/API/events, dependency contracts and failure handling.
- Data model: reference docs/data/ERD.md, DATA-DICTIONARY.md; physical schema/migrations in code.
- Deployment/configuration, identity, private networking, reliability, SLOs, backup/rollback, cost and monitoring.
- Threat model: docs/security/THREAT-MODEL.md; trust boundaries and threat/control links.
- Test strategy by environment incl. AI evaluation if applicable; open questions and human decision.
ENGINEERING_EXT_5_END

ensure_dir 'docs/security'
write_file 'docs/security/THREAT-MODEL.md' <<'ENGINEERING_EXT_6_END'
# Threat model
Draft | RFC/design revision: TBD | Security reviewer: TBD | Risk owner/approval: TBD

Inventory actors, entry points, classified assets, business invariants, integrations and model/providers.
Draw data-flow/trust boundaries; map identities, permissions, encryption, audit and secrets.
Apply STRIDE, business misuse and AI-specific risks; select applicable OWASP/NIST/organisation control references.
| Threat ID | Flow/asset | Threat & impact | Likelihood/severity | Control & owner | Verification/test | Residual risk/status |
|---|---|---|---|---|---|---|
| THR-001 | TBD | TBD | TBD | TBD | TBD | TBD |
Review at initial design and changes to data, permissions, architecture, model or dependencies. Unacceptable unresolved risks block release; only authorised human may accept time-bound residual risks.
ENGINEERING_EXT_6_END

ensure_dir 'scripts'
write_file 'scripts/agent-log.py' <<'ENGINEERING_EXT_7_END'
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
    finish = sub.add_parser("finish")
    finish.add_argument("--status", required=True, choices=["completed", "blocked", "failed", "aborted"])
    args = p.parse_args()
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
ENGINEERING_EXT_7_END

ensure_dir 'scripts/quality'
write_file 'scripts/quality/setup-dependencies.sh' <<'ENGINEERING_EXT_8_END'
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
          "backend":{"ruff","pytest","pytest-cov","testcontainers"}}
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
ENGINEERING_EXT_8_END

ensure_dir 'scripts/quality'
write_file 'scripts/quality/approved-versions.json.example' <<'ENGINEERING_EXT_9_END'
{
  "frontend": {
    "eslint": "", "@eslint/js": "", "typescript": "", "typescript-eslint": "",
    "prettier": "", "vitest": "", "@vitest/coverage-v8": ""
  },
  "backend": {
    "ruff": "", "pytest": "", "pytest-cov": "", "testcontainers": ""
  }
}
ENGINEERING_EXT_9_END

ensure_dir '.github/workflows'
write_file '.github/workflows/ci.yml.template' <<'ENGINEERING_EXT_10_END'
# TEMPLATE ONLY. Replace all full SHA/version placeholders with reviewed immutable values.
# Configure actual test scripts, real tests, coverage and required PR gates before renaming.
name: Quality CI
on:
  pull_request:
  push:
    branches: [main]
permissions:
  contents: read
jobs:
  frontend:
    runs-on: ubuntu-latest
    timeout-minutes: 20
    defaults:
      run:
        working-directory: frontend
    steps:
      - uses: actions/checkout@REVIEWED_CHECKOUT_FULL_SHA
        with:
          persist-credentials: false
      - uses: pnpm/action-setup@REVIEWED_PNPM_ACTION_FULL_SHA
        with:
          version: REVIEWED_PNPM_VERSION
      - uses: actions/setup-node@REVIEWED_NODE_SETUP_FULL_SHA
        with:
          node-version: REVIEWED_NODE_VERSION
      - run: pnpm install --frozen-lockfile
      - run: pnpm run lint
      - run: pnpm run format:check
      - run: pnpm run typecheck
      - run: pnpm run test:unit # real Vitest coverage gate configured >=80%
      - run: pnpm run test:acceptance
      - run: pnpm run test:integration # if applicable; documented gate configuration
      - run: pnpm run build
  backend:
    runs-on: ubuntu-latest
    timeout-minutes: 25
    defaults:
      run:
        working-directory: backend
    steps:
      - uses: actions/checkout@REVIEWED_CHECKOUT_FULL_SHA
        with:
          persist-credentials: false
      - uses: astral-sh/setup-uv@REVIEWED_UV_SETUP_FULL_SHA
        with:
          version: REVIEWED_UV_VERSION
      - run: uv sync --locked
      - run: uv run --locked ruff check .
      - run: uv run --locked ruff format --check .
      - run: uv run --locked pytest tests/unit --cov=app --cov-branch --cov-fail-under=80 --junitxml=unit-results.xml
      - run: uv run --locked pytest tests/acceptance
      - run: uv run --locked pytest tests/integration
      - run: uv run --locked pytest tests/ai # applicable AI offline eval; remove only if non-AI project and documented
      # Add approved Python type checker, actual build, risk-based browser/contract checks.
  dependency-review:
    if: github.event_name == 'pull_request'
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - uses: actions/checkout@REVIEWED_CHECKOUT_FULL_SHA
        with:
          persist-credentials: false
      - uses: actions/dependency-review-action@REVIEWED_DEPENDENCY_REVIEW_FULL_SHA
        with:
          fail-on-severity: high
# Enable entitled CodeQL default setup + secret scanning/push protection + Dependabot via settings.
# Configure image/IaC scans and deployment on trusted refs separately if applicable.
# Required checks must be observed and protected. Never deploy or grant secrets to this PR workflow.
ENGINEERING_EXT_10_END

ensure_dir 'backend/tests/ai'
write_file 'backend/tests/ai/README.md' <<'ENGINEERING_EXT_11_END'
Store approved synthetic gold dataset and executable AI evaluation tests here; no empty suite passes. See ENGINEERING-STACK.md 2.10.1.
ENGINEERING_EXT_11_END

ensure_dir 'docs/engineering'
write_file 'docs/engineering/README.md' <<'ENGINEERING_EXT_12_END'
Standards are imported from the reviewed source bundle or clean Git checkout. Exact revision and SHA-256 of each imported file are in STANDARDS-ORIGIN.md; PROFILE.md identifies full/prototype. Review source/tag in project PR, upgrade via reviewed diff, never silently overwrite.
ENGINEERING_EXT_12_END

printf 'Complete. Next: TOOL-SUPPORT.md section 1 for Codex CLI/IDE, GitHub, Jira and Slack verification. No software installation, authentication, remote creation, Jira/Slack writes or workflow execution performed.\n'

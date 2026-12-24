#!/usr/bin/env bash
# Engineering Stack scaffolder, snapshot v0.9 (2026-12-23)
# Workstation setup is separate: see TOOL-SUPPORT.md section 1 in the standards bundle.
# Bash 3.2+ compatible syntax (macOS default Bash). No downloads, package installs,
# Git initialisation, remotes, credentials, or runnable CI workflows.
set -euo pipefail

usage() {
  printf 'Usage: bash install-product-skills.sh TARGET_DIRECTORY\n'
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
python3 "$source_dir/import-standards.py" skills "$1"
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
  .claude/skills/product-discovery \
  .claude/skills/solution-rfc \
  .claude/skills/working-backwards \
  docs/architecture/rfcs \
  docs/data \
  docs/product \
  scripts/jira; do
  ensure_dir "$dir"
done
 
write_file 'docs/product/PRODUCT-DISCOVERY.md' <<'ENGINEERING_ASSET_001_END'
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
ENGINEERING_ASSET_001_END

write_file 'docs/product/PRFAQ.md' <<'ENGINEERING_ASSET_002_END'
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
ENGINEERING_ASSET_002_END

write_file 'docs/architecture/rfcs/RFC-001.md' <<'ENGINEERING_ASSET_003_END'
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
ENGINEERING_ASSET_003_END

write_file 'docs/product/STORY-TEMPLATE.md' <<'ENGINEERING_ASSET_004_END'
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
ENGINEERING_ASSET_004_END

write_file 'docs/product/backlog.yaml' <<'ENGINEERING_ASSET_005_END'
{
  "schema_version": 1,
  "rfc": "docs/architecture/rfcs/RFC-001.md",
  "rfc_revision": "TBD",
  "requirements": [],
  "items": []
}
ENGINEERING_ASSET_005_END

write_file 'docs/product/JIRA-AUTOMATION.md' <<'ENGINEERING_ASSET_006_END'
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
ENGINEERING_ASSET_006_END

write_file 'docs/data/ERD.md' <<'ENGINEERING_ASSET_007_END'
# Living entity relationship diagram
RFC / revision: TBD | Last reviewed: TBD

Keep one version-controlled domain/logical model across stories; update here with each approved data-impact change. Replace the example with approved entities, cardinality, identifiers, ownership and constraints. Physical PostgreSQL schema/migrations or DynamoDB table definitions remain implementation artefacts.

```mermaid
erDiagram
    ENTITY_EXAMPLE ||--o{ RELATED_EXAMPLE : relates_to
```

Example only; not an approved data model. For DynamoDB, also record the relevant access patterns, partition/sort keys and indexes in the RFC or this file as necessary; an ERD alone does not specify a DynamoDB design.
ENGINEERING_ASSET_007_END

write_file 'docs/data/DATA-DICTIONARY.md' <<'ENGINEERING_ASSET_008_END'
# Lightweight data dictionary
One row per meaningful persisted field; add detail only where needed. Reference approved rules/retention policy rather than duplicate them. No real data examples.

| Entity.field | Meaning / type | Required / constraint | Classification | Source / owner | Retention or special handling (if applicable) |
|---|---|---|---|---|---|
| TBD | TBD | TBD | TBD | TBD | TBD |

Update alongside ERD/schema changes; synthetic fixtures only.
ENGINEERING_ASSET_008_END

write_file 'scripts/jira/validate_backlog.py' <<'ENGINEERING_ASSET_009_END'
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
ENGINEERING_ASSET_009_END

# Imported from reviewed source: .claude/skills/product-discovery/SKILL.md

# Imported from reviewed source: .agents/skills/product-discovery/SKILL.md

# Imported from reviewed source: .claude/skills/working-backwards/SKILL.md

# Imported from reviewed source: .agents/skills/working-backwards/SKILL.md

# Imported from reviewed source: .claude/skills/solution-rfc/SKILL.md

# Imported from reviewed source: .agents/skills/solution-rfc/SKILL.md

ensure_dir 'docs/architecture'
write_file 'docs/architecture/SOLUTION-DESIGN.md' <<'PRODUCT_EXT_0_END'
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
PRODUCT_EXT_0_END
ensure_dir 'docs/security'
write_file 'docs/security/THREAT-MODEL.md' <<'PRODUCT_EXT_1_END'
# Threat model
Draft | RFC/design revision: TBD | Security reviewer: TBD | Risk owner/approval: TBD

Inventory actors, entry points, classified assets, business invariants, integrations and model/providers.
Draw data-flow/trust boundaries; map identities, permissions, encryption, audit and secrets.
Apply STRIDE, business misuse and AI-specific risks; select applicable OWASP/NIST/organisation control references.
| Threat ID | Flow/asset | Threat & impact | Likelihood/severity | Control & owner | Verification/test | Residual risk/status |
|---|---|---|---|---|---|---|
| THR-001 | TBD | TBD | TBD | TBD | TBD | TBD |
Review at initial design and changes to data, permissions, architecture, model or dependencies. Unacceptable unresolved risks block release; only authorised human may accept time-bound residual risks.
PRODUCT_EXT_1_END
printf 'Complete. No Git initialisation, remote creation, dependencies, Jira writes or workflow execution performed.\n'

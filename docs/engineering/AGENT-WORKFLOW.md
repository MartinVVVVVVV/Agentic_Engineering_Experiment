# Lean agent collaboration — reference workflow

Agreed approach | 2026-12-23 | Reference, not an automated pipeline

```mermaid
flowchart TD
    A[Human: PRFAQ and draft RFC] --> SD[Lead and Security: design, draft ERD and threat model in RFC; Product: spec review]
    SD --> SA{Human approves consolidated RFC?}
    SA -->|No| SD
    SA -->|Yes| B[Product Agent: skeleton backlog]
    B --> B1{Human approves validated plan?}
    B1 -->|No| B
    B1 -->|Yes| B2[Approved Jira sync and key reconciliation]
    B2 --> C[Product Agent: sequence backlog, propose Sprint 1, refine BDD and DoR]
    C --> D{Human approves sprint readiness and exact Jira updates?}
    D -->|Questions or revisions| C
    D -->|Yes| R[Approved Jira updates, read-back and Ready issue handoff]
    R --> E[Engineering Lead: sufficient context and plan]
    E --> F[Developer: Jira branch / isolated worktree / start log]
    F --> G[BDD acceptance and unit tests: RED]
    G --> H[Implement: GREEN then REFACTOR]
    H --> I[GitHub Pull Request + task log / handoff if needed]
    I --> J[Focused review: QA and security responsibilities]
    I --> L[GitHub Actions: CI, GHAS, approved scanners]
    J --> M{Evidence and required gates pass?}
    L --> M
    M -->|No| N[Developer remediation]
    N --> H
    M -->|Yes| O[Human risk/merge approval]
    O --> P[Merge]
    P --> K[Jira completion comment and authorised status update]
    K --> Q[Controlled release and monitoring]
```

After skeleton sync/approval, drafting the next sprint is automatic in the active session, not a new approval gate or a background scheduler. Ask for normal approval with a concrete proposal and options; continue unaffected preparation. Only approved Jira writes and verified Ready stories proceed to engineering.

A review context must inspect the actual diff, tests and tool findings. Same-model review is not independent human segregation of duties. CI must run on the revision being merged. A public learning repository has no employer/customer data.

## Isolate concurrent work

```bash
git worktree list
# Example: from the existing repository, after checking main and coordinating ownership.
git fetch --prune origin
git worktree add ../project-PROJ-101 -b feature/PROJ-101-validation origin/main
git worktree add ../project-PROJ-102 -b feature/PROJ-102-reporting origin/main
```

Run Claude Code in each assigned worktree; coordinator defines write scopes. Never let two agents write the same files at once. Worktrees share Git refs/objects and may share credentials; do not treat them as a sandbox. Inspect and integrate through PRs; human removes clean worktrees after merge. Reviewers may use an isolated checkout or read-only diff; do not modify the implementation in review.

## Markdown handoff template

Use a handoff only for substantial/cross-session work. Use a local scratch Markdown file for ephemeral work; durable, sanitised handoffs may be stored at docs/engineering/handoffs/PROJ-101-role.md. Do not commit secrets, private Jira details, customer data or sensitive logs to a public repo. Handoffs complement, not replace, Jira/PR/CI evidence.

```markdown
# Handoff: PROJ-101 — role → next role
- Status: ready / blocked / in review / done
- Branch, worktree, commit SHA / PR:
- Approved scope, RFC revision, requirement/rule/invariant IDs, acceptance criteria / feature path:
- Files changed / write ownership:
- Decisions, constraints, assumptions:
- Commands run and observed RED/GREEN/test counts/coverage:
- CI/security evidence links and findings (sanitised):
- Not run / failed / limitations:
- Outstanding questions, risk and approval:
- Next action / owner:
- Relevant glossary/domain concepts, linked contracts and evidence (references only):
```

Use a fresh reviewer context for material changes; specialise only when needed. No self-approval or unattended merges, security exceptions or deployments.

One Product Agent role in the main session; optional bounded native Claude role: `.claude/agents/product-analyst.md`. Product skills: `.claude/skills/` and `.agents/skills/`. Use one relevant skill and avoid automatic multi-agent delegation. Codex is the initial active client and reads AGENTS.md; when Claude is selected, CLAUDE.md imports AGENTS.md. Access Jira/Slack through approved MCP; GitHub via Git and gh. Slack may carry redacted progress/questions while an agent runs, but approvals and durable handoffs remain in Jira/GitHub; messages cannot trigger local execution without separate approved automation.

## Task logging and post-merge
Use scripts/agent-log.py in each assigned worktree per AGENTS.md; one start/finish per task, safe summary, net Git diff, no sensitive prompts. Capture failed/blocked/aborted tasks too. Archive approved log before removal. After merge, fetch and fast-forward clean local main as described in TOOL-SUPPORT.md; start new work from origin/main. Git refs are shared, checked-out files are not.

## Import, shared security and failure disposition
Read profile/provenance and root AGENTS.md. Import the approved standards source and four standalone skills for each new project. Every role inherits security policy; specialist reviews initial/material risk. Ordinary PR failures remediate on same branch and story immediately while active; unrelated/preexisting nonblocking findings, separately blocked work and production defects get deduplicated linked Jira work under approved scope. Blocking checks still block. See ENGINEERING-STACK.md 2.7.1 and COMMANDS.md 5.1.1.

## GitHub evidence and learning loop
For every PR, preserve approved CI run logs/results and safe notes of tests executed, SHA, status, failure, root cause or marked hypothesis, fix and verified retest. Save material result summaries in docs/testing/results/ and actionable recurring/material/preventable lessons in docs/engineering/LESSONS-LEARNED.md (create when needed or use scaffold). Read relevant lessons at task start. Demonstrate prevention through regression tests/guardrails and propose shared patterns for reviewed central standards updates. Link evidence instead of duplicating raw reports; use approved retention, access and sanitisation; no extra Jira bug for a routine fixed failure. See ENGINEERING-STACK.md 2.7.2.


## Context checkpoints and Jira memory
Before a restart, compaction, provider switch or substantial handoff, retain the concise handoff above. An unrelated story or independent review starts fresh; a coherent story can retain working context. Read required context floor per ENGINEERING-STACK.md 1.2.4, widening to affected dependencies and constraints. Persistent memory belongs to GitHub and Jira, not a vendor's history.

At completion or meaningful blockage/handoff, the authorised writing agent posts a factual comment to the existing Jira story (no duplicate review transcript):
- Status: implementation ready for review / merged and verified / blocked / handed over; distinguish unmerged work from done.
- Summary and PR/head SHA; approved spec revision and requirement/BR/INV/scenario IDs affected.
- Observed tests and CI evidence links; failures, not run, limitations and pending checks.
- Material decision/deviation references, unresolved blockers, follow-up issue keys and next action/owner.
Confirm the comment on read-back. If write access is missing, retain a safe draft with the PR/local handoff and explicitly mark Jira comment pending. Reconcile before retrying uncertain writes. Do not transition/close the issue without authorisation. Update durable domain/glossary/specification/lessons in Git when warranted, linking them from Jira. Keep data boundaries; no sensitive prompts/logs or duplicated raw evidence.

## Jira story records and continuous learning

For Full projects, the Product Agent maintains the live Jira description: story/business value, scope/requirements, RFC and ontology traceability, rules/invariants, acceptance criteria and tagged Gherkin BDD, dependencies/risks, and a visible Definition of Ready (DoR) checklist. Record the actual readiness outcome and approval, not just a proposed checklist; reconcile resolved dependencies before Ready. No separate Jira Definition of Done (DoD) section or custom fields. Existing engineering completion gates remain mandatory.

Executing agents use Jira comments for chronological progress, blockers, approvals and handoffs. At completion the authorised Development Agent must post a consolidated factual implementation comment: what was actually built, significant technical changes, decisions/deviations, outstanding issues/technical debt, PR/commit/CI links, and observed TDD RED/GREEN and applicable test evidence (or explicitly unverified/not applicable with reason). QA/security contribute applicable validation and findings; Engineering Lead verifies required gates and records closure confirmation before authorised Done transition. Read back comments, avoid duplicates and report pending writes when access is unavailable. Never reconstruct historical approvals or test evidence as fact.

Record significant lasting project engineering decisions continuously in docs/engineering/ENGINEERING-DECISIONS.md (one running register, no individual ADRs); include date, role, decision, rationale, impact, approval status and relevant Jira/PR references. Routine details stay in Jira/PR; material scope, architecture, security, cost or business changes require human approval and approved RFC/spec updates where applicable. Update relevant glossary/domain model, data dictionary and LESSONS-LEARNED.md as warranted, without duplicating evidence or storing sensitive information.

Sprint review/closure and engineering retrospective are optional, lightweight, on request; no mandatory report, new agent or additional gate. Continuous story verification, decisions, learning and approved next-sprint preparation remain required.

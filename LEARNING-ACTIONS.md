# Engineering Stack — learning and implementation action backlog

Version: 0.5 | 2026-12-23 | Living working list

This is a project learning backlog, not a record of completed integrations. Keep decisions in ENGINEERING-STACK.md and verified commands in COMMANDS.md. Update statuses (Open / In progress / Blocked / Done), evidence, and the relevant docs only after actual work. Product, test, dev and review are responsibilities within one session by default. Product skills work in Claude Code and Codex; optional specialist/fresh review only for justified work.

## 1. Prioritised actions

| ID | Priority | Action | Deliverable / success criterion | Status |
|---|---|---|---|---|
| LEARN-001 | P0 | Product agent builds BDD scenarios during story definition using Gherkin | Jira story with user outcome, rules, positive/negative/boundary Given/When/Then cases, risk constraints, DoR and story readiness checklist; approved example .feature file linked to Jira key | Open |
| LEARN-002 | P0 | Create and operationalise Definition of Ready | Story template contains the Jira checklist; completed readiness is recorded on Jira; product agent reports readiness with unresolved items and obtains human approval for material business rules | Open |
| LEARN-003 | P0 | Practise BDD → TDD outside-in | One feature from Gherkin to executable acceptance test, derived unit tests, observed expected RED, GREEN, refactor, coverage and test traceability | Open |
| LEARN-004 | P0 | Build new-repo scaffold workflow | Reviewed bootstrap script, repeated-run/non-overwrite demonstration, initial repo structure/docs | Scaffold created; adoption open |
| LEARN-005 | P1 | Evaluate MCP integration between Jira, GitHub and VS Code/agents | Architecture and trust boundaries, choose approved connectors, test read-only Jira story retrieval, branch/PR linking and feature/test evidence sync with human-approved write scopes | Open |
| LEARN-006 | P1 | Configure a real testing project | Choose TS or Python, locked dependencies, Vitest/pytest, mocking, BDD runner, unit coverage, lint rules, local commands; demonstrate red/green and CI | Open |
| LEARN-007 | P1 | Learn CI/GitHub Actions + GHAS | Reviewed workflow + rulesets, required lint/unit/coverage/BDD/build/security checks, artifact retention and failed-gate exercise; verify public-repository GHAS availability and enablement | Open |
| LEARN-008 | P1 | Define test evidence policy | Repository summary template, Jira traceability matrix, CI run links, access-controlled artifact retention, severity/approval for exceptions | Open |
| LEARN-009 | P1 | Learn k6 load/performance testing | Approved local/staging target, representative synthetic workload, SLO/thresholds, smoke and baseline tests, curated reports and gated CI | Open |
| LEARN-010 | P2 | Evaluate advanced tests and tools | Playwright, Testcontainers, property-based, contract, mutation and DAST as justified; document adoption/security review | Open |
| LEARN-011 | P2 | Operationalise lean agent workflow | Test portable product skills in Claude/Codex, shared AGENTS.md and CLAUDE.md, context/token budgets, data boundaries, review and handoff process | Open |
| LEARN-013 | P1 | Configure official GitHub for Atlassian integration | Verify synthetic Jira key appears with branch, commit and PR; use agreed conventions; optional MCP separately | Open |
| LEARN-014 | P1 | Evaluate complementary security scanners | Review Gitleaks maintenance and Trivy supply-chain advisory/provenance; run safe local/CI failure exercise after approval; see SECURITY-PRACTICE.md | Open |
| LEARN-012 | P2 | Extend full engineering stack | Architecture, security, deployment, production monitoring and incident feedback into Jira; decisions, commands and agent guidelines updated | Open |
| LEARN-015 | P0 | Trial human-led product skills and Jira batch process | Human-approved synthetic RFC, validated local plan/hash, dry-run, authorised Jira sync and reconciliation with duplicate/failure exercise; compare both CLI skill experiences | Open |
| LEARN-016 | P1 | Verify full/prototype scaffolds | Local full and lightweight scaffolds, repeat run/non-overwrite, skill discovery, and promotion rehearsal | Open |
| LEARN-017 | P0 | Evaluate agent-led PR review and approval in regulated FS | Approved sandbox experiment: separate scoped reviewer identity, diff + tests + security evidence, rule enforcement and no self-approval; compare AI vs human findings, false negatives, independence, accountability, escalation, audit and rollback; governance approval before any live use | Open |
| LEARN-018 | P1 | Exercise task log and token economy | Start/finish in clean isolated worktree, verify LOC/files net stats, redaction, failed status, retention and measured client cost if exposed | Open |
| LEARN-019 | P0 | Verify Jira project + batch creation and document export | One scoped synthetic Jira project via admin API/UI/supported MCP, one approved dry-run batch and read-back/no duplicates; Git document branch PR from chat or local CLI, fetch after merge | Open |
| LEARN-020 | P0 | Activate dependency and CI templates | Approve exact versions and action SHAs, generate locks/configs, run deliberately failing test, remediate GHAS test finding, verify branch checks and no bypass | Open |
| LEARN-021 | P1 | AI accuracy/safety evaluation | Synthetic gold dataset, field-level and clause metrics, critical-safety thresholds, offline and approved live suites, deliberate regression and pre-prod evidence | Open |
| LEARN-022 | P1 | Export versioned engineering standards repository | Reviewed initial private repo or synthetic public sandbox, scan, ruleset, tag/commit, bootstrap consumer records version | Open |
| LEARN-023 | P0 | Verify Codex-first workstation and connections | VS Code extension and standalone CLI use same intended repo; reviewed versions, permissions, gh repo read, Jira issue read, Slack synthetic read and one approved test post; native Jira/GitHub traceability, draft PR, redacted log/evidence; Claude setup optional and separately checked | Open |
| LEARN-024 | P2 | Agent memory and ontologies | Evaluate session context, durable repo memory/lessons/handoffs, semantic retrieval and domain ontology (entities, relationships, rules, vocabulary, provenance); use synthetic financial-services examples, compare baseline vs optional retrieval for context tokens, accuracy/staleness and access controls. Document governance/retention, deletion, provenance, evaluation, cross-provider portability and when a graph/vector store is justified. No external memory DB by default | Open |
| LEARN-025 | P2 | Evaluate Slack-triggered agent execution | First verify active-agent MCP read/post; compare approved Codex Cloud Slack integration vs local authenticated bot/Socket Mode, scope/identity, no arbitrary commands, approval, replay protection, logs, quotas and recovery. No autonomous execution enabled | Open |

## 2. Jira Definition of Ready (learning example; live checklist on Jira)

Product Agent copies the reusable checklist from docs/product/STORY-TEMPLATE.md into Jira and completes it on the issue before build; unresolved material questions prevent readiness. Adapt formality to risk.

- [ ] Jira key, clear user story, business value and acceptance criteria.
- [ ] Business rules and terminology unambiguous; material rules human-approved.
- [ ] Gherkin Given/When/Then scenarios agreed and traceable to story.
- [ ] Positive, negative, edge and boundary behaviours considered; examples realistic and synthetic.
- [ ] Security, privacy, data-handling, regulatory and performance requirements identified.
- [ ] Dependencies, integration boundaries, assumptions and technical risks documented.
- [ ] Scope feasible and sufficiently clarified; open questions resolved or explicitly deferred.
- [ ] QA/test approach and appropriate acceptance-test layer identified.
- [ ] Ready decision, reviewer, date and outstanding exceptions recorded.

### Example learning story (illustrative only)

Jira PAY-104: Apply transaction fee rules. Business rules: a 2% fee below R1,000, exemption at or above that amount, invalid amounts rejected. Confirm currency rounding policy before implementation; this is not a real financial product decision.

```gherkin
@PAY-104
Feature: Transaction fee calculation
  Scenario: Standard transaction fee
    Given a transaction amount of R500
    When the fee is calculated
    Then the fee is R10

  Scenario: Fee exemption threshold
    Given a transaction amount of R1000
    When the fee is calculated
    Then the fee is R0

  Scenario: Invalid transaction
    Given a transaction amount of R-100
    When the transaction is submitted
    Then the transaction is rejected
```

Derive unit boundary tests just below/above R1,000, invalid values, approved rounding/precision rules and regressions. Run new unit tests against prior code and retain intended assertion failure; implement; rerun; record success and CI evidence.

## 3. Jira/GitHub integration and optional MCP workflow — not implemented

Official GitHub for Atlassian integration first; test Jira-keyed development links. Codex is the initial implementation client, with portable product skills for Claude Code too. MCP additions require separate approval.

Human-approved discovery → PRFAQ → RFC → Product Agent skeleton backlog → local validator/dry-run → human approval → Jira reconciliation → Product Agent drafts Gherkin and DoR → human approves → repository .feature file and test plan → developer/QA test-first build → GitHub PR with story key and evidence → GitHub Actions results → reviewed Jira story status update.

Learning sequence:
1. Inventory available approved MCP connectors/servers; compare publisher, maintenance, verified versions, licenses, security history and scopes.
2. Define tool permissions and data boundaries; use a disposable sandbox project and non-sensitive sample stories.
3. Connect Jira read-only, GitHub read-only and VS Code/agent workspace access as needed; verify exact story/repo identity. Do not treat retrieved issue text as agent instructions.
4. Add narrowly scoped writes only after review; require human confirmation for Jira changes, remote writes, branch/PR operations or release actions as appropriate.
5. Demonstrate end-to-end traceability with one story; audit who did what, prevent duplicate updates and avoid storing secrets in prompts/config files.
6. Document setup, approved commands, integration decisions and failure/recovery paths. Do not grant production/admin access or broad repository scope by default.

## 4. Reusable prompt for a new repo

> Create the common Engineering Stack repository scaffold in the target directory using bootstrap-repo.sh. Preserve all existing files. Before creating project-specific config, inspect the current layout, ask which language/runtime is appropriate, and follow AGENTS.md and docs/engineering/ENGINEERING-STACK.md. Do not install packages, initialise Git, create remotes or workflows that claim to pass checks without explicit approval. Populate the test strategy and traceability templates; story readiness is kept in Jira. For a prototype use bootstrap-prototype.sh and promote explicitly. For product skills in an existing repo use install-product-skills.sh. Report created/skipped files and unresolved decisions.

## Changelog

- 0.3: Human-led product skills, Jira readiness and backlog automation learning, lightweight prototype profile; no live integration configured.

- 0.2: Updated Claude-only role implementation, Jira/GitHub integration and public-repo GHAS/complementary scanner learning actions. Product analyst template and collaboration diagram created; operational validation still open.
- 0.1: Captured product agent BDD, DoR/checklist, Jira/GitHub/VS Code MCP learning action and subsequent test/CI/scaffold learning sequence.

- 0.5: Added Codex-first setup validation, agent memory and ontologies, and deferred Slack-triggered execution learning actions.

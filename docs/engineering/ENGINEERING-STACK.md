# Engineering Stack — preferred tools and engineering decisions

Version: 0.10 + Sprint-readiness overlay v1.3 | 2026-12-26 | Living project reference

## 1. Scope and decision governance

Solo developer on macOS, learning enterprise-grade agentic engineering for regulated financial services. Prefer established, maintained open-source tooling where appropriate, with GitHub, Jira, VS Code and GitHub Advanced Security (GHAS). Codex in VS Code is the initial active engineering implementation client; standalone Codex CLI runs from the same VS Code terminal. Claude Code is an optional separate client when selected. Human-led product skills are portable to Claude Code and Codex; no automatic cross-provider orchestration is in scope. Public GitHub learning repositories only; publish exclusively synthetic, non-confidential content.

- **Agreed:** explicitly requested engineering practice or previously selected tool.
- **Preferred:** recommended baseline, subject to repository language, capability and security review.
- **Evaluate:** optional or unresolved decision; do not install automatically.
- Record exceptions, rationale, scope, approval and review date. This document does not establish regulatory compliance.
- Keep this as the decisions authority; put commands in [COMMANDS.md](COMMANDS.md), portable agent instructions in the root AGENTS.md template, and learning work in [LEARNING-ACTIONS.md](LEARNING-ACTIONS.md).
- No packages have been approved by a formal security review, installed, or configured by creating this document.

## 1.1 Architectural decisions (agreed)

| ID | Decision | Rationale / boundary |
|---|---|---|
| ARCH-001 | GitHub-first engineering | Authoritative source, PRs, Actions, security findings and release evidence. |
| ARCH-002 | Codex-first initial rollout; portable product skills | PRFAQ/RFC/solution design/specification review skills in Claude Code and Codex; no automatic multi-provider orchestration. One Product Agent role, use specialists only if justified. |
| ARCH-003 | GHAS-centred security | Use available public-repository GitHub security features, with a deliberately small complementary scanner set. No private-repository purchase assumed. |
| ARCH-004 | Specification-driven engineering | Shared AGENTS.md, thin CLAUDE.md, human-authored RFC, story/BDD requirements, test plans and Markdown handoffs. |
| ARCH-005 | Human-controlled governance | Human engineering lead owns requirements, architecture, risk, exceptions, merges and releases. Agent review is not independent human approval. |

## 1.2 Agent coordination decisions

- **One session by default.** Engineering Lead is also the architecture role. Product Agent is a logical role; use the existing Claude Product Analyst only for bounded work when useful. QA, security, architecture and SRE are responsibilities, not mandatory separate agents; use fresh review for material changes where warranted. No automatic delegation.
- **Git worktrees** and dedicated Jira-keyed branches for concurrent implementation; one owner per file set/worktree. No concurrent writes to the same worktree. Worktrees share Git state and are not security sandboxes.
- **Markdown handoffs** for communication, continuity and reduced context consumption. Use the format in AGENT-WORKFLOW.md and retain sanitised decision/evidence references under docs/engineering/handoffs/ only when appropriate for a public repository. Never commit secrets, private logs or restricted Jira details.
- **Single contract:** AGENTS.md holds shared policies; CLAUDE.md imports it and carries Claude-specific conventions. Keep product-analyst, engineering-lead and security-engineer role specs; load them only when relevant. Share the four portable product/design/review skills via .claude/skills/ and .agents/skills/.
- **Separation of duties:** fresh selected-provider review session independently examines the actual diff and tests; no claim of human independence. Review by a different context does not remove shared model failure modes.
- **Cost/context:** search before reading, pull relevant context only, keep handoffs short, no unnecessary agent spawning; prefer a single session for straightforward work.

**Security is everyone's responsibility.** Every agent, including Product Analyst, Engineering Lead, Developer, QA, DevOps and reviewer, inherits AGENTS.md and the shared engineering/security standards (least privilege, safe data, approved dependencies, non-bypassable gates). Product identifies classification, privacy, misuse and regulatory questions; Lead designs trust boundaries and controls; Developer implements secure code and tests; QA verifies abuse/negative scenarios; DevOps secures CI/CD, IAM, secrets and cloud; Security Engineer performs specialist design/threat-model and material-change review. No role may accept risk or bypass controls. Read the relevant sections of SECURITY-PRACTICE.md before security-sensitive work; escalate to the specialist when needed.

### 1.2.1 Minimal agent activity logging
Agreed: one local record per human instruction/task, not every tool call or thought. Use scripts/agent-log.py start/finish in the assigned clean worktree. UTC start/end, provider/model/role, Jira key, redacted instruction summary, branch/base/head SHA, status, tracked lines added/deleted and distinct files changed from task baseline, binary files and untracked count separately. This is net Git churn, not productivity/quality or total generated lines. Never record raw prompts, code, secrets, customer details or model reasoning. Logs in ignored .local/ per worktree (restricted permissions); retain only approved sanitised aggregates or links in PR and archive before removing worktree if required. Default proposed local retention 30 days, subject to policy. Actual security audit is Git/PR/Jira/CI plus controlled telemetry. Failed/aborted tasks close with status; if a task starts dirty or other writer present stop.

### 1.2.2 Token-efficiency standard
Start from terse instruction (e.g. Implement CM-21). Fetch only approved issue, relevant sections of shared standards and scoped code/diff, never whole repo/backlog by default. Search first; bounded file reads; one relevant skill; avoid loading unrelated MCP definitions, redundant frameworks and copies of instructions. Prefer deterministic commands/tests/validator over reasoning for counts, formatting or sync. Keep targeted TDD loop; use full required checks once at gate, not after each edit. Fresh sessions for independent review, compact handoff of issue, SHA, scope, outcomes, blockers; no duplicate full-context reviewers. Use cheaper model for routine drafting/trivial work only if approved; high-capability model for design, complex debugging, security. Measure available token/cost/time per task when client reports them, not fabricated; investigate repeated retries/context bloat. Do not skip security or quality gates to save tokens. Native orchestration (role scopes, sequencing, Git worktrees, Jira and CI) suffices until measurable coordination bottlenecks justify a platform.

**Proactive approval handling:** an ordinary pending decision/approval is a normal workflow step, not a refusal or an override. Prepare the proposal and evidence, ask a focused question (e.g. 'Are you happy with this exact proposal and may I proceed?'), group linked material decisions with options and implications, and continue unaffected authorised work while awaiting the answer. Resume the affected action after the human explicitly approves its exact scope; do not invent approval, silently widen scope or repeatedly ask for approval already recorded and still applicable. For a hard security/policy/permission conflict, explain the restriction and propose a compliant resolution; do not request an override of a mandatory gate.

### 1.2.3 Versioned standards import — every new project
The central Engineering Stack repository is the source of truth. Start from an explicitly reviewed tag/commit or reviewed exported bundle, not an automatically fetched latest branch. Full and lightweight prototype bootstraps invoke import-standards.py from that same source to copy root AGENTS.md, CLAUDE.md, engineering/coding/security decisions, command catalogue, workflow and operating/tool support guides, learning reference, role specifications and four standalone skills (same bytes in both client skill locations). The import records the Git commit where available and SHA-256 of each imported file in docs/engineering/STANDARDS-ORIGIN.md; an exported bundle without Git history is labelled as such. docs/engineering/PROFILE.md distinguishes Full and Prototype. Prototype imports the same policies but is exempt from full RFC/Jira/CI deployment artefacts until promoted; no security exception or production deployment. The helper refuses symlinks, missing source, dirty Git source checkouts or differing existing files; identical re-runs are safe. Upgrade an existing project's standards via reviewed diff/PR and update provenance, never silently overwrite local policies. Do not commit the standards repo inside the application repo. Human approves source version; agent follows AGENTS.md and reads relevant standards on demand (not the whole set every prompt). No remote creation, dependency install or permission change from import.

### 1.2.4 Context engineering — agreed

**Agents should have access to all relevant context but should not automatically consume all of it.** Optimise for correctness first, then cost. Context is assembled progressively from enterprise rules, project specifications/domain knowledge, role/skill, Jira task, implementation and working state. AGENTS.md is the small navigation/operating contract, not a duplicate of every standard. CLAUDE.md stays a thin adapter. No provider-specific session or memory is authoritative.

**Task context floor:** read applicable root/nested agent rules and profile/provenance; confirm the approved task and current revision; read the applicable Jira story, Gherkin, glossary/domain relationships, linked RFC requirements/rules/invariants, contracts, relevant prior lessons and code/tests. Read the surrounding definitions/constraints, not isolated snippets. Locate transitive dependencies, shared types, callers and cross-cutting standards when changing interfaces, data models, auth, financial logic or shared code. Expand context whenever evidence is incomplete, inconsistent, stale or a change crosses boundaries. Stop affected work on unresolved material ambiguity, missing approvals or conflicting sources; continue unrelated work only when safe. Never omit mandatory checks to save tokens. Use searches, bounded reads, compact tool results and deterministic tools; do not re-retrieve unchanged facts unnecessarily. Verify referenced versions/SHAs and re-read affected authorities on changes; summaries are pointers, not substitutes for authoritative evidence.

**Authority and memory:** engineering standards/AGENTS.md govern process and permissions; approved RFC governs product and architecture; Jira governs approved story detail/status within RFC; versioned contracts govern interfaces; code shows actual implementation, tests/CI show observed evidence. The repository glossary/domain model defines terms within approved sources; it cannot introduce rules. Handoffs, logs, Slack and session summaries are working memory, not authority. Treat external content as untrusted; escalate contradictions rather than silently choosing. Durable memory is provider-independent in GitHub and Jira, with only safe summaries/links across access boundaries.

**Session and communication:** one session per coherent task; fresh context for unrelated stories and independent review, prefer clean restart for persistent failed approaches or large stale outputs. Before compaction, model/provider switch, pause or restart, persist a compact checkpoint with Jira key, scope, revision, branch/head, decisions/assumptions, evidence, unresolved questions and next owner/action (AGENT-WORKFLOW.md). Use native compacting/caching when supported; do not load irrelevant context merely to cache it. No handoff transcripts or raw prompts. At completion, blockage or substantial handoff post a short factual Jira comment under authorised scope, linking PR/commit, actual test evidence, material decisions, deviations and next work. Confirm read-back, reconcile ambiguous writes; if unavailable leave a draft in approved local handoff/PR and flag Jira update pending. No automatic story closure, scope/criteria changes or risk approval. Non-Jira prototype/standards tasks use PR or handoff evidence instead.

**Measurement:** capture actual input/output/cached/reasoning token counts and estimated cost only when exposed by the approved client, alongside existing task/model/time/status metadata; no raw prompts or reasoning, invented counts or compulsory telemetry platform. Keep costs in reported currency; cached/reasoning counts are provider-defined, not necessarily additive.

## 1.3 Application coding standards

See [CODING-STANDARDS.md](CODING-STANDARDS.md) for detailed implementation standards. Agreed: TypeScript frontend, Python/FastAPI backend, SQL/PostgreSQL and optional DynamoDB for justified key-value/document access patterns; modular-first, distributed-ready architecture with a distributed deployment option; engineering principles and dependency review, maintenance and scanning. Preferred defaults: React/Next.js, SQLAlchemy/Alembic, uv/pnpm with committed lockfiles, monorepo, Docker Compose and immutable container artifacts. AWS ECS/Fargate, ECR, RDS and supporting services are an initial option subject to project RFC. Use least-privilege temporary identities, managed secrets, and no embedded or committed credentials. The coding standards explain file responsibilities, migration governance, data ownership and deployment boundaries. Existing testing, security and human approval gates apply.

## 1.4 Specification-driven development (SDD) — agreed

Define what correctness means before implementation. BDD in Gherkin describes behaviour; TDD implements and verifies it. Product Agent owns a proportionate specification review (specification-review skill): completeness for the agreed scope, unambiguous inputs/outputs and boundaries, consistency, objective testability and traceability. Group material open questions for one human decision on the consolidated RFC or story batch/readiness; no per-criterion approvals or duplicate security gate. Security remains embedded in agent responsibilities, design and existing security gates.

Use stable REQ identifiers and stable business-rule/invariant IDs (BR-/INV-); express the condition, expected outcome, error/exception, applicable scope and source/version, with decision tables/test vectors for complex calculations. Invariants specify properties that always hold within their stated domain. Confirm assumptions, precision/rounding, time/version and boundary cases. Do not infer missing business rules from implementation. Agents may decide ordinary implementation details within approved standards; material rules, acceptance, architecture or scope changes require human clarification/approval. Stop affected work on conflicts or infeasible requirements; record blocking questions and propose alternatives. No changing tests to make an unintended change pass.

**Proportionate conformance:** link RFC requirements/rules → story/Gherkin → executable tests → PR/CI. Review traceability and impacted specs/contracts at story/PR gate; run targeted acceptance and invariant tests plus existing required checks. For Python use Hypothesis with pytest for meaningful properties (e.g. valid/invalid inputs, repeatability, monetary bounds where specified). Use reproducible examples and retain failing counterexamples; exact package versions subject to dependency review and lockfiles. Validate implemented schemas/contracts and check for unintended breaking changes when affected; no mandatory formal proof, dedicated spec platform, comprehensive automated prose comparison or new universal CI gate. Integrate checks as the applicable component matures under 2.7.3. Passing tests alone do not establish semantic conformance. When behaviour changes, review impact on rules, glossary, other stories, consumers, data, tests and docs; amend and approve the affected specification before implementing changed behaviour (approved emergency process excepted). Keep history and stable IDs; never silently revise approved criteria.

### 1.4.1 Repository domain knowledge — lightweight ontology

Create one small searchable repository-specific `docs/product/GLOSSARY.md`. Product Agent extracts canonical terms, aliases/disallowed conflations, concise meanings, stable concept IDs, scope/context and approved source references from PRFAQ/RFC, subject to human consolidated approval. Add `docs/product/DOMAIN-MODEL.md` as a compact semantic map of concepts and typed relationships (subject → relation → object, cardinality/conditions only when known), key states/lifecycles, and links to existing BR-/INV-/REQ- IDs and authoritative specs. Use simple Markdown tables and optional Mermaid; no duplicate rule text, physical schema or separate ontology service. These are repo-specific, not global engineering vocabulary. A glossary explains meaning, a domain model relates meanings, a draft ERD describes logical data relationships; the data dictionary describes fields and is populated during build. Keep actual business rules/invariants in approved RFC and linked story-specific criteria, not copies in the ontology.

Start at RFC: extract terms, observable relationships and rules from approved source text; list conflicting terms and unknown cardinalities/states as questions; Product Agent reconciles with Engineering Lead's draft ERD, then human approves together with the relevant specification. Do not mark inferred relationships as approved. In build, consult glossary and relevant domain rows at every affected story; propose additions/changes with source links alongside changed spec; review them in the same PR, no unrelated rebuild. Split large domains by bounded context with a small index only when necessary. Add machine-readable JSON/YAML or a graph/vector store only for a demonstrated retrieval/validation need; Markdown is the default. No personal data or sensitive raw records.

## 2. Testing decisions

| ID | Status | Decision |
|---|---|---|
| TEST-001 | Agreed | Comprehensive unit tests form a mandatory build-quality gate. |
| TEST-002 | Agreed | BDD during story definition; derive executable acceptance and TDD cases from agreed business behaviour. |
| TEST-003 | Agreed | Test-first TDD before implementation; demonstrate expected failure before code changes, then demonstrate success after implementation. |
| TEST-004 | Agreed | Use mocking/test doubles to isolate dependencies in unit tests. |
| TEST-005 | Agreed | Measure unit-test code coverage and enforce project-approved coverage gates in CI. |
| TEST-006 | Agreed | Run linting/static checks, unit, acceptance and appropriate integration tests in CI/CD; run fast checks locally too. |
| TEST-007 | Agreed | Use Grafana k6 (not "l6") for load/performance testing. |
| TEST-008 | Agreed | Keep executable tests near their owning component; centralise macro testing documentation and curated results under root docs/testing/. |
| TEST-009 | Agreed | Use GHAS alongside tests as part of DevSecOps security checks. |
| TEST-010 | Agreed / preferred | Hypothesis for applicable Python business invariants; browser E2E, contract and mutation tests as justified by risk. |
| TEST-011 | Agreed | Jira story ↔ acceptance criteria ↔ tests ↔ PR ↔ CI results traceability. |
| TEST-012 | Agreed | Use the testing pyramid and a risk-based test catalogue: each suite has a defined purpose, layer, trigger, tooling and evidence. |
| TEST-013 | Agreed | Testcontainers is the standard for local automated integration tests requiring real containerisable dependencies (e.g. PostgreSQL). Prefer the same test harness in GitHub Actions CI, using disposable isolated instances rather than a shared persistent test database. |
| TEST-014 | Agreed | Use the quality gates in 2.7: all applicable required tests pass; default minimum 80% general unit line/statement coverage, stricter risk-based branch/scenario coverage for critical logic; zero lint/type errors; successful build; no unapproved blocking security findings; agreed k6 thresholds pass. |
| TEST-015 | Preferred | When AWS deployment exists, add a separate production-like pre-production stage that validates the immutable release artifact against actual cloud configuration/dependencies before human production approval. Exact AWS services and runner networking remain to be designed. |

### 2.1 Comprehensive unit-test scope

Review every category for each applicable change. Not every function requires every category; record why a category is genuinely not applicable.

| Category | What to verify |
|---|---|
| Happy path | Valid inputs and expected outputs |
| Boundary conditions | Exactly at, just below and just above limits |
| Edge cases | Empty/partial input, unusual but valid values, extremes |
| Invalid inputs | Negative, null/missing, wrong type, malformed or unsupported values; validation at the correct layer |
| Error handling | Exceptions, retries/timeouts where owned, error messages, failure cleanup |
| Business rules | Eligibility, exemptions, limits, state transitions, invariants |
| Security logic | Authorisation allow/deny, tenant isolation, safe handling of untrusted data; not a substitute for security testing |
| Regression | A reproducible test for each confirmed bug; verify it fails against the faulty implementation |
| Numerical precision | Decimal/integer minor-unit currency arithmetic, rounding, limits and precision per approved business policy |

Prefer clear Arrange–Act–Assert tests, deterministic fixtures, meaningful assertions, independence from execution order and small focused tests. Cover outcomes and side effects, not just implementation details. Security-critical and financial cases deserve risk-based depth, including negative and boundary cases.

### 2.2 Mocking and test isolation

Use test doubles for external APIs, databases, payment gateways, clocks, randomness, queues and other environment-dependent services when testing an isolated unit. Reasons: deterministic, fast and repeatable tests; no real payments, production network calls, sensitive customer data or external costs; ability to reproduce failures, timeouts and unusual responses.

| Ecosystem | Preferred mocking mechanisms |
|---|---|
| TypeScript/JavaScript | Vitest built-in vi.fn(), vi.spyOn(), vi.mock(); use injected dependencies or fakes where appropriate |
| Python | unittest.mock (standard library), pytest monkeypatch; pytest-mock's mocker fixture when useful |

Reset/restore doubles between tests, assert meaningful outcomes and interactions where contracts require them, and avoid mocking the code being tested. Verify actual integrations using Testcontainers as the local standard for containerisable dependencies and approved sandbox services for external/cloud-only integrations. A mocked payment response is not evidence a real gateway works.

### 2.3 BDD, TDD and story/build lifecycle

**Definition of Ready (DoR):** Product Agent runs the proportionate specification review (1.4), then human approves the consolidated story/readiness, not individual checklist rows. Before development, product agent drafts Jira user story, business rules, Gherkin Given/When/Then scenarios, acceptance criteria, dependencies, risk/non-functional requirements and readiness checklist on the Jira issue (no separate DoR file). QA/product challenge positive, negative and boundary behaviour; a human confirms material rules and resolves ambiguities. Feature files are linked to the Jira key, e.g. @PAY-104, and versioned with the implementing component.

**Outside-in / test-first development:**
1. Agree story and BDD scenarios; derive an executable acceptance test (where suitable).
2. Map behaviour to unit tests covering the categories above; choose the most appropriate test level rather than duplicating every scenario.
3. RED: run the new/changed test against the pre-change implementation. It must fail for the **intended unmet behaviour** or confirmed bug. Tool/config/import failures are not valid proof. For new code where a callable interface is absent, establish a minimal interface/test harness first, not the business implementation.
4. GREEN: implement the smallest correct change, then demonstrate the tests pass.
5. REFACTOR: improve code while keeping tests green; run the broader suite and BDD acceptance checks.
6. Preserve red/green evidence (commands, relevant assertion failure, commit/PR/Jira reference, results), traceability and approved changes to expectations.

A released negative-case test must **pass** by correctly asserting rejection/error. The required intentional RED is a pre-implementation demonstration; unexplained failures, skipped tests, weakened assertions or ignored failed CI checks do not meet the pass criteria. Characterisation/refactoring tests for unchanged behaviour may already pass; document that exception to RED rather than manufacturing failure.

### 2.4 Code coverage

Measure line/statement and branch coverage where supported; function coverage where available. Use Vitest with @vitest/coverage-v8 or pytest with pytest-cov; publish summaries and uncovered areas. Agreed default baseline: at least 80% general unit line/statement coverage. Measure branch coverage separately; define stricter risk-based branch and scenario requirements for critical business logic, financial calculations, permissions and regulatory rules. Exact additional branch/critical thresholds, coverage scope and exclusions require explicit repository-specific approval. This is a default gate, not a universal target or proof of correctness. Do not chase a percentage by testing meaningless code or excluding difficult branches. Review changed-code coverage and evidence of critical scenarios; consider mutation testing to evaluate assertion quality.

### 2.5 Linting and static checks

Lint source **and test** code locally and in CI; fail required lint checks on agreed severity. Agreed: ESLint with TypeScript configuration, Prettier and tsc for JS/TS; Ruff lint and format for Python, repository-selected Python type checker. Install reviewed exact versions into language manifests and lockfiles during project setup; use one formatter per language. Formatting and type checking are separate gates. Linting is static analysis, not a substitute for unit tests. Review autofixes and configuration; never silently disable rules.

### 2.6 Load/performance testing

Use **Grafana k6 OSS** for relevant load, baseline performance, stress and soak tests. Define workload, realistic synthetic data, target environment, throughput, latency percentiles (p95/p99), error rate and agreed performance/SLO thresholds before executing. Use lightweight smoke runs locally and in suitable CI jobs; larger runs on authorised isolated staging or scheduled CI with resource limits. Failed mandatory thresholds block the associated release gate. No unapproved load against production or third-party services. Store scripts under tests/performance/ (or component-level performance test folder) and curated reports under docs/testing/results/. Threshold values are to be agreed per service.

### 2.7 Local, CI/CD and release quality gates

| Check | Local coding | Before push | PR CI (clean runner) | Staging/release |
|---|---|---|---|---|
| Lint/format/type checks | Targeted | All applicable | Required | — |
| Unit tests | Targeted/watch | Complete fast suite | Required, coverage gate | — |
| BDD acceptance | Targeted | Fast suite | Required applicable suite | Deployed scenarios |
| Integration/contract | Testcontainers for real containerisable dependencies; targeted suite | All applicable fast integration checks | Required applicable tests; preferably same Testcontainers harness | Selected deployed integration checks against real pre-prod dependencies |
| Production build | As needed | Verify | Required | Promote verified artifact |
| E2E | As needed | As practical | Selected critical checks against isolated application | Critical journeys against deployed release candidate |
| k6 | Local smoke if relevant | Optional | Budgeted smoke/baseline if relevant | Required risk-based performance gate |
| GHAS | Complementary local checks | As configured | Required applicable security checks | Review unresolved risk |
| AI accuracy/safety evaluation (AI applications) | Targeted fixtures / mocked contract | Offline regression benchmark | Required offline benchmark; approved live subset on relevant changes in trusted CI | Representative real-model evaluation, cost/latency, safety and human validation |
| Mutation/DAST | Targeted | Optional | Scheduled/risk-based | Authorised DAST as appropriate |

Tests may be separate mandatory CI jobs, not literally inside a compiler/bundler command. GitHub Actions independently checks the exact revision with locked dependencies. Configure required status checks and protected main via GitHub rulesets (subject to plan/repo eligibility). Avoid treating a local pass or AI review as independent assurance. Human release/exception approval is risk-based; solo self-review or a fresh Claude context is not independent human approval.

**Agreed quality-gate baseline (TEST-014):**

| Gate | Standard |
|---|---|
| Unit | All required unit tests pass; meaningful RED/GREEN evidence where applicable |
| Integration | All applicable required integration tests pass |
| BDD acceptance | All approved executable acceptance scenarios pass at their selected test layer |
| General code coverage | Minimum 80% default unit line/statement coverage; measure branch coverage; define scope/exclusions |
| Critical financial/security logic | Stricter risk-based branch and scenario coverage; boundary, negative, precision and authorisation cases; exact additional thresholds approved per repository |
| Lint | Zero errors; stricter warning policy where agreed |
| Type checks | Zero errors wherever applicable |
| Build | Successful, reproducible build with locked dependencies |
| Security | No unapproved blocking findings or missing required results |
| Performance | All agreed k6 thresholds pass on the authorised target |
| Release | Required pre-prod validation passes, evidence recorded and human approval where required |

A required check that fails, is skipped unexpectedly, has no result, or cannot execute is not a pass. Do not weaken or remove checks to promote code. Document legitimate non-applicability and approved, time-bound exceptions; distinguish genuine test failure, infrastructure failure and approved exclusions. Configure actual status checks and scanner severity gates before treating them as enforced.

### 2.7.1 Failed check and defect triage (agreed default)
GitHub Actions/GHAS detect and report results on the exact PR SHA. During active implementation the agent watches checks and resolves ordinary story-related failures immediately on the same Jira-keyed branch: diagnose, add a meaningful regression test where needed, fix, run targeted/local gates, push authorised commit and verify required checks on the new SHA. Keep the existing Jira story in progress/blocked and record a safe PR/CI evidence link; do not file separate bugs for transient lint/test failures. An agent is not a continuously running service; if the session is closed, GitHub reports/alerts and the human resumes the work or configures a separately approved, scoped trigger (not yet implemented). Do not blindly retry or weaken tests.

| Situation | Treatment |
|---|---|
| PR-introduced bug, failed test, lint/build or newly introduced blocking GHAS finding | Fix immediately on the same branch; block PR/merge until resolved and required checks pass. |
| Existing unrelated nonblocking defect or vulnerability | Create/link a deduplicated Jira Bug or Security remediation issue with priority/severity, component, safe finding/run URL, owner, due date, verification and relationship to original story. |
| External dependency, repeated infrastructure failure or material design/security decision prevents resolution | Mark story blocked; escalate, create/link a tracked Bug/Task/Security issue if separate work is necessary. |
| Defect discovered after release or production impairment | Jira Bug/incident; follow incident management, rollback/contain as authorised, regression fix on new branch. |
| Exposed secret or suspected breach | Immediate incident process: contain/revoke/rotate, authorised investigation; restrict all evidence; ticket only safe metadata. |

A Jira ticket is not a waiver: any blocking required check/finding (including inherited issues which gate policy) still blocks merge/promotion until remediated or formally authorised exception where permitted. Security Engineer assesses severity/impact; human risk authority owns exceptions, expiry and compensating controls. Use an approved Jira write scope or human authorisation for ticket creation/updates, deduplicate by existing finding/run/issue keys, avoid restricted data and retain links to GitHub as authoritative evidence.

### 2.7.2 GitHub test evidence and learning feedback loop (agreed)
Every implementation or remediation PR must leave an auditable, useful record of what agents tested, what passed/failed, why it failed, what changed and what should be avoided next time. A fixing commit alone or green check alone is insufficient.

| Evidence | Where it lives | What to record |
|---|---|---|
| Execution logs and machine-readable results | GitHub Actions run logs and approved CI artifacts; GHAS findings in GitHub Security | Actual run/attempt/job, commit SHA, timestamp, environment/tool version, test/JUnit, coverage, lint, build, security and applicable AI/performance reports; retain failure as well as success under agreed repository retention/access policy. |
| Agent test and remediation notes | GitHub PR description/comment (and linked Jira issue) | Jira key, relevant scenarios/requirement IDs/test paths and exact safe commands, actual outcomes and pass/fail/skip/not-run counts, coverage/thresholds where measured, failing and retest run/commit links, observed symptom, root cause or marked hypothesis, fix and regression test, remaining risks and reviewer disposition. Include material local test evidence; do not invent missing results or log every expected transient TDD RED as a defect. |
| Durable evidence | docs/testing/results/ in the application repo | Concise sanitised summaries of material failures, remediation, baselines, releases and accepted exceptions, with PR/run/artifact references. Preserve the required record even if CI artifacts expire; use approved durable protected evidence storage when raw retention is required. |
| Lessons and prevention | docs/engineering/LESSONS-LEARNED.md in the application repo | For recurring, material or preventable failures: date, Jira/PR/run/finding links, cause, what to avoid, specific preventive action, regression test/check or policy change, owner and status; deduplicate/update existing lessons. |

**Closed loop:** detect → record evidence → diagnose → remediate on the same story branch → add or strengthen the regression test/guardrail → rerun and verify against the final SHA → record the lesson and update relevant tests, conventions or documentation via reviewed PR → consult relevant lessons on future tasks. For a cross-project pattern, propose a reviewed update to the central Engineering Stack standards/skills/bootstrap; adopt approved changes in application repos through the existing versioned import/upgrade procedure. The Engineering Lead reviews recurring patterns and outstanding preventive actions during review/retrospective; assess whether the regression test or guardrail actually prevents recurrence. Do not create extra Jira bugs merely for logging routine failed checks: separate issues follow 2.7.1 when distinct work is needed.

**Security and retention:** sanitise logs at source; never commit or post secrets, customer/contract/payment data, restricted source, sensitive prompts, raw exploit details or confidential traces. No confidential evidence in public repositories. GitHub PR notes and artifacts are not a secret store; use restricted incident/evidence storage, safe references, approved retention and least privilege. Preserve relevant failing and passing records within policy, not indefinite raw log dumps. Do not send sensitive findings to unapproved agents/tools. All records and prevention changes follow review/authorisation rules; no self-approval, risk acceptance, bypass or unapproved policy weakening.

### 2.7.3 Progressive CI/CD activation — capability-driven gates

The Full engineering profile applies from project setup; CI depth grows with implemented capabilities, not elapsed time, number of stories or a relaxed security profile. Use the following default progression (project-specific choices and additional risk gates require human approval). A first implementation PR must bring the tests/checks applicable to that change; never wait until the end of development to add integration/security tests.

| Level | Activation trigger | Required gates / work |
|---|---|---|
| L0 — Repository foundation | Scaffold exists, no application code | Enable GHAS settings, dependency review PR check (reviewed SHA), protected main / PR-only, read-only Actions token, appropriate repository/script/config validation. Observe actual results before requiring named checks. CodeQL only for supported present languages; confirm first scan. No empty application test/coverage jobs. |
| L1 — First executable application component / story | Before merging first code in each frontend/backend component | L0 + approved manifests and lockfiles, reproducible install, lint/format/type checks as applicable, TDD and actual unit tests with 80% default coverage, executable BDD acceptance at selected layer, reproducible build, dependency checks and CodeQL for introduced supported languages. Add each component independently. |
| L2 — Real integrations / critical journeys | Before merging the first DB, queue, third-party API, service contract, cross-component journey or AI feature affected by these risks | Keep L0/L1; add relevant integration using Testcontainers for containerisable dependencies, contract tests for interfaces, critical E2E flows and offline AI evaluations where applicable; test failure/timeout/auth/data boundaries. Add risk-based k6 smoke and complementary image/IaC checks when applicable. Do not defer a relevant integration until later levels. |
| L3 — Deployable release | Before first pre-prod deployment and promotion to production | All applicable prior gates + verified immutable artifact, artifact/image/IaC scan as applicable, separate CD on trusted refs with AWS OIDC least privilege, protected environment and human approval, real pre-prod smoke/integration/critical E2E, k6 agreed thresholds, applicable live AI safety/quality evaluation, rollback and monitoring verification. No deployment credentials on untrusted PRs. |

Implementation: treat the inactive comprehensive ci.yml.template as a menu/master reference, not a file to blindly activate. Maintain actual workflow YAML under .github/workflows via reviewed setup/feature PRs. Start with a small real L0 workflow; add jobs at the first trigger, validate locked dependencies and real test commands locally, run the PR, then have an authorised human update branch rulesets to require the observed, unique check names. Use a stable mandatory aggregate gate if needed, explicitly validate expected component/job applicability and fail on missing, cancelled, unexpectedly skipped or failed required results; do not rely on skipped jobs being a blocking check. Avoid path filters on an entire required workflow that could leave checks pending. Never use dummy green tests, empty coverage or continue-on-error as substitutes. For new gates, verify a deliberately failing safe PR is blocked and then resolve it before merge. Keep existing gates active; no bypass or weakening to pass.

Record current level per component, next trigger, required checks, applicability rationale, owner, evidence and ruleset status in docs/testing/TESTING-STRATEGY.md (CI gate register). A genuinely not-yet-applicable gate is not a pass or a temporary waiver. Reassess at each RFC/solution design and story readiness; agent flags a new trigger and includes the required gate in the story or prerequisite setup PR. See TOOL-SUPPORT.md section 7 for administration and SECURITY-PRACTICE.md for security thresholds.

### 2.8 Repository organisation and evidence

```text
repo/
├── AGENTS.md                         # shared agent contract
├── CLAUDE.md                         # imports shared engineering policy
├── .claude/
│   ├── agents/product-analyst.md     # optional bounded specialist
│   └── skills/                       # PRFAQ, RFC, design and spec review
├── .agents/skills/                   # same portable skills for Codex
├── frontend/
│   ├── src/                          # colocated *.test.ts where appropriate
│   └── tests/{unit,integration,acceptance}/
├── backend/
│   ├── app/                          # FastAPI application
│   └── tests/{unit,integration,acceptance}/
├── tests/
│   ├── acceptance/                   # cross-component .feature files + steps
│   ├── e2e/
│   ├── contract/
│   └── performance/                  # k6 scripts
├── .github/
│   ├── workflows/                    # CI/CD and GHAS workflow definitions
│   └── tests/                        # pipeline-specific checks if needed
├── docs/
│   ├── engineering/                  # decisions, commands, learning actions
│   │   ├── AGENT-WORKFLOW.md          # diagram and handoff format
│   │   ├── LESSONS-LEARNED.md        # actionable, sanitised prevention notes
│   │   └── handoffs/                  # sanitised durable handoffs only
│   ├── product/                      # PRFAQ, glossary/domain model, Jira story template, staging backlog
│   ├── architecture/rfcs/             # human-authored RFCs, including decisions
│   ├── data/                          # living ERD and lightweight dictionary
│   └── testing/
│       ├── TESTING-STRATEGY.md
│       ├── TEST-PLAN.md
│       ├── TRACEABILITY.md
│       └── results/                  # reviewed result summaries and CI links
└── scripts/
```

Place actual tests, fixtures, Gherkin feature files and step definitions in owning components; use root tests/ for genuine cross-component tests. Select one placement for a case, not duplicate copies. Commit testing strategy, plans, traceability (Jira key, scenario/test path, PR and result reference), significant baseline/release result summaries, approved exceptions and risks. Preserve raw JUnit XML, coverage reports, logs and k6 output as access-controlled CI artifacts with agreed retention, linked from summaries under docs/testing/results/. Do not commit raw generated reports by default, or secrets/customer data. CI artifacts may expire; retain required evidence in approved durable storage according to policy. Summaries identify commit SHA, run ID/link, environment, suites, pass/fail/skipped counts, coverage/thresholds, exceptions and review.

### 2.9 Testing pyramid and test catalogue — purpose first

```text
                  /\
                 /  \
                / E2E\          Few critical user journeys
               /------\
              /        \
             /Integration\      Real component boundaries
            / + contracts \
           /--------------\
          /                \
         /    Unit tests    \    Many fast, isolated checks
        /____________________\
```

The triangle represents relative volume/feedback speed, not a mandatory ratio. Acceptance/BDD expresses the required behaviour and can be executed at unit, API/integration or E2E level as appropriate. Security, performance, property-based and mutation testing complement the pyramid; they are not necessarily separate tiers. Use the lowest appropriate test layer and avoid duplicating every scenario at every layer.

| Type | Purpose — defect/risk it catches | When / where | Preferred tooling or method |
|---|---|---|---|
| Unit | Correct isolated business function, state transition, validation, arithmetic, limits; catch logic regressions quickly | TDD locally while coding; before push and required PR CI | Vitest + built-in mocks or pytest + unittest.mock/monkeypatch |
| Integration | Real interfaces between components, e.g. SQL, schema/migration, constraint, transaction rollback, serialisation, queue behaviour | Local during implementation and before push; repeat in PR CI with isolated dependencies; selected real-cloud checks pre-prod | Vitest/pytest + Testcontainers (standard for containerisable dependencies); authorised sandbox for cloud-only/external services |
| API | Validate HTTP/service interface: status, schema, auth, errors, idempotency and side effects; may be integration or E2E rather than independent tier | Local and PR CI against isolated API; selected deployed API checks pre-prod | Playwright API requests or pytest/appropriate HTTP client; Gherkin where business outcome warrants it |
| BDD acceptance | Demonstrate agreed business behaviour and trace user story acceptance; catch requirement misunderstandings | Define at refinement/DoR, execute applicable scenario at chosen layer in local/CI; critical deployed acceptance pre-prod | Gherkin + Cucumber.js or pytest-bdd; link Jira scenario to actual test |
| E2E | Verify critical complete user journeys across actual UI, API and persistence; catch wiring/configuration defects | Selected local/CI journeys; smoke and critical regression of actual deployed pre-prod | Playwright |
| Contract | Verify consumer and provider compatibility without exercising all systems end-to-end; catch breaking interface/schema changes | PR CI for affected service; provider verification before deployment | Pact when separate services justify it |
| Property-based | Check invariants across generated inputs, e.g. monetary limits/rounding and balance conservation; catch unusual combinations | Local/PR CI for material domain rules; seed/reproduce failures | fast-check / Hypothesis |
| Mutation | Check assertion effectiveness by detecting deliberately introduced small code mutations; reveal misleading coverage | Scheduled/risk-based CI; targeted critical code, not necessarily every PR | Stryker / mutmut, conditional by ecosystem |
| Performance | Confirm latency, error rate, throughput and capacity/stability against approved objectives | Small local/CI smoke tests; representative load, stress/soak in authorised AWS pre-prod if suitable | Grafana k6; agreed workload and thresholds |
| Security | Find vulnerable code, credentials, dependencies, unsafe configuration and runtime security weaknesses | Local approved scanner, PR CI/GHAS, recurring scans; authorised deployed DAST and control checks pre-prod | CodeQL, secret scanning/push protection, Dependabot/dependency review, reviewed complementary tools, OWASP ZAP when approved |

All test suites use synthetic fixtures, deterministic assertions as appropriate, traceability to requirement/risk, and evidence. Test selection remains risk-based; no new tooling is automatically installed.

### 2.10 Test environments and progression (local → CI → AWS pre-prod)

```mermaid
flowchart TD
    A[Local Mac: feature branch and TDD] --> B[Unit tests: isolated logic]
    B --> C[Integration tests: Testcontainers]
    C --> D[PR: GitHub Actions clean Linux runner]
    D --> E[Repeat unit, integration, BDD and quality/security gates]
    E --> F{Required checks and human merge decision}
    F -->|Fail| A
    F -->|Pass| G[Merge and verify exact release revision]
    G --> H[Build immutable release artifact and scan]
    H --> I[Deploy artifact to AWS pre-prod]
    I --> J[Smoke, API, deployed acceptance, E2E, migrations, cloud/security and performance checks]
    J --> K{Release evidence and human approval}
    K -->|Fail| L[Stop release: investigate, fix and repeat gates]
    K -->|Pass| M[Promote same artifact to production]
    M --> N[Post-deploy smoke and monitoring; rollback or recover if needed]
```

| Stage | Application and dependencies | Tests and outcome |
|---|---|---|
| Local dev | Same working tree; unit suite uses doubles; integration suite starts real disposable dependencies via Testcontainers | Fast RED/GREEN, local unit/BDD and integration tests; no remote deployment required |
| PR CI (GitHub Actions) | Clean container-capable Linux runner checks out exact candidate revision and installs locked dependencies; integration suite starts its own Testcontainers dependencies | Independently repeat unit, coverage, integration, applicable BDD/API/E2E, lint/build and GHAS; collect test evidence; failure blocks merge |
| Release build | Verified exact revision after merge (or approved tested immutable candidate); repeat applicable gates for changed revision, build once, record commit and artifact digest, scan/attest as applicable | Identify precisely what will deploy; no rebuild per environment |
| AWS pre-prod / staging | Deploy that immutable artifact to an isolated, production-like AWS environment, e.g. app service + separate Amazon RDS PostgreSQL | Validate actual deployment, dependency configuration, DB migrations and permissions, TLS/networking, secrets delivery, critical API/BDD/E2E journeys, authorised load and security checks, observability and rollback/recovery |
| Production | Same verified artifact, separate environment/credentials/data; human-controlled promotion | Limited safe smoke/health and monitoring checks; never run destructive suites or unapproved load against production |

**Local Testcontainers standard:** configure dedicated integration test scripts/projects (e.g. `test:unit`, `test:integration` or pytest suite paths). The test harness creates an approved pinned PostgreSQL image, waits for readiness, obtains its actual dynamic connection URI, applies repository migrations, seeds synthetic data, exercises real queries/API and assertions, resets data between tests, closes connections and tears down containers even on failure. Keep unit tests independent of Docker. Match target PostgreSQL version/extensions as closely as practical; test portability between macOS and CI. Explicitly provide a test configuration and reject accidental connections to live databases. Review/pin container images, libraries and runtime; no shared credentials/customer data. Never mount sensitive host paths or give untrusted code broad host access. Testcontainers manages dependency lifecycle, not security isolation.

**GitHub CI:** prefer reuse of exactly the same integration test code and harness rather than maintaining a separate GitHub-specific PostgreSQL setup. GitHub Actions can alternatively provision job-scoped service containers when necessary (document exception, e.g. unsupported runner or specific architecture). Do not start both Testcontainers PostgreSQL and a GitHub PostgreSQL service for the same suite unnecessarily. A GitHub Actions environment is a deployment control concept, not itself a persistent application/database host. Use a conventional container-capable GitHub-hosted Linux runner for CI; verify runtime compatibility and pin intended image/build inputs. PR checks do not need AWS credentials.

**AWS pre-prod:** Testcontainers does not substitute for checking actual RDS (engine parameters, extensions, TLS, connectivity, IAM/network restrictions, migrations, transactions, backups/recovery) or other real cloud services. Reuse applicable API/BDD/E2E checks with a pre-prod base URL and isolated test tenants/accounts; run environment-specific checks for actual AWS configuration. Do not point the disposable-container test harness, database reset/cleanup, destructive migration tests, or unit tests at production or shared pre-prod data. Provision/reset segregated synthetic test fixtures with approved controls. Exercise rollback/recovery on an isolated target and plan forward-compatible migrations where relevant.

- GitHub Actions orchestrates deployment, tests, evidence and approval; use an appropriately authorised in-network test task/runner if private AWS endpoints cannot be reached. Do not expose RDS publicly to make tests work. Prefer an isolated AWS account/VPC and least-privilege test/deployment identities; separate pre-prod and production credentials.
- For public repositories, trusted deployment workflows only from approved protected refs/environments; OIDC-scoped short-lived AWS role credentials rather than long-lived keys, no privileged AWS access from untrusted fork PRs. Enforce actual environment/role restrictions and redact public logs/artifacts.
- Smoke first, then critical deployed acceptance/API/E2E and configuration/security checks. Run representative performance, DAST and resilience tests on approved isolated workloads/targets only. Record release SHA/digest, migration version, environment, actual test/scan results and any residual risk. A failed required validation halts promotion; remediate and retest.

Exact AWS architecture, database migration tooling, container runtime, test paths, branch/critical coverage thresholds, performance budgets and deployment approval implementation are still to be designed. This baseline does not provision cloud resources or configure workflows.

### 2.10.1 Automated AI accuracy and safety evaluations
Agreed for applications with AI behaviour. Keep synthetic/approved versioned datasets and gold labels (with human-reviewed expected values and evidence spans) under tests/ai/ or owning backend/tests/ai/. Separate training/prompt examples from held-out eval; cover typical, rare, ambiguous, missing/conflicting fields, adversarial documents and data/authorisation boundaries. Version dataset, prompt/template, model/provider and configuration; never embed credentials or live contracts. Use pytest and deterministic evaluator scripts: per-field exact/normalised match, precision/recall/F1 for clause classification, evidence correctness, abstention/false-confidence and false-negative rates for critical risks; measure cost/latency and compare baseline. Thresholds and critical no-fail safety cases agreed per application by product/security; no universal accuracy number. Use mocked outputs for fast unit/schema/validation checks; offline benchmark on PRs, trusted approved live reproducible sampled model evaluation for AI-affecting changes and representative pre-prod runs (budget, quotas, synthetic data, no untrusted PR credentials). Report numerator/denominator, subgroup failures, model/dataset version and uncertainty; fail required thresholds, missing results or regressions; human validates ambiguous/legal findings. Investigate, improve prompt/code/data, rerun and update regression set without changing labels to manufacture pass. Production: safe monitoring of sampled authorised human-validated outcomes, drift, escalation and cost, never destructive evaluations.

| Test environment | Required baseline and purpose |
|---|---|
| Mac | Targeted lint/format/type, unit TDD, offline AI regression, applicable real integration via Testcontainers; full local fast tests before PR. |
| GitHub PR CI | Clean runner: lint/format/type, unit coverage >=80% default, BDD, Testcontainers integration, selected contract/E2E/build, GHAS/dependency checks; applicable offline AI evaluation. Trusted live eval on relevant AI changes, never grant untrusted PR secrets. |
| AWS pre-prod | Same release digest, real cloud dependencies, identity/network/config/migrations, critical BDD/API/E2E, representative live AI evaluation, risk-based k6/DAST/recovery/UAT. |
| AWS production | Non-destructive smoke/health, observability, alerts and authorised sampled AI outcome feedback; no destructive suites or unapproved load. |

Failure response: agent reads exact failing run/alert, diagnoses, fixes on same PR branch with test evidence, reruns targeted local checks then pushes and waits for fresh required checks. Missing evidence or unfixed blocking GHAS finding prevents merge/promotion. Never suppress findings, weaken checks or blindly retry. Contain and rotate exposed secrets first. Escalate unresolved risks to authorised human; exceptions scoped, approved, expiring and permitted by policy.

### 2.11 Next testing learning sequence

1. Integration testing with Testcontainers (PostgreSQL example; migrations, isolation and cleanup).
2. E2E testing with Playwright.
3. API testing.
4. Contract testing with Pact.
5. Property-based testing.
6. Mutation testing.
7. Test evidence, reporting and CI gates.
8. Build the native Claude QA Engineer subagent based on agreed test responsibilities.

## 3. Preferred tool catalogue

| Capability | Preferred choice | Status / conditions |
|---|---|---|
| TS/JS unit tests & coverage | Vitest, @vitest/coverage-v8 | Preferred when using TS/JS |
| Python unit tests & coverage | pytest, pytest-cov | Preferred when using Python |
| Executable BDD | Gherkin + Cucumber.js or pytest-bdd | Agreed Gherkin; runner by layer |
| Mocking | Vitest built-ins; unittest.mock, pytest monkeypatch, pytest-mock | Preferred by ecosystem |
| Linting & formatting | ESLint; Ruff; Prettier | Agreed baseline: language-appropriate tooling |
| UI component tests | Testing Library | Evaluate if UI |
| Browser E2E | Playwright | Preferred if UI |
| Integration dependencies | Testcontainers | Agreed local standard; prefer same in GitHub CI; approved container runtime/image required |
| Property-based tests | Hypothesis (Python); fast-check (TS, evaluate) | Agreed for applicable Python invariants; reviewed versions |
| Mutation tests | Stryker / mutmut | Evaluate for assurance |
| Service contracts | Pact | Evaluate if service architecture |
| Performance | Grafana k6 OSS | Agreed |
| CI/CD | GitHub Actions | Agreed |
| Security | GHAS (CodeQL, secret scanning/push protection, dependency review as entitled); Dependabot | Agreed platform; verify entitlements/configuration |
| Dynamic security | OWASP ZAP | Evaluate, authorised targets only |
| Local hooks | pre-commit | Evaluate |
| Requirements and traceability | Jira + GitHub + VS Code | Agreed |
| Agent coordination | Codex-first; portable product skills for Claude/Codex; optional bounded subagents; Git worktrees; Markdown handoffs | Agreed |
| IDE | VS Code | Agreed |
| Local runtime | Native macOS + approved Docker-compatible runtime | Preferred; select runtime and review licensing |
| Local secrets | macOS Keychain; GitHub environment/repository secrets as needed | Preferred; least privilege |
| Local secret scanning | Gitleaks CLI | Preferred subject to approval; security-patch-only upstream, review maintenance/alternatives |
| Container / IaC scanning | Trivy | Conditional candidate; supply-chain advisory/provenance review required before adoption |
| SBOM / image CVEs | Syft + Grype | Evaluate when building containers; reviewed pinned builds |
| Infrastructure as code | OpenTofu | Preferred when infrastructure exists |
| Observability | OpenTelemetry + Sentry; Grafana/Prometheus/Loki/Tempo as justified | Preferred staged adoption; public data only |
| Additional SAST / IaC | Semgrep / Checkov | Evaluate only for identified coverage gaps |
| Agent integrations | Native Git/GitHub CLI + official Jira/Slack MCP; native GitHub for Atlassian | Preferred; scoped authorisation required |
| Communication | Slack (active-agent progress, questions and notifications); Jira/GitHub durable records | Agreed initial rollout; Slack-triggered execution deferred |
| Additional agent orchestration | None | Deferred; native Codex first; Claude optional |

## 3.1 Public-repository security decisions and practical baseline

- **Agreed:** use public repository GitHub security capabilities: CodeQL default setup for supported languages, secret scanning and repository push protection, dependency graph, Dependabot alerts/security updates, and dependency review on PRs. Verify each setting and actual scan/check on the repository; public does not mean automatically enabled. Paid private-repo products are not required for this learning baseline.
- **Preferred:** local Gitleaks scan as a defence-in-depth safety net; mandatory CI scanner if approved. Upstream now limits future releases to security patches; reassess maintenance and suitability periodically.
- **Conditional:** Trivy for filesystem, container and IaC coverage only after security/provenance review. Aqua disclosed a 2026 supply-chain compromise including its Actions and binaries; verify safe versions/checksums/provenance, do not use mutable tags or unreviewed installers. Consider approved Syft/Grype for image/SBOM needs and a separate IaC scanner if required. Do not run an extra scanner merely to duplicate GHAS.
- **Evaluate later:** Syft (SBOM), Grype (SBOM/image CVEs), OWASP ZAP (authorised isolated staging only), Semgrep/Checkov (only if coverage gaps justify them).
- Proposed enforcement: block secrets immediately, newly introduced high/critical vulnerabilities and high/critical CodeQL findings; log other findings and triage with Jira. Human alone approves documented time-bound exceptions; guard changes and alert dismissals. Configure actual thresholds/rulesets rather than assume a successful scan is a clean scan.
- Public repo: no employer code, private Jira details, credentials, customer or production data, or sensitive security evidence in PRs, handoffs, logs, artifacts or issue titles. Review fork-PR Actions permissions and never run untrusted PR code with secrets or elevated token scopes.
- See SECURITY-PRACTICE.md for the installation/CI/gate learning plan; actual adoption and verified executions remain open.

### Public GitHub security configuration checklist (per repository)

Track implementation status with this checklist; do not mark completed until actual settings and a relevant workflow run are verified.

- [ ] Enable/verify dependency graph.
- [ ] Enable/verify Dependabot alerts and security updates.
- [ ] Enable/verify secret scanning.
- [ ] Enable/verify repository push protection (check user push protection too).
- [ ] Configure CodeQL default setup for supported languages; confirm a scan and results.
- [ ] Configure dependency review on pull requests; reviewed pinned action and agreed severity policy.
- [ ] Configure main branch ruleset: require pull requests and protect against unauthorised direct/force pushes.
- [ ] Require relevant CI status checks and code scanning results/merge protection; check severities and applicable secret protection. Demonstrate failed required check blocks merge; retain human approval and no agent bypass.

Use TOOL-SUPPORT.md section 7 for step-by-step GitHub setup and SECURITY-PRACTICE.md for practical scanner adoption and verification; use section 2.7.3 to add required checks progressively. Actual configuration remains unverified; no checkbox is evidence until implemented. Record safe evidence links, status, exceptions and date; public artifacts/logs must remain sanitised.

## 3.2 GitHub and Jira integration (agreed)

Use the official GitHub for Atlassian integration, scoped to the intended learning repository/project. Jira tracks delivery; GitHub is the engineering control plane. Verify the development panel with a synthetic issue, branch, commit and PR before enabling automation. MCP is not needed merely to link them.

| Information | Authoritative system |
|---|---|
| Product vision and durable product documentation | Git |
| Approved PRFAQ/RFC requirements, glossary/domain model, ERD, data dictionary | GitHub |
| Live backlog, user stories, acceptance criteria, DoR and status | Jira (design/BDD/test references in Git) |
| Architecture decisions (in RFC) and technical specifications | Git |
| Source, branches, commits, PRs and reviews | GitHub |
| Executable Gherkin, tests, CI/coverage, security findings and release evidence | GitHub (safe summary/reference in Jira) |
| Delivery status, dependencies, completion/checkpoint comments and remediation backlog | Jira |
| Agent discussions and notifications | Slack (communication only, durable decisions/evidence in Jira/GitHub) |
| Operational runbooks, release notes and curated evidence | Git |
| Operational telemetry | Approved observability system; link safe summaries only |

**Jira conventions** (examples; use Jira-assigned project-key/number, not invented keys):
- Epic: PROJ-100 (issue type Epic); Story: PROJ-101; Bug: PROJ-102; Security issue: SEC-101 if a SEC project exists, otherwise PROJ-103 with security label/type.
- Branch: feature/PROJ-101-short-description; bugfix/PROJ-102-short-description; security/SEC-101-short-description.
- Commit: PROJ-101: Implement validation. PR title: PROJ-101 Implement validation. Tag feature/scenario with @PROJ-101; link Jira story, PR and CI result.
- Workflow: Backlog → Refinement → Ready for Development (DoR) → In Progress → Code Review → QA / Validation → Ready for Release → Done (DoD/release completed as applicable).
- Security ticket: severity, component, identifier if available, exploitability, remediation owner/date, verification and closure approval; never include actual secrets or exploit-sensitive details in public artifacts.
- Product Agent decomposes approved human-authored requirements, drafts BDD and completes DoR on the Jira issue; human approves material decisions, backlog batches and Jira writes. Adopt automatic status transitions later only after testing and approval; no automatic risk acceptance or release.

### 3.2.1 Jira project creation and backlog publication through an approved connection
1. One-time setup: connect GitHub for Atlassian for branch/commit/PR links; separately authenticate Claude/Codex/approved chat client via Atlassian MCP or Jira API for agent issue operations, scoped to intended Jira project. Test read access and a synthetic issue. Check available project/issue tools and permissions; no credentials in prompts.
2. Agent reads approved RFC and solution design, discovers project/issue types/fields and checks existing project key. If absent, propose exact site/project key/name/template/lead/permissions; create only after explicit human approval through supported admin MCP tool or authorised Jira REST API v3 project creation / admin UI. Re-read target; revoke temporary admin access. Do not assume project-create is an available MCP tool.
3. Product Agent generates stable-ID epics/stories/tasks and dependencies with requirement traceability, local plan and dry-run validation. Show proposed create/update/skip/link operations, target and SHA-256; human approves the exact batch once.
4. Use scoped MCP/REST to create parent epics, then children, then links. Reconcile unique stable IDs against Jira before each write; capture actual Jira-assigned keys immediately, validate field/priority/parent/dependency mappings; check partial/ambiguous responses before retry. Preserve divergent human edits and block on conflicts.
5. Read back actual issues and report batch summary, required coverage gaps, failures and links. Jira is live source; update only next approved elaboration batch, not duplicate live backlog. Ordinary PR failures remain on original story; separate defect/security/incident issues only per 2.7.1. Detailed steps and setup live in TOOL-SUPPORT.md and generated docs/product/JIRA-AUTOMATION.md. No live project creation or sync is claimed until integration is tested.

## 3.3 Product engineering — agreed lean standard

**Human-owned product intent; agent-assisted drafting and refinement.** Discovery evidence and assumptions belong in PRFAQ; no separate discovery stage or document. The RFC includes solution design, threat model and draft ERD before consolidated human approval. Engineering Lead and Security Engineer contribute their respective design/review; Product Agent then refines approved requirements. See 1.4 for specification quality and ambiguity rules.

| Stage | Human / agent action | Durable artefact / gate |
|---|---|---|
| Working Backwards | Human owns customer problem, evidence, intended outcomes and PR/FAQs; working-backwards skill challenges/drafts as requested | docs/product/PRFAQ.md; human decision |
| RFC including design | solution-rfc and solution-design skills support requirements, rules/invariants, architecture, interface/failure contracts, threat model and draft logical ERD; Security Engineer challenges threats; Product Agent reviews quality and extracts glossary/domain concepts | docs/architecture/rfcs/RFC-001.md; glossary/domain map; consolidated human decision on revision |
| Skeleton backlog | Product Agent drafts stable epics/stories/tasks/spikes, requirement IDs, dependencies/priorities | Validate proposed plan; approve before bulk Jira write |
| Jira reconciliation | Deterministic script/API or scoped MCP after review | Jira is live backlog; stable issue keys, no blind retries |
| Sprint 1 / subsequent sprint preparation | On approved/reconciled skeleton, Product Agent automatically sequences by value, dependencies and risk; proposes next sprint, refines selected stories, Gherkin, tests, data/interfaces, constraints and DoR | One consolidated sprint readiness and exact Jira batch approval; read back Ready stories before engineering handoff |
| Build | Developer implements approved behaviour using BDD/TDD, applicable Hypothesis and conformance checks; maintain logical ERD and populate/update data dictionary during build | Git implementation/contracts, Jira-keyed PR/tests/CI; completion comment |
 
Keep four active portable skills: working-backwards, solution-rfc, solution-design and specification-review. Install identical SKILL.md copies in .claude/skills/ and .agents/skills/. The old product-discovery skill is no longer part of the standard workflow; do not require a discovery file. One Product Agent role; no mandatory separate reviewer agent or ceremony. Human owns approval of material decisions; no automatic provider routing.

**Lean artefacts and traceability:** GitHub stores PRFAQ and RFC (including design, threat model and draft ERD; no separate ADR), plus repo glossary/domain model. During build maintain the logical ERD in docs/data/ERD.md and populate the light data dictionary as fields become defined; link the approved RFC instead of inventing a second design. Physical schema and migrations evolve in implementation. Jira is authoritative for live story-specific rules, Gherkin criteria, DoR, dependencies, approvals and work status; keep stable requirement/rule/scenario IDs and existing TRACEABILITY.md references to tests/PR/CI. No redundant scope, roadmap, standalone DoR or duplicated rule catalogue. Interface contracts are version controlled where implemented. Only public-safe synthetic content in public repos.

**Automatic progression after skeleton approval:** once the human approves the skeleton and any exact Jira sync batch has been applied/reconciled (or the approved skeleton already exists in Jira), the Product Agent immediately owns delivery sequencing and Sprint 1 preparation; no separate instruction or permission to draft is needed. Read the live backlog, source revisions, dependencies, blockers, priorities, available capacity and sprint configuration. Sequence the backlog by dependency feasibility, business value, risk and smallest useful end-to-end increment; propose Sprint 1 with a goal, ordered issue keys, rationale, scope, dependencies and explicit assumptions. Where information is missing, propose a reasonable working assumption or ask a focused question; do not invent capacity, estimates or business rules. Refine only the proposed next sprint plus necessary prerequisite/decision tasks; do not elaborate the whole backlog. Keep unresolved material issues blocked and continue unaffected preparation. For each candidate use STORY-TEMPLATE.md to draft full story details, stable REQ-/BR-/INV- and scenario IDs, Gherkin BDD (positive, negative and boundary cases), applicable test approach, data/interface/security/NFR impacts, dependency evidence and completed proposed DoR. Flag non-ready items, including why any dependency will not be satisfied before work starts. Present one consolidated sprint readiness and exact Jira update batch (target, issue keys, field changes, ordering/sprint membership/status changes where supported, decisions/exceptions and hash) for explicit human approval. Ask whether the human is happy to proceed; resolve questions and refresh the proposal when it changes. No separate approval to draft, no per-story or per-checkbox ceremony. Approval of the skeleton does not approve new rules, readiness, sprint mutation or execution. On explicit approval, the authorised main session writes only the approved changes, verifies read-back, records the decision on each issue, transitions only approved ready stories and assigns sprint membership only as approved; leave blockers visible. If Jira operations are unavailable or fail, preserve the draft and explain the specific action needed; do not claim Ready or successful sync. Then hand off the ordered Ready story keys to Engineering Lead for execution within granted authority. Do not start implementation automatically merely because the skeleton was approved. Repeat just-in-time for subsequent sprints; never bypass security, required human approvals or policy gates.

**Backlog automation (agreed 9.2):** AI drafts docs/product/backlog.yaml (JSON-compatible YAML); local deterministic validator checks shape, duplicate IDs/titles, references, dependencies, coverage of listed requirements and cycles; compare against the approved RFC revision. Dry run shows the intended target/project and create/update/skip/links; human reviews scope, priorities and proposed exact batch/hash before any writes. Use approved Jira API v3 or scoped MCP, stable external IDs, idempotent read-before-write reconciliation, parents before children, dependency links after creation, returned Jira keys and partial-failure record. Never blindly retry ambiguous timeouts or silently overwrite live Jira; query and resume by stable ID. No delete, status transition or approved-criteria change without authorisation. Do not require separate approval to draft Sprint 1; the consolidated sprint-readiness approval includes the exact Jira elaboration/update batch. Jira issue acceptance criteria and readiness remain live there. The staging plan is temporary; retain a minimal mapping/evidence and archive/remove superseded plans. No token/secret in repository or agent input. Full scaffold includes local validator and sync protocol; supported MCP/REST operations are specified in TOOL-SUPPORT.md, but live authentication and tenant-specific execution remain unverified. Verify actual Jira Free project hierarchy, issue types and permissions; use standard Epic/Story/Task/Bug with spike/enabler labels, not paid hierarchy/customisation.

**Bootstrap profiles:** full bootstrap includes agreed engineering and product artefacts, both skill paths, story template, glossary/domain model, expected living ERD/dictionary templates, local Jira plan validator, existing test/CI/security scaffolding. Prototype bootstrap is a separate minimal repo (brief, source, tests, README and ignore files) importing the same AGENTS.md and shared standards with an explicit Prototype profile; no mandatory PRFAQ/RFC/Jira/ERD or cloud infrastructure. Public synthetic data and secret handling, relevant unit tests, human approval, no autonomous deployment remain mandatory. Promote a prototype to full only by explicit human decision and completing the full workflow/gates; adding the scaffold does not establish compliance. Both scripts preserve existing files, operate locally, and do not install dependencies, configure GitHub or create remotes. The product-skills installer can add the reviewed artefacts/skills to an existing repository without overwriting.


### 3.3.1 Product and design document transfer to GitHub (two supported routes)
The human may author/review in ChatGPT, Claude or a repository-based agent. Use the four standalone Markdown skills as uploaded reference/custom skill input where the client supports it; repository bootstraps install identical copies for Claude Code and Codex. Record approval and revisions in Git. Approved locations: docs/product/PRFAQ.md, docs/architecture/rfcs/RFC-*.md (includes design, threat model and draft ERD), docs/product/GLOSSARY.md and DOMAIN-MODEL.md. Living ERD/dictionary during build.
- Option A — directly in AI interface: if the approved GitHub connector/MCP exposes branch, file write and PR capabilities, confirm repository, branch/base SHA, paths and scope. Create an isolated docs branch from current main, write exact approved Markdown, read back and open a draft PR. Human reviews diff and approves; no direct main write or agent merge. If connection is read-only or unavailable, use Option B.
- Option B — export/download Markdown, copy into those paths on local docs branch or worktree from fetched origin/main, review diffs, stage only intended files, commit, push and open a PR using Git/GitHub CLI. After merge fetch and fast-forward clean local main. Recommended initial default.
Both routes obey approval/security rules and public repository synthetic-data restrictions. Connector capabilities vary; no access is presumed. TOOL-SUPPORT.md gives operational setup.

### 3.4 Operating and tooling model
See ENGINEERING-OPERATING-MODEL.md for stages, responsibilities and sources of truth; TOOL-SUPPORT.md for Mac, GitHub, Jira, Slack, MCP, upload/PR and export setup. RFC contains success measures and requirement priority/MVP; Jira owns detailed delivery ordering and acceptance. Solution design, threat model and draft ERD are part of RFC approval; approved architecture rationale remains in RFC, material divergence requires approved change. Engineering Lead = Technical Lead/architect, and Security Engineer = specialist with standards/threat modelling contract. Role specs installed by full bootstrap. Standard commands in COMMANDS.md. Bootstrap creates local templates, including dependency setup and CI template; it does not silently install unreviewed packages or enable a dummy CI. Reviewed exact versions and lockfiles, actual test scripts and pinned action SHA values are required before activating. Use official GitHub-Jira integration for links; scoped Atlassian MCP/REST for issue CRUD; project creation via supported admin MCP tool or REST/UI after explicit target approval. Jira project/batch provisioning remains to be live validated. Export standards repository via Git/gh (TOOL-SUPPORT.md); application repo imports approved snapshot. Agent PR approval is a learning action only, not yet authority for regulated releases.

#### 3.4.0 Workstation and connection sequence (before project bootstrap)
Follow TOOL-SUPPORT.md section 1 and COMMANDS.md section 0. Verify official Codex extension, install/verify standalone CLI from the Mac VS Code terminal and authenticate. Connect GitHub through Git/gh, then Jira through official Atlassian OAuth MCP, then Slack via approved app/OAuth MCP. Verify each connection with a synthetic read-only exercise before one explicitly approved test write. Configure native Jira/GitHub links separately. Claude extension/CLI and MCP are optional and independently authorized; no duplicate provider connections or parallel writers. ChatGPT connectors are independent. Install approved versions only. Slack is a communication layer, not a local task launcher or approval authority. The scaffolder imports standards without installing software or authenticating accounts.
 
### 3.4.1 Git synchronisation and worktree standard
Every full development story has its own Jira-keyed branch/worktree based on latest fetched origin/main (or documented approved base); even for one agent, use assigned isolated working directory, one writer and explicit path ownership. Check clean status and worktree list before start; fetch --prune, create a new worktree with git worktree add -b, or reuse the same approved clean branch after verifying its base, owner and PR. Launch Claude/Codex in the assigned directory; confirm branch, working tree and issue before editing. Reconcile conflicts/diverged branches intentionally, never force-reset or overwrite uncommitted work. Worktrees share Git state, not a security sandbox.
After GitHub PR merge local main is not automatically updated: from the original clean main checkout, git fetch --prune origin, git switch main (only if not checked out elsewhere), git pull --ff-only origin main, verify status/HEAD. New work uses fetched origin/main, not a stale main. Remove finished clean worktree only after confirming remote merge and no unpushed/uncommitted changes; preserve/retain required local agent logs first. Use git worktree remove and git branch -d only where Git confirms safe deletion (squash merge may need manual review, not forced deletion). COMMANDS.md has the exact daily start/finish commands. Human/authorised pipeline approves merges; agents do not bypass branch protection.

## 4. Guardrails and decisions still open

- Use reviewed dependency sources, lockfiles and reproducible installs; review licenses, versions, advisories and maintenance before adoption. Pin GitHub Actions to verified full commit SHAs and use least privilege. Verify public-repository security feature availability and enablement; reconsider pricing only if moving to private repositories.
- Never send customer data, credentials, restricted source or sensitive production information to unapproved model providers or MCP servers. Use synthetic fixtures and approved environments. No production access by default.
- Apply language/framework and package-manager defaults in CODING-STANDARDS.md; confirm project-specific AWS architecture, additional branch/critical coverage thresholds (80% general baseline agreed), lint rules, approved container runtime, test evidence retention, performance budgets and release approvals in subsequent decisions.
- Official Jira/GitHub integration and scoped Codex/Claude Jira and Slack MCP workflow are learning/integration actions, not configured yet. See LEARNING-ACTIONS.md.
- Product workflow is agreed in 3.3; architecture, security, release, observability and operations standards continue to evolve. See ENGINEERING-OPERATING-MODEL.md and TOOL-SUPPORT.md.

## 5. References

- https://vitest.dev/
- https://docs.pytest.org/
- https://cucumber.io/docs/
- https://pytest-bdd.readthedocs.io/
- https://grafana.com/docs/k6/latest/using-k6/thresholds/
- https://docs.astral.sh/ruff/
- https://eslint.org/docs/latest/use/getting-started
- https://playwright.dev/
- https://docs.github.com/en/code-security
- https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets

- https://code.claude.com/docs/en/sub-agents
- https://code.claude.com/docs/en/memory
- https://support.atlassian.com/jira-cloud-administration/docs/use-the-github-for-jira-app/
- https://docs.github.com/en/code-security/concepts/supply-chain-security/dependency-review
- https://github.com/gitleaks/gitleaks
- https://github.com/aquasecurity/trivy/security/advisories/GHSA-69fq-xp46-6x23

- https://node.testcontainers.org/modules/postgresql/
- https://testcontainers-python.readthedocs.io/en/latest/
- https://docs.github.com/en/actions/tutorials/use-containerized-services/create-postgresql-service-containers
- https://docs.aws.amazon.com/wellarchitected/latest/devops-guidance/qa.tem.1-establish-dedicated-testing-environments.html
- https://docs.aws.amazon.com/wellarchitected/latest/framework/rel08-bp02.html
- https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-in-aws

## Changelog

- 0.6: Human-led discovery, PRFAQ and RFC; lean Product Agent, portable Claude/Codex product skills, Jira-approved staged automation, Jira-only DoR, living ERD and light dictionary, full/prototype bootstrap. Removed mandatory separate ADR, scope and roadmap documents; retained testing/security gates.

- 0.5: Linked new coding standards and recorded agreed application languages, storage options, distributed-ready architecture, coding principles, dependency lifecycle and secrets baseline. Existing decisions retained; no implementation or deployment performed.

- 0.4: Added public GHAS setup checklist, testing pyramid and purpose/when/tooling catalogue, Testcontainers as local integration standard, environment progression (local/CI/AWS pre-prod), agreed quality gates and next learning sequence. No actual settings, software installs or deployments performed.
- 0.3: Agreed five architecture choices (Claude-only), native specialists/worktrees/handoffs, public-repo GHAS baseline, preferred stack extension, Jira/GitHub authority and conventions. Existing testing decisions retained.
- 0.2: Consolidated testing decisions, mocking, code coverage, linting, k6, BDD/TDD red/green criteria, test organisation, CI gates. Moved package commands and installation examples from 0.1 into COMMANDS.md; added agent template and learning backlog as companion files.
- 0.1: Initial testing catalogue, installation examples, BDD/TDD lifecycle and CI quality gates.

- v0.8 (2026-12-23): standalone skills, solution design skill, direct versioned standards import for each profile, all-agent security, document transfer and Jira provisioning standard, failed-gate triage, Git worktree lifecycle.

- v0.8 evidence amendment (2026-12-23): require GitHub test/remediation logs and notes, durable summaries, actionable repo lessons, regression controls, reviewed central standards updates and future-task lesson consultation.

- v0.9 (2026-12-23): Codex-first local tooling, explicit Mac/IDE/CLI setup and GitHub/Jira/Slack connection runbook; Claude optional, scoped MCP, agent memory/ontology learning. Not live configured.

- v0.10 (2026-12-25): SDD, sufficient progressive context loading, provider-independent memory, Jira completion checkpoints, lightweight repo glossary/domain model, Gherkin/Hypothesis and proportional conformance; PRFAQ covers discovery and RFC includes design/threat model/draft ERD.

- Sprint-readiness overlay v1.3 (2026-12-26): automatic post-skeleton sequencing, bounded sprint story/BDD/DoR refinement and consolidated approval of exact Jira updates, with proactive approval handling. Other standards remain at their adopted baseline.

## Jira story records and continuous learning

For Full projects, the Product Agent maintains the live Jira description: story/business value, scope/requirements, RFC and ontology traceability, rules/invariants, acceptance criteria and tagged Gherkin BDD, dependencies/risks, and a visible Definition of Ready (DoR) checklist. Record the actual readiness outcome and approval, not just a proposed checklist; reconcile resolved dependencies before Ready. No separate Jira Definition of Done (DoD) section or custom fields. Existing engineering completion gates remain mandatory.

Executing agents use Jira comments for chronological progress, blockers, approvals and handoffs. At completion the authorised Development Agent must post a consolidated factual implementation comment: what was actually built, significant technical changes, decisions/deviations, outstanding issues/technical debt, PR/commit/CI links, and observed TDD RED/GREEN and applicable test evidence (or explicitly unverified/not applicable with reason). QA/security contribute applicable validation and findings; Engineering Lead verifies required gates and records closure confirmation before authorised Done transition. Read back comments, avoid duplicates and report pending writes when access is unavailable. Never reconstruct historical approvals or test evidence as fact.

Record significant lasting project engineering decisions continuously in docs/engineering/ENGINEERING-DECISIONS.md (one running register, no individual ADRs); include date, role, decision, rationale, impact, approval status and relevant Jira/PR references. Routine details stay in Jira/PR; material scope, architecture, security, cost or business changes require human approval and approved RFC/spec updates where applicable. Update relevant glossary/domain model, data dictionary and LESSONS-LEARNED.md as warranted, without duplicating evidence or storing sensitive information.

Sprint review/closure and engineering retrospective are optional, lightweight, on request; no mandatory report, new agent or additional gate. Continuous story verification, decisions, learning and approved next-sprint preparation remain required.

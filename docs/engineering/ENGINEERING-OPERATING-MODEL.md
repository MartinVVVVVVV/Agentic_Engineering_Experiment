# Engineering Operating Model
Agreed direction, 2026-12-23 — solo macOS developer, enterprise-style financial services learning.
Authority: ENGINEERING-STACK.md; implementation contract: AGENTS.md. Example is synthetic, not an approved application design.

## The recurring workflow
| Stage | Authorised human | Primary agent / automation | Evidence and location |
|---|---|---|---|
| Press release | Author and approve intended outcomes | working-backwards skill reviews PR/FAQ | docs/product/PRFAQ.md |
| RFC including design | Approve consolidated requirements, rules/invariants, architecture, solution design, threat model and draft ERD | Lead uses solution-rfc and solution-design; Security reviews threats; Product Agent uses specification-review and extracts glossary/domain model | Approved RFC revision, project glossary/domain model |
| Backlog | Approve exact target/project and batch | Product role drafts, validates and reconciles epics/stories/dependencies to Jira with MCP/API | staging backlog.yaml; live Jira keys, DoR, BDD |
| Build | Select Ready story, e.g. “Implement CM-21” | Lead establishes context floor and clean worktree; Gherkin/TDD, applicable Hypothesis, maintain ERD/dictionary and domain terms | Jira-keyed branch, tests, safe local agent record |
| Review | Review product behaviour / material risks | Focused reviewer inspects diff; Actions checks code, tests, GHAS; remediate failures | PR, CI run, findings |
| Release | Approve merge and production promotion per policy | Build once, scan, deploy digest to AWS pre-prod, smoke/E2E/security/performance as applicable | Build and deployment record |
| Operate | Prioritise fixes; authorise incidents/releases | Monitoring, alerts, safe diagnosis, regression PR | CloudWatch/OpenTelemetry where adopted; Jira incident |

The RFC is the consolidated decision contract (why/what/how, design, threat model and draft logical ERD). It contains success criteria/baselines/targets, requirement IDs and priority/MVP boundaries. Solution design is the Technical Lead’s contribution within the RFC; do not duplicate decisions, diagrams, ERDs or story text. Material design divergence goes back to the RFC/human. Jira owns delivery order and refined acceptance criteria.

## Contract management illustration
First slice: upload synthetic contract → extract parties/date/amount → compare one clause against approved policy → display evidence and unknown/uncertain values for human review. No automatic legal approval. PostgreSQL relational model, S3 documents, FastAPI and TypeScript UI; asynchronous worker/SQS only if design justifies it; governed model service. These are example choices, not global requirements. Secure uploads, isolation, document prompt injection, field-level provenance, immutable audit events, human override and evaluation dataset are design concerns.

## Orchestration: enough, but not a platform
Orchestration is sequencing, scopes, handoffs, concurrency, retries, evidence and approvals. We use native Codex capabilities initially (Claude Code optional) plus Git/Jira/CI; the Lead is the coordinator. One session by default; invoke a bounded specialist for risk/complexity. One writer per worktree. No custom queue, scheduler, agent memory DB, provider router or autonomous supervisor initially. Evaluate explicit orchestration only when repeated handoffs/concurrent tasks cause measured failures, context cost or coordination overhead that these controls cannot handle. Prefer deterministic scripts/CI over model calls for repeatable tasks. Runtime product AI workflow is separate from engineering orchestration.

## Sources of truth and release boundary
Engineering standards are maintained once in a standards repo and imported at an approved tag/commit; application-specific files live in the application repo. Jira is live backlog, not a second copy in Git. PR and Actions hold change/test evidence. Local per-worktree task logs are not security audit trails. Production monitoring belongs in approved telemetry. GitHub rulesets/IAM/environment permissions enforce gates, not agent prompts. Private FS use needs entitled GHAS capabilities, organisation policies, authorised tools and independent approvals where required. Public learning is synthetic only. Agent PR approval is a learning experiment, not approved as production segregation of duties.

## Setup and recurring failures
First complete TOOL-SUPPORT.md section 1 (Codex extension + CLI, GitHub CLI, Atlassian MCP, Slack MCP; Claude separately when selected). Slack carries progress/questions, not authoritative approval or automatic local execution. Each new repo imports the reviewed standards snapshot, shared AGENTS.md/CLAUDE.md, role specs and four skills; exact source provenance and profile recorded. All agents are security-aware; specialist security review supplements, not replaces, this. Document transfer via scoped GitHub connector/MCP branch+PR or local Markdown export+PR; agent provisions approved Jira project and approved batch through supported MCP/API (admin UI fallback). Ordinary active PR failures are fixed immediately on the same story branch, not separate Jira bugs; unrelated, separately blocked or post-release defects merit deduplicated tracked issues. Blocking checks cannot be waived by a ticket. Fetch and fast-forward clean local main after approved merge; each story starts from fetched origin/main in an isolated worktree. See ENGINEERING-STACK.md and COMMANDS.md.

## Specification and context governance
Product Agent owns proportionate quality review and domain glossary/model, not individual approval gates. Human approves the consolidated RFC and upcoming story readiness; material changes require impact review and approval before implementation. All agents observe the mandatory context floor, fetch selectively and expand when risk/uncertainty requires. Jira story completion/checkpoint comments and GitHub artefacts preserve provider-independent memory; link evidence rather than duplicate it. See ENGINEERING-STACK.md 1.2.4 and 1.4, AGENTS.md and AGENT-WORKFLOW.md.

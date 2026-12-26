---
name: solution-rfc
description: Coach and review the human-owned RFC covering product requirements, priorities, success criteria and high-level solution architecture.
---
# Human-led solution RFC

## Purpose and inputs
Use after approved PRFAQ (which includes discovery evidence). Obtain the actual approved inputs/revisions or ask the human to confirm. Read relevant AGENTS.md, engineering/coding standards and docs/architecture/rfcs/RFC-*.md when available; in a chat client use attached material and the outline below. Do not claim approval or access you lack.

## Workflow
1. Ask for the problem, outcomes, proposed solution and rationale. Challenge alternatives and trade-offs. Keep assumptions, constraints, MVP and exclusions explicit.
2. Establish stable requirements (REQ-001 etc.), priority, measurable acceptance and success criteria (baseline, target, measurement, timeframe, owner). Identify dependencies and conflicts; capture stable BR-/INV- IDs, applicability, exceptions, input/output/failure, boundaries and exact precision/rounding when relevant; do not invent rules.
3. Review high-level architecture and rationale: boundaries, conceptual data model and ownership, proposed integrations and storage, security/privacy, resilience, availability, performance, accessibility, costs, testability, AI accuracy/safety if relevant and operational implications.
4. Challenge material assumptions and unresolved decisions. Recommend options, not unapproved decisions. Identify applicable regulatory questions for qualified review; do not claim compliance.
5. Return concise review, suggested changes and approval blockers. Human makes and records the approval. Before approval, incorporate Engineering Lead solution design, Security Engineer reviewed threat model and draft logical ERD into RFC; Product Agent uses specification-review and proposes glossary/domain concepts. Human approves the consolidated RFC; no Jira creation or implementation before approval.

## Output
- Status / owner / date / PRFAQ reference
- Context, desired outcomes, evidence, success metrics
- MVP, exclusions, assumptions, dependencies, constraints
- Requirements table: ID | requirement | priority | measurable acceptance
- Proposed solution design, interface/failure contracts, high-level architecture, alternatives and rationale
- Stable business rules and invariants with sources; draft ERD and threat model
- Security/data/NFR/AI quality/operating considerations
- Open questions, material risks and human decision

Git destination: docs/architecture/rfcs/RFC-001.md (use the actual RFC number). Include solution design, threat model and draft ERD in the RFC; data dictionary is populated during build. Return Markdown when no write integration exists; never directly change main or approve on behalf of the human. Use synthetic/authorised sanitised data and scoped tools.

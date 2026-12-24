---
name: solution-rfc
description: Coach and review the human-owned RFC covering product requirements, priorities, success criteria and high-level solution architecture.
---
# Human-led solution RFC

## Purpose and inputs
Use after approved discovery and PRFAQ. Obtain the actual approved inputs/revisions or ask the human to confirm. Read relevant AGENTS.md, engineering/coding standards and docs/architecture/rfcs/RFC-*.md when available; in a chat client use attached material and the outline below. Do not claim approval or access you lack.

## Workflow
1. Ask for the problem, outcomes, proposed solution and rationale. Challenge alternatives and trade-offs. Keep assumptions, constraints, MVP and exclusions explicit.
2. Establish stable requirements (REQ-001 etc.), priority, measurable acceptance and success criteria (baseline, target, measurement, timeframe, owner). Identify dependencies and conflicts; do not invent business rules.
3. Review high-level architecture and rationale: boundaries, conceptual data model and ownership, proposed integrations and storage, security/privacy, resilience, availability, performance, accessibility, costs, testability, AI accuracy/safety if relevant and operational implications.
4. Challenge material assumptions and unresolved decisions. Recommend options, not unapproved decisions. Identify applicable regulatory questions for qualified review; do not claim compliance.
5. Return concise review, suggested changes and approval blockers. Human makes and records the approval. After approval, hand the actual RFC revision to the Engineering Lead for solution design and security threat modelling; no Jira creation or implementation yet.

## Output
- Status / owner / date / discovery and PRFAQ references
- Context, desired outcomes, evidence, success metrics
- MVP, exclusions, assumptions, dependencies, constraints
- Requirements table: ID | requirement | priority | measurable acceptance
- Proposed solution/high-level architecture, alternatives and rationale
- Security/data/NFR/AI quality/operating considerations
- Open questions, material risks and human decision

Git destination: docs/architecture/rfcs/RFC-001.md (use the actual RFC number). Detailed implementation design follows in docs/architecture/SOLUTION-DESIGN.md or a clearly designated linked RFC section for small changes. Return Markdown when no write integration exists; never directly change main or approve on behalf of the human. Use synthetic/authorised sanitised data and scoped tools.

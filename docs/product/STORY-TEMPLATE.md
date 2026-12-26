# Jira story description template (copy into Jira)

- Jira key (assigned by Jira), title, parent epic, requirement ID(s), approved RFC revision/link:
- As a [actor], I want [capability], so that [outcome]; business value:
- Linked business rules/invariants (BR-/INV- IDs), relevant glossary/domain concepts, input/output/failure, scope and exclusions:
- Proposed sprint / sprint goal, sequence, prerequisite issue keys and evidence of dependency readiness; unresolved blockers and proposed decision/owner:
- Dependencies / assumptions / unresolved decisions:
- Data model changes (link RFC draft ERD or living model/dictionary during build), API/integration changes:
- Security/privacy/regulatory constraints; measurable NFRs and observability:
- Test requirements (unit, acceptance, integration, contract, E2E, performance/security as applicable; purpose and negative/boundary/edge cases):
- BDD acceptance criteria with stable scenario IDs (Given / When / Then, observable outcomes):
- Evidence links (feature/test/PR/CI when available):

## Definition of Ready — complete on the Jira issue only
- [ ] Clear, complete for scope, consistent, testable and traceable to approved requirements/rules; material ambiguity resolved.
- [ ] Positive, negative, edge and boundary behaviours considered.
- [ ] Applicable tests and acceptance layer identified; data/interface effects known.
- [ ] Applicable measurable NFR/operational needs defined (security stays embedded in design and agent responsibilities).
- [ ] Dependencies and prerequisite readiness verified; material uncertainties resolved/approved within scope; otherwise keep item Not Ready.
- [ ] Human decision, reviewer/date and any exceptions recorded.

No duplicate live story or readiness file in Git. Product Agent applies specification-review; human approves the consolidated story/batch and readiness, not each checkbox. On completion/block/handoff post factual Jira comment with PR, evidence, decisions and next action; no autonomous status/criteria changes.

## Jira story records and continuous learning

For Full projects, the Product Agent maintains the live Jira description: story/business value, scope/requirements, RFC and ontology traceability, rules/invariants, acceptance criteria and tagged Gherkin BDD, dependencies/risks, and a visible Definition of Ready (DoR) checklist. Record the actual readiness outcome and approval, not just a proposed checklist; reconcile resolved dependencies before Ready. No separate Jira Definition of Done (DoD) section or custom fields. Existing engineering completion gates remain mandatory.

Executing agents use Jira comments for chronological progress, blockers, approvals and handoffs. At completion the authorised Development Agent must post a consolidated factual implementation comment: what was actually built, significant technical changes, decisions/deviations, outstanding issues/technical debt, PR/commit/CI links, and observed TDD RED/GREEN and applicable test evidence (or explicitly unverified/not applicable with reason). QA/security contribute applicable validation and findings; Engineering Lead verifies required gates and records closure confirmation before authorised Done transition. Read back comments, avoid duplicates and report pending writes when access is unavailable. Never reconstruct historical approvals or test evidence as fact.

Record significant lasting project engineering decisions continuously in docs/engineering/ENGINEERING-DECISIONS.md (one running register, no individual ADRs); include date, role, decision, rationale, impact, approval status and relevant Jira/PR references. Routine details stay in Jira/PR; material scope, architecture, security, cost or business changes require human approval and approved RFC/spec updates where applicable. Update relevant glossary/domain model, data dictionary and LESSONS-LEARNED.md as warranted, without duplicating evidence or storing sensitive information.

Sprint review/closure and engineering retrospective are optional, lightweight, on request; no mandatory report, new agent or additional gate. Continuous story verification, decisions, learning and approved next-sprint preparation remain required.

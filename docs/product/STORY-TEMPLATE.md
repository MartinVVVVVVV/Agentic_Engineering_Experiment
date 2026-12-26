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

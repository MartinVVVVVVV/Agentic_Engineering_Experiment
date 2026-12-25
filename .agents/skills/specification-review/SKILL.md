---
name: specification-review
description: Product Agent review of proposed RFC or upcoming Jira story specifications for ambiguity, completeness, consistency, traceability, testability and bounded scope, without additional approval ceremony.
---
# Specification review

Run as the Product Agent in the main session at consolidated RFC review or upcoming story Definition of Ready; use a fresh focused review only if risk warrants it. Read applicable AGENTS.md, current PRFAQ/RFC, glossary/domain model, requirement/rule/invariant IDs, relevant story and interfaces. Verify revisions; widen context when shared dependencies or contradictory evidence appear. No automatic retrieval of entire backlog or repo.

1. Check what must be built and excluded, actor, inputs/outputs, observable outcomes and failures; clarify business rules, decision table examples, invariant conditions, precision and boundaries.
2. Compare against authoritative approved sources; flag ambiguity, contradictory terms/rules, missing dependencies, untestable conditions and material open decisions. Never invent requirements, unstated cardinalities or approved assumptions.
3. Ensure each in-scope requirement can trace to a story/scenario/test or identified follow-up; for story readiness require stable Gherkin Given/When/Then for observable outcomes, relevant positive, negative and boundary cases. Plan invariant tests with Hypothesis for applicable Python logic and affected contract compatibility checks. No exhaustive duplicate cases or universal new CI gate.
4. Propose compact glossary/domain relationship changes linked to sources; update rule references not copied rule text. Existing security responsibilities and threat model review remain unchanged, not a separate specification quality gate.
5. Report Ready for consolidated human review / Not Ready, grouping only material questions and suggested options; note harmless implementation details left to developer. Human approves RFC or story/batch/readiness together, never each checklist item. Do not approve on human's behalf.
6. On changes, identify impacted stories, interface consumers, domain terms, evidence and tests; obtain approved material spec changes before affected implementation. No rewriting tests to pass.

Return: revision and reviewed scope; concise gaps (source, issue, impact, proposed clarification), affected requirement/rule/scenario links, readiness recommendation and next action. No extra standalone review document required; retain durable summary on RFC/PR or Jira, without private data/raw prompts. Do not create/transition issues autonomously.

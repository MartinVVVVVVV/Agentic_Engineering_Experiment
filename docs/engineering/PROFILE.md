# Engineering profile

Full — apply the complete engineering lifecycle.

## AdvisorOne project-specific product workflow (25 December 2026)

The human directed that the approved PRFAQ covers product discovery; no separate product-discovery step, document or approval gate is required. This is a scoped, reviewed project-specific change to the artefact layout/gate sequence, not a change to shared security, testing, change control, agent permissions, CI/GHAS or deployment standards.

Use this order in this repository:

1. Human-owned [PRFAQ](../product/PRFAQ.md) establishes the customer, problem, opportunity, intended outcomes and scope assumptions. The approved v1.0 references to discovery refer to validation of these questions within the PRFAQ/RFC, not a standalone stage.
2. Human and Engineering Lead develop one [RFC](../architecture/rfcs/RFC-001.md) containing requirements, proposed solution design, draft logical ERD, initial threat model, project-specific operations, success criteria and decisions. Security Engineer reviews material threats; human approves the exact revision/design and residual risks before backlog.
3. Product Agent proposes a lean Jira skeleton backlog against the approved RFC; human approves target and exact write batch. Elaborate just-in-time Gherkin and acceptance/business rules; human approves readiness. Existing Jira reconciliation and story gates are unchanged.
4. Build the physical schema, migrations and lightweight data dictionary alongside relevant implementation stories; maintain the logical ERD and threat model in the RFC with reviewed amendments. No populated data dictionary is required before build.

This local profile takes precedence **only for the product artefact layout/order** over references in the imported AGENTS.md, ENGINEERING-STACK.md, operating model, agent workflow, tools/support and portable skills that assume separate discovery/design/ERD/threat-model documents. Apply working-backwards, solution-rfc and solution-design coaching to the approved PRFAQ and consolidated RFC; do not invoke a separate discovery gate or wait for a deleted template. Do not copy generic controls into the RFC or create duplicate design artefacts. The imported files remain unchanged and their provenance hashes remain intact. If a shared standards update is needed, use a separate reviewed standards PR; do not silently propagate this local decision to other repositories.

This decision does not bypass any human approval, risk, story readiness, quality/security or protected branch gate. 

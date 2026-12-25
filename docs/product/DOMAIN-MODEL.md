# AdvisorOne domain model — semantic map

Status: **Proposed reference model**, derived from [RFC-001 v0.3](../architecture/rfcs/RFC-001.md), especially §5.2, §5.3 and §6. Concepts resolve to [GLOSSARY.md](GLOSSARY.md). The RFC's embedded draft ERD remains the canonical logical ERD; this map does not add or change cardinality, commercial rules or pricing assumptions.

| Subject | Relationship | Object | Source / constraint reference |
|---|---|---|---|
| CON-001 Adviser scope | authorises/owns | CON-003 Workspace | §6; REQ-001 |
| CON-003 Workspace | optionally references | CON-002 External customer reference | §6; REQ-003, INV-01 |
| CON-003 Workspace | captures | CON-004 Fact snapshot | §6; INV-02 |
| CON-003 Workspace | contains | CON-006 Product session | §6; REQ-002/004 |
| CON-005 Product definition | configures | CON-006 Product session | §6; REQ-004 |
| CON-006 Product session | evaluates to | CON-007 Quote revision | §6; REQ-010, INV-02 |
| CON-004 Fact snapshot | supplies confirmed inputs to | CON-007 Quote revision | §6; INV-02/04 |
| CON-008 Pricing rule release | pinned for priced life | CON-007 Quote revision | §5.3, §6; INV-04 |
| CON-009 Quote preference | selects | CON-007 Quote revision | §6; REQ-012, INV-03 |
| CON-006 Product session | retains selection history | CON-009 Quote preference | §6; REQ-012 |
| CON-003 Workspace | records faults | CON-010 Processing exception | §6, §8.1; REQ-015 |
| CON-003 Workspace | records scoped actions | CON-011 Audit event | §6; REQ-016; other admin audit can occur outside workspace |
| CON-012 Orchestrator | routes to designated external mock | CON-015 Endowment mock API | §5.2; REQ-021 |
| CON-007 Quote revision | may carry priced life value | CON-013 Premium | §5.3; INV-03/04/05 |
| CON-007 Quote revision | records typed result | CON-014 Business outcome | §5.3; REQ-008/009/015 |

## State and invariant references
- Evaluation may result in questions, referral, unavailable or priced outcome; invalid request/technical error remain distinct (§5.3; INV-05).
- Changed confirmed facts or product options create a new revision, not a history overwrite (INV-02).
- A current preferred quote binds a valid priced revision; expired or failed evaluation cannot become a valid preference (INV-03, REQ-012).
- Recovery is bounded and idempotent; technical exceptions persist evidence without overwriting a successful quote (INV-06, REQ-015).
- Life release/valuation provenance is pinned (INV-04, REQ-014); authoritative numerical details remain in the linked synthetic pricing reference.

## Open questions inherited from RFC
- Confirm candidate life validity/expiry and detailed product rules before story readiness (§5.3).
- Determine classification, retention/deletion, access and expiry semantics before schema/story readiness (§6).
- Do not infer additional states, cardinality, underwriting outcomes, pricing data or actual investment returns. Product Agent proposes changes linked to specifications for consolidated human approval.

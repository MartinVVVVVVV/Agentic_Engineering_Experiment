# AdvisorOne glossary

Status: **Proposed for review; not approved requirements.** Derived from RFC-001 v0.3 ([source](../architecture/rfcs/RFC-001.md), sections and IDs below). Use with the reviewed source, not as a substitute for its rules. Confirm material meanings and unknowns in the consolidated RFC/story review; use stable concept IDs in the [domain model](DOMAIN-MODEL.md).

| ID | Term | Meaning / boundary | Source |
|---|---|---|---|
| CON-001 | Adviser access scope | Authenticated intermediary's permitted practice/adviser scope; not authority to access all customer records. | §6; REQ-001 |
| CON-002 | External customer reference | Optional opaque reference to a Customer API record; API remains master, no separate customer master. A failed lookup is not a prospect. | §5.2, §6; REQ-003, INV-01 |
| CON-003 | Quote workspace | Authorised context for one customer or prospect, confirmed shared facts and multiple product sessions. | §6; REQ-002/003 |
| CON-004 | Client fact snapshot | Immutable quote-relevant confirmed facts and freshness/source; distinct from the external master. | §6; INV-02 |
| CON-005 | Product definition | Supported product/options; life owns configuration, mock endowment external contract governs its values. | §6; REQ-004/005 |
| CON-006 | Quote session | Workspace's product-specific journey; may produce multiple evaluated revisions. | §6; REQ-002/010 |
| CON-007 | Quote revision | Immutable evaluated snapshot, typed outcome, provenance, validity and source-supplied conditions; not a policy or binding application. | §6; REQ-010/011/012 |
| CON-008 | Pricing rule release | Trusted immutable life pricing package with version/digest, effective dates and approval evidence; not endowment pricing. | §5.3, §6; REQ-013/014, INV-04 |
| CON-009 | Quote preference | Authorised selection of a specific current valid priced revision per product session; historical selections retained; not an application. | §6; REQ-012 |
| CON-010 | Processing exception | Durable record of technical fault and safe recovery context; not a normal business referral or question. | §6, §8.1; REQ-015, INV-05 |
| CON-011 | Audit event | Protected action evidence, scope, reference, time and correlation; not raw diagnostic logging. | §6; REQ-016, INV-07 |
| CON-012 | Quote orchestrator | Routes evaluation to designated engine and normalises outcomes; does not calculate authoritative product values. | §5.2; REQ-005, INV-03 |
| CON-013 | Premium | Priced life-engine output in product currency; not endowment contribution or a quote with missing required facts. | §5.3; REQ-007/011 |
| CON-014 | Business outcome | QUOTED, INFORMATION_REQUIRED, REFERRAL_REQUIRED or UNAVAILABLE; INVALID_REQUEST and TECHNICAL_ERROR are distinct errors. | §5.3; REQ-008/009/015 |
| CON-015 | Endowment mock API | Synthetic external HTTP quote adapter; not a live investment engine or guaranteed return. | §5.2; REQ-021 |

Maintain relevant terms and source links as the RFC and stories are approved; do not introduce product rules from this draft map. Record unresolved semantics in Jira/RFC. No actual customer data.

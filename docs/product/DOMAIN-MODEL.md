# AdvisorOne domain model — lightweight ontology

Status: Proposed for human review (RFC v0.3 authorised for skeleton planning only; this document does not approve material semantics).  
Scope / bounded context: AdvisorOne synthetic life and mock Customer/Endowment quoting; no real data, advice, binding offers, application submission or production integrations.  
Authority / reviewed revision: [RFC-001 v0.3](../architecture/rfcs/RFC-001.md) at Git commit `28b0186cf5b6f38b309bd9eec0e094df13bb2f98`, blob `1b58c3b5c253fa33c9dce919dbad8b60280d248a`; [approved PRFAQ v1.0](PRFAQ.md) blob `e1874ba2650f8fecaf5ff8890cb3901aa8bd209b`; [synthetic life specification v0.1](life-quote-engine/AdvisorOne-Life-Quote-Engine-Spec-v0.1.md) blob `cace1cbc8d9d5cff611b604b33bbc193ec94eb50` (candidate rules only). Source shorthand in tables refers to those exact revisions.

Canonical endpoints are [glossary concept IDs](GLOSSARY.md). Relationships describe domain semantics, not a physical schema; draft RFC ERD §6 remains authoritative for logical design. No unsupported cardinalities inferred.

## Relationships

| Relationship ID | Subject concept ID | Relationship verb | Object concept ID | Cardinality / condition (if known) | Source / revision | Status |
|---|---|---|---|---|---|---|
| REL-001 | CON-001 | operates within | CON-002 | Scope policy unresolved | RFC REQ-001; D-006 | proposed |
| REL-002 | CON-002 | owns/permitted access to | CON-007 | RFC ERD 1 scope to 0..* workspaces; practice-sharing policy TBD | RFC §6; REQ-001 | proposed |
| REL-003 | CON-007 | optionally references | CON-005 | 0..1 external reference/workspace | RFC §6; INV-01 | proposed |
| REL-004 | CON-006 | resolves | CON-005 | Found/no match/denied/invalid/unavailable distinct | RFC §5.2; REQ-003 | proposed |
| REL-005 | CON-005 | references | CON-003 | Identifier contract TBD | RFC §6; D-006 | proposed |
| REL-006 | CON-007 | represents | CON-003 | Existing customer journey; access checked | RFC §2; REQ-003 | proposed |
| REL-007 | CON-007 | represents | CON-004 | Explicit prospect journey; not lookup failure | RFC §2; §5.2 | proposed |
| REL-008 | CON-007 | captures | CON-008 | 0..* snapshots; minimum permitted facts | RFC §6; INV-02 | proposed |
| REL-009 | CON-007 | contains | CON-010 | 0..* product sessions | RFC §6; REQ-002 | proposed |
| REL-010 | CON-010 | configures | CON-009 | Exactly one product per session | RFC §6; REQ-004 | proposed |
| REL-011 | CON-010 | evaluates into | CON-011 | 0..* revisions; immutable each | RFC §6; REQ-010 | proposed |
| REL-012 | CON-008 | supplies | CON-011 | Each evaluated revision uses one snapshot per draft ERD | RFC §6; INV-02 | proposed |
| REL-013 | CON-026 | routes evaluation to | CON-012 | Designated engine by product | RFC §5.1; INV-03 | proposed |
| REL-014 | CON-013 | specialises | CON-012 | Life domain/API | RFC §5.1 | proposed |
| REL-015 | CON-014 | provides external | CON-012 | Mock HTTP endowment integration | RFC §5.2; REQ-021 | proposed |
| REL-016 | CON-011 | records | CON-015 | Explicit typed outcome; priced only if QUOTED | RFC §5.3; INV-05 | proposed |
| REL-017 | CON-015 | requests | CON-016 | When INFORMATION_REQUIRED | RFC REQ-008/009 | proposed |
| REL-018 | CON-015 | may represent | CON-017 | When REFERRAL_REQUIRED | RFC REQ-009 | proposed |
| REL-019 | CON-011 | pins | CON-018 | Exactly one effective release for priced life; none for external endowment | RFC §6; INV-04 | proposed |
| REL-020 | CON-011 | records | CON-019 | Life pricing provenance; server trusted | RFC §5.3; REQ-014 | proposed |
| REL-021 | CON-011 | may contain | CON-020 | Only QUOTED with authoritative price | RFC REQ-007/011; INV-03 | proposed |
| REL-022 | CON-020 | has | CON-028 | Source-backed validity; duration TBD | RFC REQ-011/012; D-005/006 | proposed |
| REL-023 | CON-010 | retains history of | CON-021 | 0..* historical selections; at most one current valid preference | RFC §6; REQ-012 | proposed |
| REL-024 | CON-021 | selects | CON-011 | Exactly one same-session valid priced revision at selection | RFC §6; INV-03 | proposed |
| REL-025 | CON-021 | provides | CON-022 | Authorised reference/view only | RFC §5.2; REQ-012 | proposed |
| REL-026 | CON-007 | records | CON-023 | 0..* where identifiable/persistence available | RFC §6; §8.1 | proposed |
| REL-027 | CON-010 | may contextualise | CON-023 | Exception may precede session creation | RFC §6; §8.1 | proposed |
| REL-028 | CON-023 | correlates via | CON-024 | Safe reference; no sensitive data | RFC §8.1; INV-07 | proposed |
| REL-029 | CON-023 | may be resolved through | CON-029 | Only bounded safe authorised recovery | RFC §8.1; INV-06 | proposed |
| REL-030 | CON-029 | preserves | CON-011 | Prior successful revision unchanged; no duplicate effect | RFC INV-06 | proposed |
| REL-031 | CON-007 | records | CON-025 | 0..* workspace events; system-level events may be independent | RFC §6; REQ-016 | proposed |
| REL-032 | CON-025 | correlates via | CON-024 | Protected action reference | RFC §6; INV-07 | proposed |
| REL-033 | CON-013 | evaluates facts about | CON-027 | One insured candidate synthetic product; D-005 review | RFC §5.3; life spec §1 | proposed |
| REL-034 | CON-026 | emits | CON-030 | Safe lifecycle events; no raw facts | RFC REQ-017; INV-07 | proposed |

## States and lifecycle

| Concept ID | State / transition | Source / revision | Status |
|---|---|---|---|
| CON-006 | FOUND / not found / denied / invalid / unavailable or timeout — distinct outcome meanings; exact contract names TBD | RFC §5.2; REQ-003 | proposed |
| CON-015 | QUOTED, INFORMATION_REQUIRED, REFERRAL_REQUIRED, UNAVAILABLE; INVALID_REQUEST and TECHNICAL_ERROR separate | RFC §5.3; INV-05 | proposed |
| CON-016 | Valid additional answer → re-evaluate; unchanged inputs cannot loop indefinitely | RFC REQ-008/009 | proposed |
| CON-011 | New confirmed inputs → new immutable evaluated revision; prior snapshot/result preserved | RFC INV-02; REQ-010 | proposed |
| CON-021 | Select valid priced revision → new current preference; stale/expired selection not current valid, history retained | RFC REQ-012; §5.2 | proposed |
| CON-018 | Validate/review/activate immutable release; revert active selection; retain historic version | RFC REQ-013/014; §5.3 | proposed |
| CON-023 | Identified technical failure → record when possible → investigate → bounded retry or authorised manual resolution/escalation; exact state codes TBD | RFC §8.1; INV-06 | proposed |

## Open questions

See glossary and RFC §9 D-005/006/007/009. Exact access-scope sharing, lookup format, snapshot classification/retention, expiry/repricing, release activation review, exception retry/state model and security controls must be resolved before affected readiness. The life reference is candidate synthetic pricing, not approved numerical rules. No separate schema, data dictionary, policy decision or source-master writes introduced.

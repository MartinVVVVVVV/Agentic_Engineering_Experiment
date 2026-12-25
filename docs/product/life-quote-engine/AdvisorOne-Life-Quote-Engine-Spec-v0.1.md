# AdvisorOne — synthetic life quote engine specification v0.1

**24 December 2026 | Review draft | Synthetic demonstration only**

## 1. Product intent and scope

AdvisorOne's approved PRFAQ v1.0 calls for a new life engine that can respond quickly, adapt products/rules and ask additional questions. The proposed RFC-001 v0.1 calls for one representative life product, deterministic pricing, versioned inputs, iterative questions and referrals. No detailed product or validated actuarial basis was supplied. This standalone prototype is a foundation for design discussion, not approved production code or a change to the existing repository.

First product: **SYN_TERM_LIFE**, fixed lump sum on death within a specified term, monthly level premium, no cash/surrender value and no riders, indexation or optional benefits. ZAR only, one insured person; no demographic sex/gender factor, postcode, identifiers or other personal data in the prototype. Entry age is completed years at the hypothetical policy inception; attained age increases each policy anniversary. There is no DOB or real customer identity capture. Rates, rules, thresholds, fees, probabilities and examples are entirely invented; the outputs must not be used to quote or sell real insurance.

| Parameter | Synthetic decision |
|---|---|
| Entry age | 18–65 inclusive |
| Expiry age | At most 75 (entry age + term) |
| Term | 5, 10, 15, 20, 25 or 30 years |
| Death benefit | R100,000–R10,000,000 inclusive; R50,000 increments |
| Automatic indicative quote | At most R5,000,000, subject to all rules |
| Premium pattern | Monthly level in ZAR; minimum R90/month |
| Quote validity | 30 calendar days, capped at release expiry; exclusive end |
| Release | synthetic-2026-v1, effective 2026-01-01 through 2027-12-31 inclusive |

These settings are product-owner/actuarial decisions to review, not market facts.

## 2. Domain flow and decision precedence

```mermaid
flowchart TD
  A[Receive accumulated facts and trusted valuation date] --> B{Valid schema and input types?}
  B -- No --> X[INVALID_REQUEST]
  B -- Yes --> C{Effective release and supported product/options?}
  C -- No --> U[UNAVAILABLE]
  C -- Yes --> D{Core product facts complete?}
  D -- No --> I[INFORMATION_REQUIRED + typed questions]
  D -- Yes --> E{Known manual review trigger?}
  E -- Yes --> R[REFERRAL_REQUIRED + reason codes]
  E -- No --> F{Risk and disclosure facts complete?}
  F -- No --> I
  F -- Yes --> G[Calculate premium with pinned data]
  G --> Q[QUOTED + premium, breakdown, validity and provenance]
  I -. Adviser returns updated accumulated facts .-> A
```

The engine validates all supplied answers first (including prematurely submitted ones). It checks supplied product facts for eligibility even if other product facts are missing, then completes core facts before assessing referral. Known referrals after core completion take precedence over asking for remaining information, minimising unnecessary sensitive disclosures. A referral is **not a rejection of insurance cover**; it means no automated indicative price can be given. Missing answers are never silently defaulted, and changes to earlier answers require full re-evaluation against the pinned release.

### 2.1 Question rounds

| Round | Fact | Type / units | Valid options |
|---|---|---|---|
| 1 | age | integer, completed years | product range 18–65 |
| 1 | cover_amount | integer, whole ZAR | product range/increment |
| 1 | term_years | integer, years | permitted terms |
| 2 | tobacco | enum | no / yes / not_sure; self-declared past 12 months |
| 2 | occupation | enum | office / light_manual / physical / hazardous / not_sure |
| 3 | health_disclosure | enum | no / yes / not_sure |
| 3 | hazardous_activity | enum | no / yes / not_sure |

Each INFORMATION_REQUIRED response includes only missing IDs in the first incomplete stage, prompt, required boolean and validation metadata (type/range/enumeration). Term and age combination is revalidated server-side. Initially the front end knows only the generic question contract; pricing/referral logic is owned by the engine. A complete facts payload can be priced in one round. On partial submission, the same unanswered question can legitimately repeat; the orchestrator must reject unchanged resubmissions or permit a deliberate retry and bound repeated non-progress transitions. This core is stateless and cannot detect repeated calls across sessions.

The disclosure prompts are intentionally coarse, not real underwriting criteria. Do not collect detailed health information or route real cases to this demonstrator.

### 2.2 Rule table

| Trigger | Result / code | Premium returned? |
|---|---|---|
| Wrong envelope, type, unknown field, explicit null or invalid enumeration | INVALID_REQUEST, field-specific code or UNKNOWN_FACT | No |
| Wrong product / outside effective release | UNAVAILABLE: PRODUCT_NOT_SUPPORTED / NO_EFFECTIVE_RELEASE | No |
| Entry age outside range | UNAVAILABLE: ENTRY_AGE_OUTSIDE_PRODUCT | No |
| Cover outside bounds or off increment | UNAVAILABLE: COVER_OUTSIDE_PRODUCT / COVER_INCREMENT_NOT_SUPPORTED | No |
| Unsupported term / maturity over 75 | UNAVAILABLE: TERM_NOT_SUPPORTED / MATURITY_AGE_EXCEEDED | No |
| Core facts missing | INFORMATION_REQUIRED: PRODUCT_FACTS_REQUIRED | No |
| Cover above R5m | REFERRAL_REQUIRED: COVER_MANUAL_REVIEW | No |
| Tobacco uncertain | REFERRAL_REQUIRED: TOBACCO_UNCERTAIN | No |
| Occupation hazardous/uncertain | REFERRAL_REQUIRED: OCCUPATION_REVIEW | No |
| Health yes/uncertain | REFERRAL_REQUIRED: HEALTH_REVIEW | No |
| Activity yes/uncertain | REFERRAL_REQUIRED: ACTIVITY_REVIEW | No |
| Risk or disclosure facts missing | INFORMATION_REQUIRED: RISK_FACTS_REQUIRED / DISCLOSURES_REQUIRED | No |
| Valid, complete and no referral | QUOTED | Yes, synthetic and non-binding |
| Missing, corrupt or unsafe pricing release | Technical failure (CLI TECHNICAL_ERROR: INVALID_PRICING_RELEASE) | No |

Referral triggers are in a declarative data file and fixed reason codes are assigned by engine code; the loader rejects removal of minimum fail-closed conditions. Known multiple referral reasons can be returned together. No code or expression is dynamically executed from data.

## 3. Underlying synthetic actuarial input data

### 3.1 Mortality

The 57 rows of mortality.csv cover attained ages 18–74. Each base value is an invented **conditional monthly death probability per million in-force lives**, rounded to a whole count, with no real population data or calibration.

```text
base_monthly_deaths_per_million(x) = ROUND_HALF_UP(40 × 1.08^(x − 18))
q_x = base_monthly_deaths_per_million(x) / 1,000,000
      × tobacco_factor × occupation_factor
```

Selected ages from the shipped table:

| Attained age | Monthly deaths per million (synthetic) |
|---:|---:|
| 18 | 40 |
| 25 | 69 |
| 35 | 148 |
| 45 | 320 |
| 55 | 690 |
| 65 | 1489 |
| 74 | 2977 |

The CSV is definitive. Mortality is fixed within a policy year and advances annually. Multipliers increase the death probability, not the finished premium; higher expected claims and a different survival profile affect the calculation.

### 3.2 Other assumptions

| Parameter | Synthetic value | Application |
|---|---:|---|
| Tobacco no / yes | 1.00 / 1.65 | Mortality multiplier |
| Office / light manual / physical | 1.00 / 1.15 / 1.35 | Mortality multiplier |
| Monthly lapse | 0.004 (0.4%) | Conditional after survival from death that month |
| Monthly discount | 0.004 (0.4%) | Discount all future expected cash flows |
| Monthly admin expense | R35 | At start of month, in force |
| Upfront acquisition expense | R650 | At inception |
| Premium-proportional expense | 12% | Deducted from each expected premium |
| Pricing margin allowance | 10% | Additional share of expected premiums |
| Minimum monthly premium | R90 | Floor applied before final rounding |

All amounts are nominal ZAR and fixed. The margin is a synthetic pricing allowance, not a statutory solvency measure, real profit forecast, commission quote or individual adviser fee. Acquisition and percentage expenses are separate assumptions; no commission, reinsurance, tax, capital, inflation, expense growth, guarantees, policyholder behaviour, underwriting classes beyond the listed factors, or reserving models are built. There is no actuarial calibration, parity or independent human actuarial review. No medical underwriting decisions are made.

## 4. Pricing mathematics

Use an expected-present-value equivalence model to solve for a fixed monthly premium rather than a black-box premium table. In force at policy inception is normalised to 1. Monthly premium and administration expense occur at the beginning of each month, death claims at month end. Lapse is applied after deaths and carries no payout.

Let m = 0…12 × term − 1; attained age x = entry age + floor(m/12).
Let S be sum assured, I_m the probability the policy is in force at month start, v = 1/(1 + monthly discount rate), q_m adjusted probability of death and l the monthly lapse probability.

```text
I_0 = 1
I_(m+1) = I_m × (1 − q_m) × (1 − l)
A = sum_m(I_m × v^m)                           [premium annuity]
C = sum_m(I_m × q_m × S × v^(m+1))              [PV expected claims]
E = sum_m(I_m × admin_monthly × v^m)             [PV administration]
K = initial acquisition expense
f = premium-proportional expense fraction
g = pricing margin allowance fraction

P_raw = (C + E + K) / (A × (1 − f − g))
P_quote = ROUND_HALF_UP(max(P_raw, minimum_premium), 2 decimals)
```

Use Decimal with a fixed 40-digit context; no binary floating-point or rounding intermediate cash flows to cents. For display only, PV values are rounded to two decimals, annuity to eight decimals. The premium calculation uses unrounded internal values. Do not sum rounded displayed values for a new calculation. The final monthly premium is rounded once, half up to cents. Validity is not guaranteed coverage or future pricing.

### 4.1 Worked quote

Example as-of date 2026-12-24, age 35, non-tobacco, office occupation, no disclosed referral triggers, R1,000,000 cover over 20 years.

| Calculation step | Value |
|---|---:|
| PV expected death claims | R27,661.01 |
| PV monthly admin expenses | R3,677.81 |
| Acquisition expense | R650.00 |
| Total present-value costs | R31,988.82 (display rounded) |
| Premium annuity | 105.08016491 |
| Net premium fraction | 0.78 |
| Raw monthly premium (display rounded) | R390.29 |
| Monthly minimum | R90.00 |
| **Indicative monthly premium** | **R390.29** |

Quote validity exclusive end 2027-01-23. Not binding and subject to actual underwriting and product terms if used as a conceptual design. No adviser should display these values as a real quote.

### 4.2 Fixed example comparisons

All values here are model outputs under the *same invented* version; no market price or recommendation implied.

| Case | Age | Cover | Term | Tobacco | Occupation | Monthly premium / status |
|---|---:|---:|---:|---|---|---:|
| Baseline | 35 | R1m | 20 | No | Office | R390.29 |
| Tobacco | 35 | R1m | 20 | Yes | Office | R606.65 |
| Physical occupation | 35 | R1m | 20 | No | Physical | R507.09 |
| Older | 45 | R1m | 20 | No | Office | R774.47 |
| Double cover | 35 | R2m | 20 | No | Office | R727.77 |
| Minimum premium | 18 | R100k | 5 | No | Office | R90.00 |
| Maximum auto-cover | 65 | R5m | 10 | No | Office | R12,821.77 |
| Material disclosure | 35 | R1m | 20 | No | Office | REFERRAL_REQUIRED (no price) |
| High cover | 35 | R5.05m | 20 | No | Office | REFERRAL_REQUIRED (no price) |

## 5. Data release and dictionary

A release is an immutable directory of trusted, locally distributed files. No database or internet is required. The modular boundary enables a future Postgres-backed loader that delivers the same immutable Release object.

| File | Primary key / fields | Meaning and validation |
|---|---|---|
| manifest.json | release_id; data_schema_version; effective_from; effective_until_exclusive; synthetic_only; files_sha256 | Identifies release, exclusive expiry, and SHA-256 of every payload. No mixing versions. |
| product.json | product_id; currency; entry_age_min/max; maturity_age_max; cover_min/max/increment; auto_cover_max; term_years; valid_days | Product eligibility and limits; integer units and ordered terms. |
| mortality.csv | attained_age; monthly_deaths_per_million | Exact age coverage, no gaps/duplicates; positive rate less than 1m, monotone synthetic curve. |
| pricing.json | monthly_discount_rate; monthly_lapse_probability; monthly_admin_expense; initial_acquisition_expense; premium_expense_fraction; margin_fraction; minimum_monthly_premium; tobacco_factors; occupation_factors | Decimal strings; validate ranges, cents, denominators and adjusted probabilities. |
| questions.json | question_id → prompt | Stable field identifiers and text; types/ranges/options produced by engine. |
| rules.json | referral_answers by enumerated fact | Checked allowlisted answer values; required safety referrals cannot be removed. |

Version changes: generate a fresh directory (never modify a frozen release), review proposed rate/rule diffs, test approved golden scenarios, record owner/reviewer/approval and effective window before activation. Select one release in a trusted service, pin it to evaluation/revision; archive prior versions for reproducibility. The demo loader validates content and hashes and rejects wrong data schema/effective date. It does not implement signing, approved distribution, activation lifecycle, database records, overlap detection or release selection. Checksums detect corruption against a trusted manifest, not tampering by a party who can change the manifest. Implement authenticated artifact provenance/controlled release approvals in the production pipeline. The prototype only loads synthetic releases; never replace synthetic data with real actuarial data here.

## 6. API boundary and integration proposal

Domain call:

```python
result = evaluate(accumulated_request, trusted_release, server_valuation_date)
```

The future FastAPI path might be POST /api/v1/life-quotes/evaluate. This is a proposed interface, not a deployed endpoint. It should invoke exactly the tested domain boundary, not reimplement business rules. The repository's approved Pydantic schemas and auth middleware belong at the transport boundary. The shipped JSON Schemas define the reference request and response structure. Requests contain the complete accumulated facts and product ID, never a user-selected release filesystem path or arbitrary rule. Omitted facts mean unanswered; explicit null is invalid. The JSON parser additionally rejects duplicate keys, NaN/Infinity and non-integer numeric syntax (e.g. 35.0), even if a generic JSON Schema validator considers 35.0 an integral value.

Example complete request:

```json
{
  "schema_version": "1.0",
  "product_id": "SYN_TERM_LIFE",
  "facts": {
    "age": 35,
    "cover_amount": 1000000,
    "term_years": 20,
    "tobacco": "no",
    "occupation": "office",
    "health_disclosure": "no",
    "hazardous_activity": "no"
  }
}
```

Required response status values and transport plan:

| Domain status | Planned HTTP | Response |
|---|---:|---|
| QUOTED | 200 | Quote: product, cover, currency, term, monthly amount as decimal string, validity, conditions, calculation breakdown |
| INFORMATION_REQUIRED | 200 | Required question descriptors, reason codes; no premium |
| REFERRAL_REQUIRED | 200 | Stable reason codes; no premium |
| UNAVAILABLE | 200 for valid business outcome; 503 if effective pricing config unavailable operationally | Reason code; no premium |
| INVALID_REQUEST | 422 (400 for malformed JSON) | Safe reason code; no premium |
| TECHNICAL_ERROR | 503 for invalid/missing active release; 500 for unexpected engine fault | Safe generic error code; no premium |

Each successful domain evaluation includes schema version, synthetic-only flag, valuation date, engine version, release ID, release manifest hash and rounding policy. No raw risk answers are echoed. For API production use capture a stable engine build/Git SHA or immutable artifact digest and request/revision ID in controlled audit records; semantic engine version alone does not uniquely identify future source builds. The calculation breakdown is intended for trusted internal validation/storage; decide separately which fields the adviser sees. No logs of sensitive inputs or arbitrary exception detail. CLI errors occurring before release load/evaluation do not contain provenance. The CLI's return code is 0 on valid business outcomes, 2 invalid input, 3 invalid/missing release.

### 6.1 Future stateful orchestration

The core is deliberately ignorant of identity, network and persistence. The application layer must authenticate, authorise adviser scope, validate ownership and session/revision, supply trusted server valuation date and active/pinned release, store accumulated facts and immutable result/provenance, enforce expiry and handle changes/selection. Avoid storing raw health responses or their low-entropy hashes in diagnostic logs; authorised minimal data in protected persistence only. Require bounded request size, duplicate-key policy, strict integers, rate limits, concurrency/idempotency controls, no default mock identities, safe errors and traceable audit/lifecycle events. No real client data before qualified review of lawful processing, data handling and pricing/underwriting requirements.

## 7. Verification evidence and gaps

Executed Python 3.12.16 in an isolated scratch environment. Test command: from backend, PYTHONPATH=. python -m unittest discover -s tests/unit -v. No third-party test libraries needed; tests also discoverable by pytest when approved tooling is integrated.

- 18 test methods passed; 12 fixed example scenarios (7 priced and 5 non-priced), 378 eligible pricing combinations reconciled to a separately written annual-block geometric-series formula at exact cents.
- Covered progressive questions, no silent defaults, referral precedence and no premium, product and age boundaries, unknown facts and invalid scalars, no release, invalid release hashes, rehashed unsafe configuration, immutability, expiry, rounding floor, directional pricing assertions, arbitrary decimal-context independence, CLI complete/invalid/oversized input and missing release.
- Initial test collection failed because the domain module was not yet written (not evidence of an assertion-level RED). A grid count assertion initially expected 360 rather than 378; the actual 21 eligible age/term pairs × 18 combinations yielded 378, and all individual price reconciliations passed. Count expectation corrected; all tests rerun.
- All six request and six response examples validated against their draft 2020-12 JSON Schemas using the environment's available jsonschema library; Python compileall passed. This is not a live HTTP contract test.
- Cross-check is independent implementation in the same authoring session, not independent QA or actuarial sign-off.
- No repo-approved pytest/coverage, Ruff/type checking, GHAS, CI, Postgres/Testcontainers, full HTTP contract, authentication, E2E or pre-prod/load tests executed. Those gates are required before repository merge or real-data use; no percentage coverage or compliance claim made.

Traceability: RFC-001 v0.1 REQ-007 (pricing and golden cases), REQ-008/009 (dynamic questions and referral), REQ-013/014 (version control and determinism), REQ-015 (validation and release errors). REQ-001/002/010/012/016–020 and remaining product orchestration are not implemented in this reference.

## 8. Decisions requiring Martin's approval

1. Confirm that simple term life is the representative first product (or prefer whole-of-life, riders or escalating premiums).
2. Confirm product limits, quote options, question answers, referral pathways and whether to include separate fee/commission fields in quote display.
3. Approve the demonstration assumptions and rounding policy as engineering test inputs only; request qualified independent actuarial review before any real pricing.
4. Agree version activation, quote expiry/repricing, HTTP contract and question presentation semantics in solution design.
5. Promote into the actual repository only after the RFC/design and story readiness gates; implement required auth, storage and release controls and run approved CI/GHAS/Testcontainers.

References: approved AdvisorOne-PRFAQ-v1.0.md; proposed AdvisorOne-RFC-001-v0.1.md; CODING-STANDARDS.md and AGENTS.md (Engineering Stack). No external rate tables or protected insurer materials used.

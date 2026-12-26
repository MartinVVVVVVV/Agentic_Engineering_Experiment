# Testing strategy

Status: template — populate and approve for this repository.

## Scope and standards
Follow docs/engineering/ENGINEERING-STACK.md (testing decisions TEST-001 through TEST-011)
and AGENTS.md. Comprehensive unit tests, BDD → TDD, intended RED then GREEN,
mocking of external dependencies, code coverage, lint, integration/acceptance,
risk-based E2E/k6 and CI/CD quality gates.

## Project-specific decisions
- Owners and risk profile: TBD
- Language/framework and test runners: TBD
- Test layout and suite selectors: TBD
- Test data and mocking policy (synthetic, no production): TBD
- Coverage line/branch thresholds and exception process: TBD
- Lint/type/format rules: TBD
- BDD/acceptance and integration scope: TBD
- k6 target, workloads, thresholds and authorised environment: TBD
- Required GitHub checks and GHAS entitlement: TBD

## CI gate register (ENGINEERING-STACK.md 2.7.3)
Initial level: L0 setup PR; remote checks and ruleset enforcement pending verification. Update per component/story.
| Level / component | Trigger and applicability | Required check names | Run/SHA evidence | Ruleset enforced? | Owner / next trigger |
|---|---|---|---|---|---|
| L0 repository | Foundation security and validation | Repository validation; Dependency review (PR only); CodeQL when observed | Local validation; hosted run pending | Unverified | Human / first app component |
| L1 frontend/backend | First executable code per component | TBD | Not applicable yet | Pending | TBD |
| L2 integrations | First affected dependency/interface/critical journey/AI feature | TBD | Not applicable yet | Pending | TBD |
| L3 release | Before deployable release | TBD | Not applicable yet | Pending | TBD |

Add applicable checks before first affected feature merges. No placeholder green tests. Record actual status and rationale for not-yet-applicable gates; no silent weakening.
- Artifact retention and sensitive-data handling: TBD
- Local and CI commands: see COMMANDS.md; configure actual repository scripts.

No check is approved/configured by this template alone.

AI applications: follow ENGINEERING-STACK.md section 2.10.1 for automated offline and approved live gold-dataset evaluations by environment. Record metrics, critical safety thresholds, versions, evidence, baseline and limitations.

L0 workflow: .github/workflows/level-0.yml. GitHub Actions pins: checkout v7.0.1 (3d3c42e5aac5ba805825da76410c181273ba90b1); dependency-review-action v5.0.0 (a1d282b36b6f3519aa1f3fc636f609c47dddb294). Release commit signatures verified via GitHub API; human should review before merge. Dependency review blocks introduced high/critical vulnerabilities; no application test or coverage claim. Record hosted check URLs and enforce observed checks after validation. Reconcile installed CodeQL languages and results separately.

Specification conformance: use Gherkin for behavioural criteria, Hypothesis with pytest for applicable Python business invariants and focused contract/schema checks when affected. Trace approved RFC requirement/rule IDs through tests and PR/CI evidence. Activation follows existing 2.7.3 levels; no placeholder tests or additional universal CI gate.

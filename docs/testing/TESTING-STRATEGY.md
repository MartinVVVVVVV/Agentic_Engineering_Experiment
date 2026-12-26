# Testing strategy

Status: AE-6 application foundation configured. Later component and release gates are tracked below.

## Scope and standards
Follow docs/engineering/ENGINEERING-STACK.md (testing decisions TEST-001 through TEST-011)
and AGENTS.md. Comprehensive unit tests, BDD → TDD, intended RED then GREEN,
mocking of external dependencies, code coverage, lint, integration/acceptance,
risk-based E2E/k6 and CI/CD quality gates.

## Project-specific decisions
- Owners and risk profile: TBD
- Language/framework and test runners: Next.js/TypeScript with Vitest; FastAPI/Python with pytest and pytest-bdd
- Test layout and suite selectors: owning-component tests; backend separates `tests/unit` and `tests/acceptance`
- Test data and mocking policy: synthetic fixtures only; Docker acceptance exercises the real database connection
- Coverage thresholds: 80% frontend lines, branches, functions and statements; 80% backend coverage with branch measurement enabled
- Lint/type/format: frontend ESLint, Prettier and strict TypeScript; backend Ruff and annotated health routes
- BDD/acceptance and integration scope: AE-6-01 to AE-6-03 exercise the frontend HTTP listener, API health and isolated PostgreSQL through Testcontainers
- k6 target, workloads, thresholds and authorised environment: TBD
- Required GitHub checks and GHAS entitlement: TBD

## CI gate register (ENGINEERING-STACK.md 2.7.3)
Initial level: L0 setup PR; remote checks and ruleset enforcement pending verification. Update per component/story.
| Level / component | Trigger and applicability | Required check names | Run/SHA evidence | Ruleset enforced? | Owner / next trigger |
|---|---|---|---|---|---|
| L0 repository | Foundation security and validation | Repository validation; Dependency review (PR only); CodeQL when observed | Local validation; hosted run pending | Unverified | Human / first app component |
| L1 frontend/backend | First executable code per component | Application foundation checks | Local lint, format, frontend types/build and unit coverage passed | Pending hosted verification | Engineering Lead / AE-6 |
| L2 integrations | First affected dependency/interface/critical journey/AI feature | Application foundation checks, including PostgreSQL acceptance | See AE-6 evidence | Pending hosted verification | Engineering Lead / Customer API contract |
| L2 adviser identity | First authenticated adviser API | Application foundation checks, including disposable Keycloak OIDC | AE-24 sign-in, ownership and logout tests | Pending hosted verification | Engineering Lead / life evaluation API |
| L3 release | Before deployable release | TBD | Not applicable yet | Pending | TBD |

Add applicable checks before first affected feature merges. No placeholder green tests. Record actual status and rationale for not-yet-applicable gates; no silent weakening.
- Artifact retention and sensitive-data handling: TBD
- Foundation commands: see the frontend and backend READMEs and `.github/workflows/foundation.yml`.

Confirm configured checks and enforcement on the exact PR revision before merge.

AI applications: follow ENGINEERING-STACK.md section 2.10.1 for automated offline and approved live gold-dataset evaluations by environment. Record metrics, critical safety thresholds, versions, evidence, baseline and limitations.

L0 workflow: .github/workflows/level-0.yml. GitHub Actions pins: checkout v7.0.1 (3d3c42e5aac5ba805825da76410c181273ba90b1); dependency-review-action v5.0.0 (a1d282b36b6f3519aa1f3fc636f609c47dddb294). Release commit signatures verified via GitHub API; human should review before merge. Dependency review blocks introduced high/critical vulnerabilities; no application test or coverage claim. Record hosted check URLs and enforce observed checks after validation. Reconcile installed CodeQL languages and results separately.

Specification conformance: use Gherkin for behavioural criteria, Hypothesis with pytest for applicable Python business invariants and focused contract/schema checks when affected. Trace approved RFC requirement/rule IDs through tests and PR/CI evidence. Activation follows existing 2.7.3 levels; no placeholder tests or additional universal CI gate.

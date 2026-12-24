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
- Artifact retention and sensitive-data handling: TBD
- Local and CI commands: see COMMANDS.md; configure actual repository scripts.

No check is approved/configured by this template alone.

AI applications: follow ENGINEERING-STACK.md section 2.10.1 for automated offline and approved live gold-dataset evaluations by environment. Record metrics, critical safety thresholds, versions, evidence, baseline and limitations.

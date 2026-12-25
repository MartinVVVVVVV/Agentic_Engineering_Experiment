# Coding Standards — application engineering

Version: 1.3 | 2026-12-23 | Engineering Stack

## 1. Scope and governance

This is the implementation standard for the Engineering Stack learning project: a solo developer on macOS practising enterprise-grade engineering for regulated financial services. Read with ENGINEERING-STACK.md (decisions and quality gates), AGENTS.md (agent contract) and SECURITY-PRACTICE.md. Public learning repositories contain only synthetic, non-confidential data. Codex in VS Code is the initial implementation client; Claude Code is an optional separately authenticated client. Human-led product skills are portable to both. See TOOL-SUPPORT.md for IDE/CLI and integration setup. These standards do not establish regulatory compliance or authorise installation, AWS deployment or access to real financial data.

**Agreed baseline:** TypeScript, Python/FastAPI, SQL/PostgreSQL, DynamoDB as a key-value/document storage option, separation of concerns, distributed-ready design, engineering principles and dependency lifecycle controls. Other selected defaults below are recommended starting points, not a formal package approval. Record project-specific deviations in the RFC with rationale, trade-offs, risk, approval and review date.

## 2. Technology choices

| Concern | Standard/default |
|---|---|
| Frontend | TypeScript, React, Next.js; strict TypeScript; frontend presentation, not authoritative business logic |
| Backend | Python, FastAPI, Pydantic request/response validation; typed application code |
| Relational persistence | PostgreSQL, SQL, SQLAlchemy; Alembic migrations |
| Key-value/document persistence | Amazon DynamoDB; Python AWS SDK (boto3), isolated behind module repositories/adapters |
| Quality tooling | Ruff (Python lint/format), ESLint + TypeScript config and Prettier (JS/TS), tsc; Python type checker selected per repo; reviewed exact versions and configured checks in lockfiles |
| Dependency management | uv / pyproject.toml / uv.lock; pnpm / package.json / pnpm-lock.yaml |
| Local environment | Docker Compose; native hot-reload optional; disposable Testcontainers for automated integration tests |
| Tests | pytest + Hypothesis for applicable invariants, Vitest, Playwright, Gherkin BDD, k6; existing quality gates apply |
| Infrastructure | OpenTofu (preferred); versioned configuration; GitHub Actions CI/CD |
| Initial AWS deployment option | ECR + ECS/Fargate, ALB, RDS PostgreSQL, DynamoDB where justified, Secrets Manager, CloudWatch; architecture confirmed per RFC |

Prefer established libraries, explicit types and small interfaces. Do not introduce a second language, persistence system or framework without a concrete requirement and review.

### 2.1 PostgreSQL versus DynamoDB

| Consideration | PostgreSQL | DynamoDB |
|---|---|---|
| Data shape | Relational tables, keys, constraints and joins | Items with primary key (partition key, optional sort key), flexible attributes |
| Access | SQL, diverse queries and relational reporting | Known key-based access patterns; design indexes up front |
| Integrity | Transactions and relational constraints; suitable for complex financial invariants | Conditional writes and transactions available; no relational foreign keys or joins |
| Illustrative workload | Customers, accounts, ledger and financial reporting | Idempotency records, workflow state, preferences, high-scale keyed lookups |
| Local/CI test | PostgreSQL Testcontainer, apply Alembic | DynamoDB Local container where suitable; validate AWS-specific behaviour in authorised pre-prod |
| Evolution | Versioned Alembic DDL/data migrations | Versioned IaC for tables/indexes, compatible item evolution; controlled backfill/reconciliation |

Choose per bounded context and access pattern, not merely because DynamoDB is available. PostgreSQL is the sensible default for relational financial systems of record; alternative ledger designs require an explicit integrity, reconciliation and audit RFC. Avoid duplicating authoritative records across stores. Define owner, retention, encryption, IAM, recovery and restore tests. DynamoDB designs must specify key distribution, access patterns, indexes, consistency (including eventual-consistency implications), conditional updates/concurrency, throughput, cost and failure behaviour. TTL is asynchronous, not an exact expiration or compliance deletion guarantee; enforce logical expiry in application code where needed. Never assume local emulation proves IAM, capacity, replication or actual cloud behaviour.

## 3. Architecture: modular first, distributed-ready

Prefer a monorepo with independently buildable frontend and backend, and a modular monolith backend for the initial implementation. Keep business capabilities (customers, accounts, payments) cohesive, with a clear public application interface and explicit ownership of data and invariants. Do not share other modules' ORM internals or permit arbitrary inter-module database writes. Avoid premature microservices and speculative abstractions.

A distributed application is an approved design option when justified by independent scalability, release cadence, service ownership, failure isolation or business constraints. Capture topology, contracts, threat model, data consistency, operational costs and failure/recovery scenarios in the RFC before splitting a module.

- Separate domain behaviour from HTTP, storage, cloud SDK and messaging adapters. Use dependency injection and stable contracts; keep module dependencies explicit and acyclic.
- Keep services stateless where practical; externalise state, configuration and credentials. No reliance on local disk for persistent business data or process-local memory as shared truth.
- Contract-first versioned APIs (REST/JSON/OpenAPI by default) and versioned event schemas. Test compatibility. Use asynchronous events only where business behaviour warrants them.
- For distributed deployment, each service owns its data and has an independently buildable/testable/releasable artifact, service identity and least-privilege access. Consumers use published APIs/events, not another service's database.
- Explicit timeouts, bounded retries with backoff/jitter only for safe/idempotent operations, concurrency controls, backpressure, health checks, graceful shutdown and failure isolation. Design for partial failures and duplicate/out-of-order events. Do not promise exactly-once delivery.
- Use local atomic transactions; for cross-service consistency consider transactional outbox, idempotent consumers, sagas/compensation and reconciliation. Preserve financial invariants and audit trails; never silently lose or duplicate a financial effect.
- Establish correlation IDs, structured redacted logs, metrics, distributed traces and actionable alerts. Prefer AWS managed services (e.g., ECS/Fargate for services, SQS/EventBridge when needed) after architecture/security review. Do not force Kubernetes or event infrastructure into every project.
- Verify contract, integration, resilience, security and end-to-end behaviour in representative environments before release.

## 4. Repository conventions

Illustrative repository (create folders when needed, not as empty scaffolding):

```text
repo/
├── frontend/
│   ├── src/app/                    # Next.js pages/layouts and frontend routes
│   ├── src/features/customers/     # feature UI, API client, hooks, types
│   ├── src/components/             # shared UI
│   ├── tests/                     # owning-component tests
│   ├── package.json
│   ├── pnpm-lock.yaml
│   └── Dockerfile
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── core/
│   │   │   ├── config.py
│   │   │   ├── security.py
│   │   │   ├── logging.py
│   │   │   └── exceptions.py
│   │   ├── db/
│   │   │   ├── session.py
│   │   │   └── base.py
│   │   ├── modules/
│   │   │   ├── customers/
│   │   │   │   ├── routes.py
│   │   │   │   ├── service.py
│   │   │   │   ├── repository.py
│   │   │   │   ├── models.py
│   │   │   │   ├── schemas.py
│   │   │   │   └── exceptions.py
│   │   │   ├── accounts/
│   │   │   └── payments/
│   │   ├── integrations/
│   │   └── middleware/
│   ├── migrations/
│   │   ├── env.py
│   │   └── versions/
│   ├── tests/{unit,integration,acceptance}/
│   ├── alembic.ini
│   ├── pyproject.toml
│   ├── uv.lock
│   └── Dockerfile
├── infrastructure/{modules,environments}/
├── tests/{acceptance,e2e,contract,performance}/
├── docs/{engineering,product,architecture/rfcs,data,security,testing,runbooks}/
├── .github/workflows/
├── scripts/
├── AGENTS.md
├── CLAUDE.md
├── README.md
├── compose.yaml
├── Makefile
├── .env.example
└── .gitignore
```

The backend package path is illustrative (app/ instead of src/ in the generic tree in ENGINEERING-STACK.md). Keep tests near their owning component; root suites are cross-component. Include Python __init__.py where needed for package boundaries. Each independently deployable service should have its own entry point, dependency manifests and build definition; split only when justified.

### 4.1 Backend file roles

| File | Responsibility |
|---|---|
| app/main.py | Application composition root: constructs FastAPI, registers routers, common middleware/error handlers, lifespan startup/shutdown, health endpoint wiring. No business logic or destructive startup migrations. |
| core/config.py | Typed non-secret settings and secret references; validates necessary configuration at startup. No embedded credentials. |
| core/security.py | Common authentication/token verification and permission primitives; reuse proven identity/auth libraries. Domain-specific object authorisation remains at business boundary. |
| core/logging.py | Structured logs, correlation IDs, redaction and format; never log tokens or sensitive payloads. |
| core/exceptions.py | Common error types and safe exception-to-HTTP mapping. |
| db/session.py | Database engine/pool and per-request/unit-of-work sessions; cleanup and explicit transaction scope. |
| db/base.py | SQLAlchemy declarative base/metadata, common model conventions; migration metadata discovery. |
| modules/customers/routes.py | HTTP endpoints, authenticated inputs, request/response mapping and delegation. Keep thin. |
| modules/customers/schemas.py | Pydantic API contracts/validation; separate create, update and response schemas; exclude sensitive/internal properties. |
| modules/customers/service.py | Customer use cases, business rules, object/tenant authorisation and transaction orchestration. |
| modules/customers/repository.py | Persistence queries/updates through database adapter; avoid business policy and independent commits inside multi-step transactions. |
| modules/customers/models.py | SQLAlchemy persistence mappings, constraints and relationships (not API schemas); DynamoDB modules may use separate item mappings. |
| modules/customers/exceptions.py | Customer-specific errors, e.g., not found or duplicate identifier; safe public responses. |
| integrations/ | Adapters/clients for external APIs and messaging; timeouts, validated responses, mapped errors. |
| middleware/ | Cross-cutting request/response concerns such as correlation IDs; avoid domain rules. |
| migrations/ | Versioned database evolution; Alembic env.py configures runtime/metadata, versions/ contains revisions. |
| tests/ | Executable evidence of expected behaviour at appropriate levels. |
| alembic.ini | Migration configuration and script location, never a real database password. |
| pyproject.toml | Python project metadata, supported Python, direct dependencies and tooling/test/lint settings. |
| uv.lock | Resolved dependency versions and package sources/hashes where supplied; commit and use locked installs. |
| Dockerfile | Reproducible container build instructions; reviewed pinned bases, non-root user where possible, no credentials or unnecessary tools. |

Example flow: frontend -> HTTP route (auth + validation) -> service (business logic/authorisation) -> repository (persistence) -> PostgreSQL/DynamoDB -> response schema -> frontend. These are cooperating modules, not automatically independent network services.

## 5. Database change management

Migrations are versioned instructions that move an existing database from one revision to another, e.g., adding a customer risk rating column. Models describe intended persistent structure; updating a model alone does not update tables already deployed. Alembic derives candidate revisions; review all generated operations and data impact. For DynamoDB use version-controlled infrastructure changes plus compatible application/item evolution and reversible or resumable data backfills, not Alembic.

- Commit migration scripts; never make uncontrolled manual production changes. Do not edit already applied revisions in shared environments.
- Test new installation from empty database and upgrade from representative prior state using Testcontainers; verify data, constraints, query performance, lock impact and application compatibility. Use representative synthetic datasets.
- Prefer expand/contract: add compatible fields, deploy compatible code, backfill and verify, switch consumers, remove obsolete structure in a later approved release.
- In pre-production validate against actual cloud configuration and realistic volumes. Run approved production migrations as a separate controlled job using a scoped migration identity, not every app instance's startup. Use backup/restore rehearsal and recovery plan. Destructive downgrades are not automatic rollback; prefer forward fixes/restore under approved recovery procedures.

## 6. Credentials, passwords and secrets

Distinguish human/customer authentication from workload credentials:

| Secret category | Handling |
|---|---|
| Customer passwords | Default to managed OIDC identity provider (e.g. Cognito, subject to architecture review), MFA where appropriate. Do not store plaintext, reversible passwords, or implement custom authentication unnecessarily. If password storage is unavoidable, use reviewed adaptive password hashing (e.g., Argon2id) with salts and security approval. |
| Developer AWS access | Federated sign-in / IAM Identity Center or approved short-lived credentials, MFA, separate dev/non-prod roles. No long-lived keys in files or agent prompts. |
| Local API keys/DB credentials | macOS Keychain or approved password/secret manager; inject only into scoped process/container at runtime. Disposable synthetic DB credentials for local-only containers are acceptable. Private ignored .env only as a constrained development fallback; permissions, no production secrets, never commit. |
| GitHub CI/CD AWS access | GitHub Actions OIDC to tightly scoped IAM role, restricted repository/ref/environment trust; avoid static AWS access keys. Approved GitHub encrypted secrets only for unavoidable CI credentials; never expose to untrusted PRs. |
| AWS workload access | ECS task roles or Lambda execution roles with least privilege and temporary credentials; do not embed AWS keys. Separate deployment, migration and runtime permissions. |
| Third-party API keys / unavoidable database passwords | AWS Secrets Manager, scoped environment/service-specific access, KMS/encryption, rotation and audit. Prefer temporary authentication (e.g., RDS IAM authentication where appropriate). |

Commit only .env.example with key names and obviously fake placeholders; ignore .env*, except the template, and exclude from Docker build context. Never put secrets in browser-delivered JS/Next.js public variables, source, Git history, Terraform/OpenTofu state or plans by design, images, CLI history, logs, screenshots, prompts, Jira, CI artifacts or agent handoffs. Protect IaC state with scoped access and encryption because sensitive data can appear despite masking. Reference secret identifiers rather than passing plaintext values into IaC. Use short-lived credentials or fetch/cache secrets safely at runtime; if injected into containers at launch, existing tasks may need replacement on rotation. Restrict and audit access, redact diagnostics, separate environments, monitor and test rotation/revocation. Fail closed when required credentials are missing.

If a secret is exposed: revoke/rotate immediately; assess use/audit logs, notify appropriate owner, remove from current material and follow approved history/artifact remediation. Removing a secret from the latest commit alone does not invalidate it. Use GHAS secret scanning and push protection plus approved complementary checks; scan results are not proof no secret exists. Agents need no real production credentials.

## 7. Code quality and engineering principles

| Principle | Application |
|---|---|
| Separation of concerns / single responsibility | Focus each function/module: route HTTP, service business, repository data, schemas contracts. |
| SOLID | Focused responsibilities, substitutable implementations, small interfaces, dependence on abstractions where warranted; avoid ceremonial abstraction. |
| DRY | Remove genuine duplicated knowledge, not coincidentally similar code. |
| KISS / YAGNI | Simplest correct implementation; don't build speculative infrastructure or generality. |
| Strong typing | strict TypeScript, Python annotations/type checker, explicit domain types, no unjustified any/ignore. |
| Secure by design / least privilege / fail closed | Validate untrusted data, enforce server-side auth and tenant/object access, deny on missing permission, scope identities. |
| Dependency injection | Inject repository, external client, clock or config to allow isolation and testing. |
| Idempotency / atomic transactions | Prevent duplicate financial effects; explicitly govern concurrency and transaction boundaries. |
| Observability | Structured safe logs, metrics, traces and correlation; no secrets/customer details. |
| Configuration as code | Version non-secret definitions; runtime material injected per environment. |
| API contract first / backward compatibility | Define versioned input/output, status/error and event contracts; validate consumer compatibility. |
| Financial precision and auditability | Decimal or integer minor units with approved rounding/scale/currency policy; immutable auditable records as required, reconciliation, traceability and explicit state transitions. |

Use readable names, small focused functions, explicit input/output contracts, meaningful error types and comments explaining non-obvious intent. Format and lint source and tests (Ruff lint/format for Python, ESLint and Prettier for TypeScript/JavaScript); require zero type/lint errors per existing gates. Prefer clear pure business functions when suitable. Use parameterised queries, validate inputs at boundaries, enforce database constraints; no direct string concatenation of untrusted SQL. Review error paths and safe response types. Use synthetic fixtures and risk-based negative/boundary/concurrency tests. Apply existing BDD/TDD, RED/GREEN/REFACTOR and quality gates; no weakened tests or bypasses.

## 8. Dependency lifecycle and software supply chain

Treat every direct and transitive runtime/dev/test/build dependency, SDK, GitHub Action, base image, scanner, CLI, plugin and MCP integration as a supply-chain component.

1. Before adoption, document need and alternatives. Review official source, publisher/provenance, maintenance cadence, security advisories, license/compatibility, dependency tree, permissions and operational cost. Popularity/stars are a signal only. Human approves additions under repo policy.
2. Python: declare dependencies and tool config in pyproject.toml; use uv add for approved changes, commit uv.lock, use uv sync --locked in CI. Frontend: package.json, pnpm-lock.yaml, pnpm install --frozen-lockfile. Pin runtime versions, verify registries and lockfiles; commit lockfile changes with manifest. Review unexpected transitive changes and install scripts.
3. GitHub Actions: pin reviewed actions to full commit SHAs and restrict workflow permissions; pin container bases by approved digest; maintain/update pins. Avoid unreviewed installers, mutable releases and unnecessary dependencies.
4. Scan continuously: GHAS dependency graph, Dependabot alerts/security updates, dependency review on PRs, CodeQL and secret checks; approved additional filesystem/image/IaC scanners for gaps. Include direct/transitive dependencies, build/runtime images and dev/tooling where practicable; inventory assets not covered automatically. Generate a release SBOM (e.g. CycloneDX or SPDX) with approved tool and link it to artifact digest where relevant. Verify actual feature coverage and results, not assume all ecosystems are covered.
5. Maintain: review dependency alerts promptly and triage by severity, exploitability and exposure; schedule regular update/maintenance review (proposed weekly alerts/updates review and monthly health review). Verify versions, licenses, EOL, orphaned packages, stale pins; remove unused/broken dependencies. Use Dependabot managed update PRs where supported; test every change, including security updates, with full relevant gates.
6. Record remediation in Jira/PR, owner, due date and evidence. Existing policy blocks unapproved blocking findings, proposed high/critical gates and secrets; no alert dismissal or risk acceptance by an agent. Human-approved, documented time-limited exceptions only; review expiry. Do not silently suppress issues.
7. Maintain a dependency/exception inventory, lockfiles, scanner coverage, SBOM and evidence; protect sensitive findings. No real credentials or restricted source in public learning artifacts. Use a clean locked build and promote tested immutable image digests rather than rebuild per environment.

## 9. Release and implementation checklist

- [ ] Jira story and BDD criteria approved; architecture/API/data impacts agreed.
- [ ] Modules/interfaces and data ownership clear; no unnecessary new services/dependencies.
- [ ] RED/GREEN/refactor evidence, unit/coverage, lint/types, integration and relevant contract/E2E/k6 gates pass.
- [ ] Migrations reviewed and tested; credentials scoped and excluded from code/artifacts; security and dependency review passes.
- [ ] Reproducible container builds, GHAS and applicable image/IaC checks, release artifact/ECR digest and pre-prod evidence.
- [ ] Human approval, release and recovery plan; no autonomous deployment. Use same verified artifact digest in production; environment-specific configuration and secrets supplied at runtime. Frontend build-time settings must not accidentally encode environment-specific secrets or prevent artifact promotion.

## 10. Learning sequence

Next: functions, classes, objects, methods and imports; then APIs/REST/OpenAPI, database relationships, identity/authentication/authorisation, error handling/observability, async/queues/events, concurrency/idempotency, quality/refactoring and frontend architecture.

## References

- https://fastapi.tiangolo.com/tutorial/bigger-applications/
- https://alembic.sqlalchemy.org/en/latest/tutorial.html
- https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/HowItWorks.Partitions.html
- https://docs.aws.amazon.com/wellarchitected/latest/framework/sec_identities_secrets.html
- https://docs.aws.amazon.com/secretsmanager/latest/userguide/best-practices.html
- https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-in-aws
- https://docs.github.com/en/code-security
- https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html


## Specification conformance and domain language
Use approved RFC requirements, BR-/INV- IDs, Gherkin and repo glossary/domain model in code and tests. Keep shared contracts explicit (OpenAPI/schema where applicable), define failure and compatibility behaviour, use property-based Hypothesis tests for meaningful Python invariants alongside examples, and trace changed rules/tests in the PR. Review impact on consumers and obtain material changes before implementation. Do not duplicate authoritative business rules into another catalogue. Use existing CI levels and narrowly scoped conformance checks.

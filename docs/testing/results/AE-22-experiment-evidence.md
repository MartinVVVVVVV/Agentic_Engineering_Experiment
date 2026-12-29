# AE-22 experiment evidence

The three scenarios in AE-22 trace to RFC-001 v0.3 REQ-015/016/017 and INV-07. Jira approval 10048 records reviewer scope, the inactivity window, support measurement and reset retention. Local tests ran from the AE-22 worktree on 29 December 2026.

- RED. The three ungranted reviewer cases in `tests/unit/test_audit_access.py` expected 403 and received 404 because the routes had yet to be implemented.
- GREEN. Linux CPython 3.13.18 with locked dependencies passed 154 backend unit tests. Combined statement and branch coverage was 80.12% against the 80% gate. Ruff lint and format passed. The revision timing and customer audit changes required updates to existing test doubles. The retest preserved the assertions for provenance, safe customer lookup responses and one-effect replay.
- Disposable PostgreSQL 17.12 passed all 14 cases in `tests/acceptance/test_workspace_postgres.py` and `tests/acceptance/test_life_release_postgres.py`. AE-22 cases cover reviewer scope, immutable evidence sources, opaque references, sensitive-value exclusion, distinct outcomes, inactivity, replay, timing samples and idempotent support effort.
- Node 24.16.0 and pnpm 12.31.0 passed ESLint, Prettier, type checks, 32 Vitest tests and the Next production build. Line coverage was 98.43% and branch coverage was 88.96%.

The pull request carries exact revision and hosted check evidence. The synthetic performance benchmark belongs to AE-23 and requires the approved D-007 workload.

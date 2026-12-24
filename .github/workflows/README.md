# GitHub Actions (not configured)

Follow docs/engineering/ENGINEERING-STACK.md section 2.7.3 and TOOL-SUPPORT.md section 7. Start with L0 repository validation, GHAS and dependency-review; add L1 actual lint/type/format/unit/coverage/BDD/build per component, L2 integration/Testcontainers, contracts, critical E2E and AI checks when relevant, L3 release/CD and pre-prod validation. Add applicable gates before the first affected story merges. Maintain the gate register in docs/testing/TESTING-STRATEGY.md and protect main with observed required checks. Pin approved action SHAs; least privilege.

ci.yml.template is a deliberately inactive comprehensive reference. Copy only applicable real jobs into reviewed workflow YAML progressively; do not activate unresolved placeholders or dummy pass checks. Required checks missing, cancelled, unexpectedly skipped or failed block merge.

# GitHub Actions (not configured)

Add reviewed CI/CD and applicable GHAS workflow definitions after selecting the
language and locked dependencies. Required checks: lint, type/format if adopted,
unit tests + approved coverage, applicable BDD/integration, build and security.
Add risk-based E2E/k6 and retained test artifacts. Pin approved actions to verified
full commit SHAs; least privilege. Confirm rulesets and entitlements in GitHub.
No workflow YAML is generated until actual commands and checks are known.

ci.yml.template is a deliberately inactive quality workflow. Verify exact pinned action SHA/version, actual checks/scripts, applicability and GHAS settings, then activate via reviewed setup PR. Missing or failed required results block merge. See TOOL-SUPPORT.md.

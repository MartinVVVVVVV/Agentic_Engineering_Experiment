# Practical security setup — public GitHub learning repositories

2026-12-22 | Implementation guide, not proof of configuration

## 1. GitHub first (start here)

In the public repository, navigate to Settings → Security and quality → Advanced Security (labels can vary). Verify:
- Dependency graph, Dependabot alerts and security updates; review version update config separately.
- Secret scanning and repository push protection enabled; verify user-level protection too. Never test by publishing a real credential.
- CodeQL default setup for supported languages; inspect actual results in Security and Actions. If unsupported, choose a reviewed alternative. Advanced setup only for specific build/query requirements.
- Dependency review Action on PRs, with reviewed full commit SHA and approved fail-on-severity policy; it checks introduced dependency changes. Confirm initial successful run.
- Settings → Rules → Rulesets: target main, require PR and actual passing test/security check names; configure **Require code scanning results** and severity in addition to status checks (a scan can complete while findings exist). Enable blocking secrets where available. Avoid impossible approval rules for a solo owner; maintain explicit human merge decision, record the independence limitation. No agent bypass.

Public repositories have access to core GitHub security capabilities without purchasing the private-repo add-ons. Actual permissions/features depend on account, language and repository settings. Never assume defaults are active. See official references.

For step-by-step UI setup and phased activation see TOOL-SUPPORT.md section 7 and ENGINEERING-STACK.md section 2.7.3. Enable repository-level protection at L0; verify actual CodeQL and dependency-review runs as supported languages/dependencies appear, then enforce observed check names and severity rules. AI security features are optional and advisory; confirm their scope and approvals.

## 2. Complementary controls and timing

| Tool | Where/when | Coverage and proposed gate |
|---|---|---|
| Gitleaks CLI | Local staged files before commit; reviewed PR scan and periodic history run | Patterns for secrets; block any finding pending human triage. Complement push protection. |
| CodeQL | PR / protected branch / scheduled default setup | Semantic code vulnerabilities; require results and threshold, not merely successful execution. |
| Dependency review / Dependabot | PR and default branch | Block newly introduced high/critical advisories per approved policy; track existing alerts. |
| Trivy (conditional) | After reviewed binary selection; filesystem before PR, built container image by digest before release; IaC if relevant | Vulnerabilities/misconfiguration; proposed HIGH/CRITICAL block. See advisory below before any use. |
| Syft + Grype (evaluate) | Container build, then SBOM scan | Generate inventory and scan selected immutable artifact, retain safe summary. Alternative to duplicative scanning. |
| OWASP ZAP (evaluate) | Authorised isolated staging only | Dynamic HTTP application checks; baseline before active scanning. |
| Semgrep / Checkov (evaluate) | If demonstrated CodeQL/IaC coverage gap | Additional static analysis, not mandatory by default. |

## 3. Mac examples (only after tool review and approval)

```bash
# Gitleaks: pin/review an approved release first. Homebrew shown as candidate.
brew install gitleaks
gitleaks version
# Stage intended files first; then scan staged changes with redaction.
gitleaks git --staged --redact .
# Scan repository history; do not paste raw findings into public tickets/logs.
gitleaks git --redact .
```

Gitleaks upstream states new releases will focus on security patches; assess maintenance before adopting. Use non-production synthetic fixtures when exercising a failure. If a real credential is found, stop, revoke/rotate if exposed, remove from the working tree, investigate history and misuse, then rescan. Never copy the full secret into a handoff.

**Trivy is not an automatic install.** Aqua's 2026 security advisory documented compromise of binary/container distribution and GitHub Actions. Review the advisory, current release/security history, safe commit and artifact provenance/checksums, including transitive action dependencies, first. Run approved tools in an isolated least-privilege environment without secrets, with approved database downloads. Hold adoption if verification is inadequate. The following are examples for an already approved installed version:

```bash
trivy --version
trivy fs --scanners vuln,misconfig --severity HIGH,CRITICAL --exit-code 1 .
# Scan the exact locally built/promoted image, not a mutable remote latest tag.
trivy image --scanners vuln --severity HIGH,CRITICAL --exit-code 1 "$APPROVED_IMAGE_DIGEST"
```

Exit-code policy matters: a scanner may return success with findings unless configured to enforce a threshold. Record DB freshness, tool version, scope, exit status, findings summary and remediation. A failed scan or stale/unavailable database is not a clean result.

## 4. CI and supply-chain hardening

Separate quality and security jobs on PRs; build artifact only after relevant gates, then scan the immutable artifact before release. Keep checkout/actions/read permissions minimal, no secrets in untrusted fork PRs, do not run untrusted PR code with elevated `pull_request_target` context. Use reviewed full commit SHAs and reviewed exact scanner releases/digests; avoid mutable tags and unreviewed install scripts. Prefer GitHub-hosted ephemeral runners for public PRs. Use read-only permissions, isolated scans; give SARIF upload jobs only the necessary security-events permission where supported. Keep raw results private or sanitised; public repo artifacts/logs are potentially public.

Proposed blocking policy (human to confirm): secrets; high/critical new vulnerabilities, high/critical code findings, required scan failure, high/critical image/IaC findings where applicable. Medium/low findings triaged and prioritised. Exceptions are documented, time-bound, human-approved, reviewed for expiry; do not weaken tests/security configuration. End-to-end remediation loop: finding → assess → Jira ticket → fix/test → scan → human closure.

## 5. Definition of Done for the learning exercise

- [ ] Public repo settings verified and necessary rulesets configured.
- [ ] CodeQL and dependency review actually run on a synthetic PR.
- [ ] Safe fixture demonstrates local scanner failing; remediation and passing rerun recorded. Do not use real secrets.
- [ ] Failed required check cannot merge; no autonomous bypass/alert dismissal.
- [ ] Jira story/security issue links to sanitised PR and CI evidence.
- [ ] Document exact pinned versions/provenance, severity policy, residual risks and approved exceptions.
- [ ] Container/IaC/ZAP only after applicable architecture and tool review.

References:
- https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/enabling-features-for-your-repository/managing-security-and-analysis-settings-for-your-repository
- https://docs.github.com/en/code-security/concepts/code-scanning/setup-types
- https://docs.github.com/en/code-security/concepts/code-scanning/merge-protection
- https://docs.github.com/en/code-security/concepts/supply-chain-security/dependency-review
- https://github.com/gitleaks/gitleaks
- https://github.com/aquasecurity/trivy/security/advisories/GHSA-69fq-xp46-6x23
- https://trivy.dev/

## 6. Security specialist and failed-gate response
See security-engineer.md role spec in standards repo (installed .claude/agents/security-engineer.md), docs/security/THREAT-MODEL.md for flow/STRIDE/threat IDs, control verification and residual risk. Review OWASP ASVS/API/LLM guidance, NIST SSDF, AWS security pillar and organisation controls at applicable versions. GHAS private repository entitlements must be verified. Always triage actual SHA and severity; remediate and rerun required checks, never suppress or dismiss to pass. Secret exposure: contain/revoke/rotate first, investigate and remove per policy. Escalate independently authorised exceptions; no agent unilateral acceptance. TOOL-SUPPORT.md gives setup.

## Security awareness across every engineering role
All agents inherit shared root AGENTS.md and engineering/security standards imported from the approved source. Product Analyst considers classification, privacy and misuse cases; Engineering Lead designs trust boundaries; Developer implements secure code/authorisation; QA challenges negative and abuse cases; DevOps secures CI, IAM, secrets and deployments. Security Engineer provides additional specialist threat modelling and material-risk review; no role delegates away security or accepts residual risk autonomously. Follow ENGINEERING-STACK.md section 2.7.1 for immediate PR remediation versus separate Jira remediation/incident issues; no ticket waives a blocking check.

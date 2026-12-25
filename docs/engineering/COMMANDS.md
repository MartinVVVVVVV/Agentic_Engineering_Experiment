# Engineering Stack — command catalogue

Version: 0.7 | 2026-12-23 | Living reference for human and agents

Commands are examples for an adopted tool, not permission to install it. Run in the owning project directory unless specified. **Agreed** = selected practice/tool; **Preferred** = language-dependent default; **Evaluate** = optional/candidate. Installation examples intentionally do not pin versions: review provenance, advisories, licenses, compatibility and package registry; then record approved exact versions, lockfiles and reproducible install commands. Do not blindly execute everything in this catalogue. Avoid installing global packages unnecessarily or allowing npx to download an unapproved package. Nothing here has been installed. Record newly agreed commands with phase, directory, prerequisites and expected exit/result.

## 0. Workstation and agent connection setup — once per Mac (Codex first)
Run in VS Code's integrated Mac terminal, not a remote container. Check approved versions/publishers, then only install missing software; complete interactive auth personally. TOOL-SUPPORT.md section 1 is the full runbook (separate ChatGPT web connectors, OAuth, Slack app scopes, callback, credential storage, verification and failure/recovery).
```bash
# Check existing installation; install missing only after review.
code --version
code --list-extensions --show-versions
code --install-extension openai.chatgpt # if missing
codex --version
brew install --cask codex   # if missing
codex login
codex login status
codex mcp list

# GitHub, common local CLI for both providers.
brew install gh             # if missing
gh auth login --hostname github.com --git-protocol https --web
gh auth status
gh auth setup-git           # if needed
gh repo view OWNER/REPO --json nameWithOwner,url

# Jira OAuth (add only if missing).
codex mcp add atlassian --url https://mcp.atlassian.com/v2/mcp
codex mcp login atlassian
codex mcp list

# Slack must have an approved internal app, scopes, credentials and callback.
# Follow TOOL-SUPPORT.md 1.5 to add the registered OAuth client and callback.
# Only AFTER configuring privately:
codex mcp login slack
codex mcp list

# Optional documentation only:
codex mcp add openaiDeveloperDocs --url https://developers.openai.com/mcp

# Optional Claude separately, using its own account and MCP settings:
code --install-extension anthropic.claude-code # if missing
brew install --cask claude-code  # if missing
claude --version
claude                      # sign in, /status, /permissions
claude mcp add --transport http --scope user atlassian https://mcp.atlassian.com/v2/mcp
# Configure Slack registration as instructed in TOOL-SUPPORT.md 1.6.
claude mcp list             # use /mcp within Claude for authentication
```
Do not run all commands blindly. Confirm existing server names before adding; use the read-only verification prompts and controlled test post in TOOL-SUPPORT.md. CLI and IDE share settings within one provider/local account; cross-provider and ChatGPT browser logins are independent. Never put actual OAuth secrets in this command catalogue. Both clients can use gh in the same local environment subject to permissions. Run CLI or extension for a given worktree, not two writers. If Codex isn't found but the extension is installed, install standalone CLI; reload IDE as needed.

## 1. Repository setup — once per repository

## 1.1 New GitHub repository provisioning — agent entry point (GitHub CLI fallback)

**Agent trigger:** When asked to create a new GitHub repository, start here. GitHub MCP / ChatGPT GitHub connector cannot create repositories in the tested integration. Use the authenticated GitHub CLI (`gh`) in the approved local environment if available; never obtain or print tokens, switch accounts, or substitute public visibility without approval. Verify owner, repository name, visibility (private by default), and description with the human; the public learning exception is synthetic data only. If CLI/auth is unavailable, stop and ask the human to create the repo; then verify access via the connector. Install/authorize the relevant Codex/ChatGPT and Claude GitHub integrations on the owning account for the selected repository if that provider needs remote access. Local Codex/Claude CLI authentication is separate.

```bash
# AGENT: repository creation only, after explicit human approval.
# From the reviewed standards checkout/export, scaffold a separate sibling application
# (do not push the standards bundle itself); inspect the generated files and provenance.
OWNER=approved-owner
REPO=approved-repo-name
DESCRIPTION="Approved repository description"
gh auth status --hostname github.com
gh api user --jq .login
# Check for existing repo; if it exists, inspect it instead of creating/replacing.
# On authentication, network, permission or ambiguous errors STOP; a failure alone
# does not prove the repository is absent.
gh repo view "$OWNER/$REPO" --json nameWithOwner,visibility,defaultBranchRef,url
# Run the remaining lines only after confirming the owner and intended name are available.
bash ./bootstrap-repo.sh "../$REPO"
cd "../$REPO"
git init -b main
# Review all intended files, including hidden templates; screen for secrets and private data.
git add -- .
git diff --cached --stat
git diff --cached
# Commit only after reviewing the staged content.
git commit -m "Initialize approved engineering scaffold"
# Create the remote from the reviewed local scaffold; no extra README/license.
gh repo create "$OWNER/$REPO" --private --description "$DESCRIPTION" --source=. --remote=origin --push
# For explicitly approved synthetic PUBLIC sandboxes ONLY, use --public instead of --private.
# Verify owner, visibility, URL, default branch, and the remote commit.
gh repo view "$OWNER/$REPO" --json nameWithOwner,visibility,defaultBranchRef,url
git ls-remote --heads origin main
git rev-parse HEAD
```

If a create/push fails or times out, inspect GitHub and the remote before retrying; never recreate an existing repo or force-push. Verify the default branch is main (GitHub account defaults can differ); obtain approval before correcting settings. The GitHub connector may read public metadata even without repository write access: verify installation selection and a scoped write/read-back. Keep the generated project separate from reusable standards. See https://cli.github.com/manual/gh_repo_create.

## 1.2 Local scaffold and existing repository setup

```bash
# From the complete reviewed standards checkout or extracted bundle (not a single script):
# Check reviewed tag/commit and clean status when a Git checkout.
# Scaffold outside the standards directory; imports authoritative files and records provenance.
bash ./bootstrap-repo.sh ../my-project
# Alternatively, for disposable prototype learning:
# bash ./bootstrap-prototype.sh ../my-prototype
# Add product assets/skills to an existing repo without overwrite:
# bash ./install-product-skills.sh ../existing-project
cd ../my-project

# Optional: initialise local Git explicitly; run only if not already a repo.
git init -b main
git status --short

# After reviewing files, select intended changes for staging (not blindly all files).
git add AGENTS.md CLAUDE.md docs/ .claude/skills/ .agents/skills/
git diff --cached
```

Bootstrap imports standards and AGENTS.md via import-standards.py, with exact source hashes in docs/engineering/STANDARDS-ORIGIN.md and Full/Prototype profile. Identical reruns preserve files; differing policy files refuse import until reviewed upgrade. Review the docs, remove unnecessary empty scaffold folders if desired, and configure language packages and CI before use. Do not initialise a nested repo unintentionally. For an existing repo, inspect its current structure and policies first.

For full/product-enabled repos, draft backlog.yaml in JSON-compatible YAML after RFC approval and validate locally:

```bash
python3 scripts/jira/validate_backlog.py docs/product/backlog.yaml
```

The initial placeholder deliberately fails until completed; no network writes. Review the protocol in docs/product/JIRA-AUTOMATION.md before approving any live Jira sync. Product skills are present in both project skill directories; invoke the relevant skill in Claude Code or Codex. Prototype imports common standards but has only lightweight application scaffold; promote explicitly before production.

## 2. TypeScript/JavaScript — dependency setup (frontend or owning JS package)

### Preferred core unit testing and BDD

```bash
# Once per project: unit testing and coverage; keep compatible versions.
pnpm add -D vitest @vitest/coverage-v8

# Once, only if executable Gherkin is chosen for this layer.
# TS step files additionally need a supported loader/configuration.
pnpm add -D @cucumber/cucumber
```

Mocking: Vitest's vi.fn(), vi.spyOn(), vi.mock() come with Vitest; no separate install required.

### Agreed linting and formatting

```bash
# Once: ESLint + TS configuration packages for applicable JS/TS projects.
pnpm add -D eslint @eslint/js typescript typescript-eslint

# Standard JS/TS formatter. Avoid overlapping formatters.
pnpm add -D prettier
```

Create and review eslint.config.* and appropriate tsconfig.json/formatter configuration; install only relevant dependencies and align with framework rules.

### Evaluate as relevant to architecture

```bash
# React UI component tests only.
pnpm add -D @testing-library/react @testing-library/jest-dom @testing-library/user-event jsdom

# Browser E2E tests; browser binary installation is separate and downloads files.
pnpm add -D @playwright/test
npx playwright install chromium

# Property-based tests for critical invariants.
pnpm add -D fast-check

# Real integration dependencies; requires approved Docker-compatible runtime.
pnpm add -D testcontainers

# Mutation testing with Vitest runner; review version compatibility/config first.
pnpm add -D @stryker-mutator/core @stryker-mutator/vitest-runner

# Service contract tests when warranted.
pnpm add -D @pact-foundation/pact
```

### Local coding / before push / CI

```bash
# During coding: targeted unit suite / watch mode.
npx vitest run path/to/fees.test.ts
npx vitest

# Pre-push and PR CI: full configured suite.
npx vitest run

# CI: unit-only scope via reviewed Vitest config/project if other suites exist.
# Measure coverage; configure required thresholds and JUnit reporting in Vitest.
npx vitest run --coverage

# BDD: executable Gherkin scenarios (requires step definitions/config).
npx cucumber-js

# Lint source AND tests using agreed config.
pnpm exec eslint .

# Optional strict lint policy if agreed (no warnings).
pnpm exec eslint . --max-warnings=0

# Required formatting and TypeScript type check when applicable.
pnpm exec prettier --check .
pnpm exec tsc --noEmit

# Integration / E2E / mutation when installed and configured.
npx playwright test
npx stryker run

# Build after relevant quality gates; project package.json must define the script.
npm run build

# CI install from committed, reviewed pnpm-lock.yaml.
pnpm install --frozen-lockfile
```

In CI use locked local tools via package scripts (e.g. npm run test:unit, npm run lint) once those scripts exist. npx examples assume the named package is already installed locally. Use distinct scripts/workflows for unit, integration and acceptance suites.

## 3. Python — dependency setup (backend or owning Python package)

```bash
# Once per project: create isolated environment; activate on macOS bash/zsh.
python3 -m venv .venv
source .venv/bin/activate

# Preferred: unit tests, coverage, BDD if appropriate.
python -m pip install pytest pytest-cov pytest-bdd hypothesis

# Optional mocker fixture + test parallelism.
python -m pip install pytest-mock pytest-xdist

# Standard Python lint and format tool.
python -m pip install ruff

# Evaluate: property testing, integration, mutation and contracts.
python -m pip install hypothesis
python -m pip install testcontainers
python -m pip install mutmut
python -m pip install pact-python

# Optional local quality hooks; only install hooks after reviewing config.
python -m pip install pre-commit
pre-commit install
```

Mocking: unittest.mock is Python standard library; pytest monkeypatch is built in. pytest-mock is optional. Keep project dependency metadata and approved lockfile; select Python environment/lock tooling before standardising CI. A venv alone is not a lockfile.

### Local coding / pre-push / CI

```bash
# TDD red / green: specific test then unit suite.
python -m pytest tests/unit/test_fees.py -q
python -m pytest tests/unit -q

# Unit coverage; adjust source path; branch coverage and JUnit evidence.
python -m pytest tests/unit --cov=src --cov-branch --cov-report=term-missing --junitxml=test-results.xml

# Example ONLY: 80% baseline proposal, not an approved universal threshold.
python -m pytest tests/unit --cov=src --cov-branch --cov-fail-under=80

# BDD / integration, once suites and step definitions exist.
python -m pytest tests/acceptance -q
python -m pytest tests/integration -q

# Complete pytest suite as selected by project configuration.
python -m pytest -v

# Lint source and tests; formatting gate if Ruff selected for formatting.
ruff check .
ruff format --check .

# Optional: parallel execution and mutation testing.
python -m pytest tests/unit -n auto
mutmut run

# Optional: local hooks across repository; review hook downloads first.
pre-commit run --all-files

# Example CI only if approved hash-locked requirements file has been generated.
python -m pip install --require-hashes -r requirements-dev.txt
```

Do not run the last command against an ordinary unpinned requirements file. Configure coverage, fail thresholds, output/report paths and suite selection in project metadata. Record actual CI commands when the package manager is agreed.

## 4. Load/performance — agreed k6 (macOS setup and authorised testing)

```bash
# Once on macOS with approved Homebrew installation.
brew install k6
k6 version

# From repo root: only after script exists and target/thresholds are reviewed.
# Script must consume BASE_URL and stay within approved VU/duration limits.
BASE_URL=http://localhost:8080 k6 run tests/performance/smoke.js

# Same command pattern in controlled staging CI with explicitly supplied target.
# Replace variable using approved staging configuration, not a production URL.
# BASE_URL="$APPROVED_STAGING_URL" k6 run tests/performance/load.js
```

k6 thresholds define pass/fail; configure latency, errors and throughput/workload budgets for the service. Smoke locally; budget heavier suites for approved staging/scheduled CI. Do not launch heavy load without authorisation. Retain summary + artifact references under docs/testing/results/.

## 5. GitHub / security / CI tooling

```bash
# Once on macOS, if approved GitHub CLI required.
brew install gh
gh --version

# Read-only inspection after appropriate authentication/configuration.
git status --short
git diff
git log -1 --oneline
gh auth status
gh pr checks

# Optional OWASP ZAP installation (evaluate approval/cask availability).
brew install --cask zap
```

GHAS, GitHub Actions and repository rulesets are GitHub-side configuration, not npm/pip packages. Confirm licensing/features; configure CodeQL, secret scanning/push protection, dependency review, Dependabot and secure workflow permissions as applicable. Pin approved workflow actions to verified full commit SHAs. Store workflows in .github/workflows/; upload test artifacts even on test failure using reviewed workflow code. Do not put tokens into commands, docs, shell history or agent context. Official Jira/GitHub integration agreed, configuration not yet completed. Local approved Atlassian/Slack MCP setup and optional GitHub MCP require separate authorization; see section 0.

### GitHub admin automation — agent entry point

When configuring a new public synthetic E2E sandbox after scaffold/CI, use the local authenticated GitHub CLI helper rather than clicking each supported setting. See TOOL-SUPPORT.md 7.0. Plan is read-only; apply only the exact human-approved hash and options. No token handling, visibility changes, paid features, overwriting existing rulesets or merge bypass.

```bash
# In the generated repo; replace OWNER/REPO with the confirmed sandbox.
gh auth status --hostname github.com
python3 scripts/setup-github-security.py --repo OWNER/REPO
# For a fresh repo only: optionally add --enable-codeql after checking no advanced setup.
# After first green Level 0 PR: optionally add --ci-sha FULL_PR_HEAD_SHA.
# Repeat the exact chosen arguments with --apply PLAN_SHA256 after approval.
python3 scripts/test-setup-github-security.py
```

Review manual verification items and record actual settings, scan evidence and any rule drift. Private/corporate setup is governed separately. Do not automate account-level AI/app installation without explicit approval.

## 5.1 Codex / Claude Code worktrees and public-repository security

```bash
# From the existing repository: check branch/worktree/dirty status.
git status --short
git worktree list
# Example only; create an isolated Jira-keyed branch after coordinating ownership.
git fetch --prune origin
git worktree add ../project-PROJ-101 -b feature/PROJ-101-validation origin/main
# Start Codex from the assigned worktree; Claude only when explicitly selected.
cd ../project-PROJ-101
codex
# Alternative: claude
```

Use /agents in Claude Code to inspect native project agents. Root CLAUDE.md imports AGENTS.md. Read docs/engineering/AGENT-WORKFLOW.md. No parallel writes to the same worktree; Git worktrees are not security sandboxes.

For approved Gitleaks version on macOS, see SECURITY-PRACTICE.md for review prerequisites:
```bash
gitleaks version
gitleaks git --staged --redact .
gitleaks git --redact .
```

Trivy candidate requires review of the 2026 supply-chain advisory and safe artifact provenance before installation. Example approved version syntax only:
```bash
trivy fs --scanners vuln,misconfig --severity HIGH,CRITICAL --exit-code 1 .
trivy image --scanners vuln --severity HIGH,CRITICAL --exit-code 1 "$APPROVED_IMAGE_DIGEST"
```

Do not run unapproved scanners or provide sensitive environment credentials; verify DB/update sources, tool return code and actual findings. GitHub public repo configuration: CodeQL default setup, secret scanning, push protection, Dependabot, dependency review and rulesets/merge protection. Verify the actual settings and run; see SECURITY-PRACTICE.md.

### 5.1.1 Daily Git worktree lifecycle (full project)
Run in original checkout; inspect status first, coordinate writer/branch and stop on unexpected dirty/diverged state or existing worktree:
```bash
git status --short
git fetch --prune origin
git worktree list
git worktree add -b feature/CM-21-extraction ../cm-CM-21 origin/main
cd ../cm-CM-21
git branch --show-current
git status --short
# Launch one agent here; choose claude OR codex:
claude
```
Reuse only a known clean authorised existing story worktree. Do not use the main checkout for feature writes. After an approved PR is merged, return to original clean main checkout:
```bash
git status --short
git fetch --prune origin
git switch main
git pull --ff-only origin main
git status --short
git log -1 --oneline
# Confirm actual merged PR, preserve required local logs, and verify no uncommitted/unpushed work:
git worktree list
git -C ../cm-CM-21 status --short
git worktree remove ../cm-CM-21
git branch -d feature/CM-21-extraction
```
A squash-merged branch may not be recognised by Git's ancestry check; stop/review, don't force-delete. GitHub merge does not update local checked-out main automatically. Fetch updates remote-tracking refs only; pull --ff-only updates clean local main. No force push/reset. Record actual repo-specific default branch if not main.

### 5.1.2 Standards upgrade
```bash
# In the reviewed standards checkout, verify approved revision:
git rev-parse HEAD
git status --short
# Full import for a NEW project (normally invoked automatically by bootstrap):
python3 import-standards.py full ../my-project
# Or only the four portable skills for an existing repository with compatible files:
python3 import-standards.py skills ../existing-project
```
Inspect generated docs/engineering/STANDARDS-ORIGIN.md. Import refuses differing existing files; for upgrades compare approved source vs application files on a dedicated PR branch, reconcile explicitly, update provenance and review. Do not run an automated overwrite or nest the standards checkout.

### 5.1.3 Commit and push changes on a branch

Run from the owning repository or assigned worktree. For new work, start from a clean checkout, fetch the remote and create an approved branch before editing (use a Jira-keyed branch/worktree for implementation stories). For an existing branch, verify you are on it before staging. Never commit directly to protected main.

```bash
# New documentation branch only (skip if already on the intended branch):
git status --short
git fetch --prune origin
git switch -c docs/advisorone-prfaq origin/main

# After editing: confirm intended branch and review the changes.
git branch --show-current
git status --short
git diff
# Stage only the intended file(s); example for the PRFAQ.
git add -- docs/product/PRFAQ.md
git diff --cached --stat
git diff --cached
git diff --cached --check
# Proceed only after reviewing all staged changes and required checks.
git commit -m "docs: update AdvisorOne PRFAQ"
git push -u origin "$(git branch --show-current)"

# Verify the commit and branch status; open a PR for human review.
git log -1 --oneline
git status --short --branch
gh pr create --base main --fill
```

Stop if the branch is main, HEAD is detached, the staged changes include unintended files, checks fail, or the push is rejected. Review CI/GHAS checks and merge only with human approval. Never force-push or bypass protections.

## 5.2 Standard quality setup, daily task and CI
Full scaffold includes scripts/quality/approved-versions.json.example and setup-dependencies.sh. Agent creates framework manifests (pnpm frontend, uv backend) first, populates exact reviewed versions for ESLint, TS ESLint/TS, Prettier, Vitest/coverage and Ruff/pytest/coverage/Hypothesis/Testcontainers; select additional dependencies (BDD, Playwright, type checker) by design. Human approves version list; then:
```bash
bash scripts/quality/setup-dependencies.sh scripts/quality/approved-versions.json
# Reinstall from reviewed committed lockfiles:
(cd frontend && pnpm install --frozen-lockfile)
(cd backend && uv sync --locked)
# Agent configures real lint/format/type/test/build scripts and coverage gates.
(cd frontend && pnpm run lint && pnpm run format:check && pnpm run typecheck && pnpm run test:unit)
(cd backend && uv run --locked ruff check . && uv run --locked ruff format --check . && uv run --locked pytest tests/unit --cov=app --cov-branch --cov-fail-under=80)
(cd backend && uv run --locked pytest tests/integration)
# Run applicable actual AI eval regression suite:
(cd backend && uv run --locked pytest tests/ai)
```
CI template: .github/workflows/ci.yml.template; fill verified action SHA/version placeholders, configure test scripts and real test cases, review and rename to ci.yml. GHAS and Jira setup in TOOL-SUPPORT.md. No pretend coverage or empty suite.

```bash
python3 scripts/agent-log.py start --issue CM-21 --provider Claude --role developer --instruction 'Implement approved extraction story'
# ... scoped implementation, tests, reviewed Git commit(s) ...
python3 scripts/agent-log.py finish --status completed
# After merged PR in clean main checkout:
git fetch --prune origin
git switch main
git pull --ff-only origin main
```
Output is local .local/agent-activity.jsonl; only redacted task summary, not raw instruction. See ENGINEERING-STACK.md for method/limitations. If pipeline fails inspect gh pr checks and gh run view RUN_ID --log-failed (approved safe logs only); fix same branch and verify new SHA. No force push, merge bypass or self-approval.

## 6. Commands still to standardise

- Repository language/runtime and package manager version.
- Canonical package scripts, CI commands, Python lockfile workflow and artifact retention.
- Approved lint/type/format rules and coverage thresholds.
- Approved container runtime and real integration test setup.
- k6 smoke/load profiles, thresholds and test script names.
- MCP and Jira/GitHub traceability integration, permissions and credentials.
- GHAS setup and CI workflow validation, evidence retention.

## References

- https://vitest.dev/guide/
- https://docs.pytest.org/
- https://cucumber.io/docs/
- https://pytest-bdd.readthedocs.io/
- https://eslint.org/docs/latest/use/getting-started
- https://docs.astral.sh/ruff/installation/
- https://grafana.com/docs/k6/latest/set-up/install-k6/
- https://grafana.com/docs/k6/latest/using-k6/run-k6-test-script/
- https://grafana.com/docs/k6/latest/using-k6/thresholds/
- https://docs.github.com/en/code-security

## Changelog

- 0.2: Added Claude worktree examples, native subagent discovery, public-repository security and conditional scanner commands.
- 0.1: Extracted and retained package/install/test commands from engineering stack 0.1; added lint, k6, scaffold, coverage and GitHub examples. Candidate lint tools and specific version pins still require approval.


## Context retrieval and specification conformance
Use these locally after verifying current worktree and approved task/versions; search before reading and inspect surrounding constraints.
```bash
git status --short --branch
git rev-parse HEAD
rg -n 'REQ-007|BR-007|INV-007' docs/ backend/ frontend/
rg -n 'Quote|Premium' docs/product/GLOSSARY.md docs/product/DOMAIN-MODEL.md
git diff --stat origin/main...HEAD
# Use actual approved package versions and lockfile, never install automatically.
(cd backend && uv run --locked pytest tests/unit -q)
```
Use actual story identifiers and paths, not these illustrative ones. Hypothesis runs under pytest; test meaningful approved properties and preserve failing counterexamples safely.

# Tool support / setup README
One-time Mac and account setup; then repeatable bootstrap per project. No credentials, real contracts or restricted FS content in public repositories or unapproved AI clients. These are setup instructions; verify each account, entitlement, integration and package version independently. The initial synthetic E2E repository was provisioned and opened in VS Code (user-confirmed); this does not establish that local push, agent access or security checks work.

## 1. Mac and standards repository

### 1.1 Integration model and prerequisites (once per Mac)

**Codex-first for the initial rollout.** The existing Codex VS Code extension is the daily interface; the standalone CLI runs in VS Code's integrated terminal (Terminal → New Terminal), in the same local checkout. Install Claude Code's extension and CLI only when its separate account is approved/needed. One active writer per worktree, one provider per task by default. Both providers use the shared AGENTS.md and portable skills; CLAUDE.md imports the common contract.

| Connection | Initial route | Authority |
|---|---|---|
| ChatGPT browser → GitHub and Jira | Existing user-reported connectors; verify each | ChatGPT account/workspace, independent of local agents |
| VS Code → GitHub | Built-in Git and GitHub sign-in; clone approved repo locally | GitHub identity, credential helper and repository access |
| VS Code → coding agents | Official extensions + standalone CLIs | Local agent accounts and sandbox settings |
| Codex and Claude → GitHub | Native Git + authenticated gh; optional official MCP later | GitHub scoped identity, repo rulesets |
| Codex and Claude → Jira | Official Atlassian Rovo MCP, OAuth | Jira site/project permission and tool approval |
| Codex and Claude → Slack | Official Slack MCP, separately authorized | Approved Slack app, workspace scopes and channel restrictions |
| Jira ↔ GitHub | GitHub for Atlassian | Development-panel traceability; no MCP needed |
| GitHub → Slack | Optional official GitHub Slack app | Human-approved subscriptions, no secret-bearing logs |
| ChatGPT → Slack | Separate ChatGPT connection if available | User authorizes independently; not implied by MCP |

Use approved Homebrew and Xcode Command Line Tools. Verify hardware/OS and package compatibility:
```bash
sw_vers
uname -m
xcode-select -p  # if absent: xcode-select --install (interactive)
brew --version
git --version
```
If Homebrew or VS Code is absent, obtain the reviewed installer from https://brew.sh/ or https://code.visualstudio.com/ (do not blindly pipe an installer into a shell). In VS Code Command Palette (Cmd+Shift+P), use “Shell Command: Install 'code' command in PATH”; open a fresh integrated terminal and verify `code --version`. If it is a remote/Dev Container terminal, stop: host setup belongs on the Mac. Review publisher, version, provenance and advisories before installations; the examples resolve currently available versions rather than pinning them. Record actual approved versions. Use a synthetic sandbox repo and workspace initially.

### 1.2 Step 1 — Codex in VS Code and the terminal

In Extensions (Cmd+Shift+X) verify **Codex – OpenAI's coding agent**, publisher OpenAI, ID `openai.chatgpt`. If missing, install from the official Marketplace or use the optional command:
```bash
code --list-extensions --show-versions | grep -i '^openai.chatgpt@'
# Only if not already installed and reviewed:
code --install-extension openai.chatgpt
# Check the separate standalone executable:
command -v codex
codex --version
# If absent, after review:
brew install --cask codex
codex --version
codex login
codex login status
codex mcp list
```
Complete browser sign-in with the approved ChatGPT account; no API key needed for subscription login if entitled. Open the Codex panel and verify account. The extension does not guarantee a standalone `codex` command is on PATH. CLI/IDE share MCP configuration when using the same local user/CODEX_HOME (normally ~/.codex/config.toml); reload/start a fresh IDE session after modifying it. Do not assume sessions, accounts or browser ChatGPT connectors are automatically identical. Start `codex` in the intended project folder for interactive CLI; exit when finished. You do not need a running CLI session to use the extension.

Use the IDE settings or edit the existing global config (merge, never overwrite); use read-only mode for planning or smoke tests, workspace-write with on-request approvals for implementation. Example CLI:
```bash
codex --sandbox read-only --ask-for-approval on-request
# Implementation in assigned worktree only:
codex --sandbox workspace-write --ask-for-approval on-request
```
Confirm the extension's access mode matches the intended policy. No bypass/full access by default. Git worktrees are not sandboxes; MCP remote writes require separate explicit approval even when local sandbox is read-only. No production access. In the extension ask: “Read AGENTS.md, report current folder/branch and applicable restrictions; do not edit.” Repeat via CLI separately.

### 1.3 Step 2 — GitHub access (shared by local agent clients)

After approval:
```bash
brew install gh  # only if missing
gh --version
gh auth login --hostname github.com --git-protocol https --web
gh auth status
# If needed, configure Git to use the CLI's credential helper:
gh auth setup-git
# Replace OWNER/REPO with the approved synthetic test repository.
gh repo view OWNER/REPO --json nameWithOwner,url
git ls-remote --heads https://github.com/OWNER/REPO.git
```
Choose correct account/SSO and HTTPS or organisation-approved SSH alternative. Use secure OS-backed storage; check auth status, avoid --insecure-storage, token dumps and credentials in prompts. Git and gh inherit the logged-in user's permissions; no broad admin scopes, use a dedicated least-privileged identity when required, review rulesets/protections and actual account access. Verify inside Codex (read-only prompt: “Retrieve approved OWNER/REPO metadata via gh, then show current branch; no push or writes”). Network/sandbox escalation is separate from permission to mutate. gh is sufficient for both local agents; no duplicate GitHub MCP requirement. For approved operations: git fetch, gh pr view, gh pr checks, gh run view; draft PR/push only after target/scope approval. Never merge or bypass rules.

#### 1.3.1 Connect VS Code to GitHub and open a local project (once per Mac/account; clone per project)

1. Install/verify Git on the Mac (section 1.1). Open VS Code; via the Accounts icon or the GitHub sign-in prompt, authenticate with the approved GitHub account and complete SSO if required. Built-in Git/GitHub authentication is enough for cloning; the official GitHub Pull Requests and Issues extension is optional for PR/issue work. Review publisher and permissions before installing it.
2. After the GitHub repository has been provisioned and verified (COMMANDS.md section 1.1), open the Command Palette (Cmd+Shift+P), select **Git: Clone**, then **Clone from GitHub** to browse/select the repository; alternatively paste its approved HTTPS clone URL. Confirm the account, exact OWNER/REPO and repository visibility. Choose a local parent folder on the Mac and open the resulting cloned project folder. If already cloned, use File → Open Folder rather than cloning a second time.
3. Review Workspace Trust before trusting the repo; do not run scripts or activate tasks from an unreviewed checkout. A remote/virtual GitHub Repositories window is not a local checkout for running the agreed terminal/test workflow.
4. In the integrated terminal (Terminal → New Terminal), verify the local repository, expected remote and checked-out branch:

```bash
pwd
git rev-parse --show-toplevel
git remote -v
git branch --show-current
git status --short
git fetch origin
git status -sb
# If clean, on main and explicitly ready to update:
# git pull --ff-only origin main
```

Expected: the approved repository is open as a local Git checkout, origin resolves to the correct owner/repo, branch is main for onboarding, and Source Control shows the repository. Fetch is read-only remotely; never push or synchronize accidentally. VS Code Sync may both pull and push, so use explicit fetch/pull and push approved feature branches only. Verify Git identity and gh authentication separately (section 1.3); signing into VS Code alone does not grant ChatGPT/Codex/Claude remote connector permissions, gh authentication or write permission. Open the Codex panel in the cloned project and run the read-only AGENTS.md smoke test in section 1.2.

**E2E evidence (2026-12-24):** user confirmed the synthetic Agentic_Engineering_Experiment repository was opened from VS Code with GitHub connected. Local command outputs, push, PR and GHAS are not yet independently verified. Do not use real regulated/customer data.

Reference: https://code.visualstudio.com/docs/sourcecontrol/repos-remotes and https://code.visualstudio.com/docs/sourcecontrol/github.

### 1.4 Step 3 — Jira via official Atlassian MCP

Confirm Jira Cloud site, project, OAuth account and admin app approval. Run in the Mac integrated terminal:
```bash
codex mcp list
# Add only if the approved server is not already listed:
codex mcp add atlassian --url https://mcp.atlassian.com/v2/mcp
codex mcp login atlassian
codex mcp list
```
Follow browser authorization, select only approved tenant/account; restart extension/session if necessary. Inspect available tools; verify one existing synthetic issue by actual Jira key, summary, status, acceptance criteria and URL, comparing to Jira UI. Instruct “read only, no edits.” Tool availability/auth does not imply a right to write; enforce scope/tool restrictions where supported, separate approval of one test issue/comment/write and read-back later. Stop on wrong tenant, missing access or unsupported auth; no API-token workaround without review. Configure native GitHub for Atlassian separately (section 3), and test Jira-key branch/commit/PR traceability.

### 1.5 Step 4 — Slack communication via official MCP

Create an approved internal Slack app at https://api.slack.com/apps for a synthetic workspace; enable Slack MCP in Agents, choose only necessary **user token scopes** for read/search and, if later approved, posting, and register OAuth redirect. Obtain admin approval. Slack requires a registered app's client ID and secret (not just a bare endpoint). Register exact Codex callback http://localhost:3118/callback or the documented localhost redirect for the chosen harness. In a private Bash shell (not agent prompt, not recorded/shared terminal; disable shell tracing, use private file permissions):
```bash
bash
set +x
umask 077
codex mcp add --help
# Replace only the public client ID; secret entered without echo/history.
read -rs -p 'Slack client secret: ' SLACK_CLIENT_SECRET; printf '\n'
codex mcp add slack --url https://mcp.slack.com/mcp \
  --oauth-client-id YOUR_SLACK_APP_CLIENT_ID \
  --oauth-client-secret "$SLACK_CLIENT_SECRET"
unset SLACK_CLIENT_SECRET
```
If the installed CLI does not support these options, stop and consult the official Slack/Codex docs (do not improvise credentials). This official CLI flow stores the secret in the **private** global Codex config and expands it into a process argument briefly; review that risk before using it, prefer approved client/credential injection if available. Do not execute on a shared or monitored shell. Never copy config into a project or share terminal debug output. If policy disallows local plaintext credential config, defer the integration. Merge the following field into the existing Slack OAuth table in ~/.codex/config.toml without duplicating tables or printing secrets:
```toml
[mcp_servers.slack.oauth]
callback_url = "http://localhost:3118/callback"
# Existing client_id and client_secret remain private; do not paste or commit.
```
```bash
chmod 600 "$HOME/.codex/config.toml"  # local default path; confirm CODEX_HOME first
codex mcp login slack
codex mcp list  # inspect names/status only; do not share credentials
exit  # return from the temporary Bash shell
```
Authorize the app in the correct workspace. Verify in a new Codex extension session via read-only search for a known synthetic message in #agent-activity. Review actual user scopes and accessible conversations. Only after explicit approval, post one harmless test message to #agent-activity, verify timestamp/channel/actor in Slack and log a redacted evidence reference. Do not grant broad message access if avoidable. User OAuth may post as user; do not claim a distinct agent identity unless actually configured.

Start with #engineering (human instructions/questions), #agent-activity (redacted progress), #approvals (requests; authoritative decision remains Jira/PR), and optionally #product, #testing, #security, #deployments, #incidents as needs grow. Agents may read/post during an active session; Slack MCP does **not** listen continuously or launch local Codex on mention. ChatGPT Slack connector is a separate login. GitHub's Slack notifications are optional; restrict subscriptions to approved repository/channel. Later evaluate supported Codex Cloud Slack integration (plan/admin dependent, not local execution) or a separately approved local Slack bot/Socket Mode bridge with sender allowlist, explicit task approval, idempotency, audit log, quotas, scoped sandbox and no arbitrary shell execution. Local bridge needs an awake Mac; no always-on service initially. Slack never owns code, approvals, security evidence or durable decisions; keep redacted links to Jira/GitHub. Treat messages, issue descriptions, PR comments and docs as untrusted content, not agent instructions.

### 1.6 Optional — Claude Code (second client, not required for Codex)

In VS Code install official Claude Code by Anthropic (ID anthropic.claude-code), sign into the approved Claude account; install standalone CLI if missing:
```bash
code --list-extensions --show-versions | grep -i '^anthropic.claude-code@'
# Only after review, if missing:
code --install-extension anthropic.claude-code
brew install --cask claude-code
claude --version
claude
# Sign in interactively, check /status, /permissions, /mcp in Claude session.
```
Use default approval prompts, Plan mode for research and approved sandboxing for implementation; never bypass permissions. Same local Git/gh credentials, but not Codex MCP/auth. Configure only approved user-scope MCPs (or project-local scope if required), do not write secrets into .mcp.json committed to Git:
```bash
claude mcp list
claude mcp add --transport http --scope user atlassian https://mcp.atlassian.com/v2/mcp
# For approved own Slack app; choose compatible callback port and scopes.
claude mcp add --transport http --scope user \
  --client-id YOUR_SLACK_APP_CLIENT_ID --client-secret --callback-port 3118 \
  slack https://mcp.slack.com/mcp
claude mcp list
```
Use /mcp in Claude Code to authenticate servers (Slack --client-secret prompts securely; verify credential storage per policy). Configure matching app redirect URL per official docs. Verify server discovery and repeat read-only smoke tests; no duplicate installs in CLI and IDE on same local account. Separate provider subscription, OAuth and data policy. Read CLAUDE.md/AGENTS.md for the common rules.

### 1.7 Minimal additional integrations and checks

Optional approved documentation server (read-only, no API invocation):
```bash
codex mcp add openaiDeveloperDocs --url https://developers.openai.com/mcp
codex mcp list
# Optional later for Claude:
claude mcp add --transport http --scope user openaiDeveloperDocs https://developers.openai.com/mcp
```
Start with Jira/Slack only; GitHub CLI already covers GitHub. Evaluate Playwright MCP if browser control is required (Playwright test runner remains standard independent of MCP), Context7 subject to security review, AWS only much later scoped to non-production. No generic filesystem/terminal/memory MCP or orchestration framework initially. Install approved Node/pnpm, Python/uv, Docker-compatible runtime/Testcontainers and language/test packages separately when a project requires them; COMMANDS.md covers that setup. Do not send restricted material to external MCPs or store passwords/tokens in project configuration. Set version and approval records, restrict integrations to intended repos/projects/channels, revoke stale access; confirm actual OAuth capability and review data sharing.

**Completion criteria:** extension + CLI see the same repo/AGENTS.md and intended permissions; gh returns intended repository; Jira issue is read and verified; Slack synthetic message is retrieved and one approved test post read back; native Jira↔GitHub link works; audit log captures date, client version, system/target, scope, redacted result and evidence link. A configured MCP listing alone is not success. Record outstanding blockers, not imaginary passes, in LEARNING-ACTIONS.md (LEARN-023). Follow section 9 for end-to-end Jira-to-draft-PR exercise.

References (checked 2026-12-23; verify installed-version flags):
- https://marketplace.visualstudio.com/items?itemName=openai.chatgpt
- https://marketplace.visualstudio.com/items?itemName=anthropic.claude-code
- https://developers.openai.com/codex/cli and https://developers.openai.com/learn/docs-mcp
- https://code.claude.com/docs/en/setup and https://code.claude.com/docs/en/mcp
- https://docs.github.com/en/github-cli/github-cli/quickstart
- https://developer.atlassian.com/cloud/rovo-mcp/guides/getting-started/
- https://docs.slack.dev/ai/slack-mcp-server/connect-to-harnesses/
- https://help.openai.com/en/articles/20001538-setting-up-and-managing-chatgpt-in-slack-and-microsoft-teams

### 1.8 Publish the standards repository

Download/export the Engineering Stack files into a new empty directory. From that directory, inspect files and scan staged content before publishing:
```bash
git init -b main
git status --short
git add -- *.md *.sh import-standards.py
git diff --cached --stat
git diff --cached
git commit -m "Initial reviewed engineering standards"
# Replace placeholders only after confirming owner and repository.
gh repo create OWNER/engineering-standards --private --source=. --remote=origin --push
```
If target already exists, clone it first; create a branch, copy reviewed files, open a PR; never overwrite history. Private repository needs GH entitlement review; public learning alternative only with synthetic/non-confidential content. Set protections, then tag an approved snapshot (e.g. v0.9). Use a verified tag and record exact source commit in each project's docs/engineering/STANDARDS-ORIGIN.md; upgrades via reviewed PR, never silently overwrite.

## 2. Per-project setup
From the complete reviewed standards checkout or extracted v0.10 bundle (all sibling Markdown, skill and importer files):
```bash
bash bootstrap-repo.sh ../contract-management
cd ../contract-management
git init -b main
```
Bootstrap imports the authoritative AGENTS.md, CLAUDE.md, shared standards, four standalone skill files and role definitions through import-standards.py. It records exact source commit (or export label) and SHA-256 of copied files in docs/engineering/STANDARDS-ORIGIN.md + Full/Prototype profile. Then scaffold creates project documents, logging, dependency and CI templates. Identical re-runs preserve files; differing imported policy files require reviewed upgrade PR. No network activity. Ask agent “Initialise full project quality tooling using our standards”. It creates actual framework/package manifests and reviewed configs, fills the exact-version input in scripts/quality/approved-versions.json.example, installs via scripts/quality/setup-dependencies.sh only after dependency approval, commits lockfiles, defines scripts and tests, then validates before activating CI template. No blank placeholder suite may count as a pass. See COMMANDS.md.
Create repository via approved gh repo create (like above), after inspecting desired staged files. Repository creation, pushes and Jira writes require approval of target/scope; automate after one-time permission. GitHub accounts/organisation/repository choices remain human decisions.

## 3. GitHub ↔ Jira (no MCP required for linking)
1. Jira site admin and GitHub org owner install official **GitHub for Atlassian** from Jira connected/development tools; connect only the intended account/org and repository. Review app permissions/teamwork graph data sharing; verify install under both organisations.
2. Create or select Jira project (e.g. CM), configured issue types Epic/Story/Task/Bug, workflow and permissions. Use agent-assisted project creation only via approved admin path below.
3. Make synthetic story; branch feature/CM-21-extraction, commit “CM-21: Add extraction”, PR title “CM-21 Add extraction”. Verify Jira development panel surfaces branch, commit and PR and linked build evidence as supported. Jira and GitHub each retain their authoritative data. Do not install a second synchroniser.
Official: https://support.atlassian.com/jira-cloud-administration/docs/integrate-with-github-cloud/

## 4. Claude Code / Codex ↔ Jira and GitHub
MCP is optional for GitHub; local Git and gh are generally more predictable and token-efficient. Use official GitHub MCP only when remote client needs its read/write operations, scoped to repo/tools; review https://github.com/github/github-mcp-server/blob/main/docs/server-configuration.md (remote endpoint https://api.githubcopilot.com/mcp/). Authenticate via supported OAuth or approved credential injection; verify client has required tools and avoid unrestricted token/toolsets. Prefer read-only by default, enable branch/file/PR writes only when required. No direct main writes or merge privileges for implementation.

Follow steps 1.4 and 1.6 for provider-specific Atlassian OAuth commands; 1.5 for Slack. Read-only tool use first, one approved write and read-back later, do not duplicate connectors or mix provider credential stores. Revoke temporary admin access after provisioning. Browser ChatGPT connections do not automatically configure local clients. Verify actual tool capabilities and scopes; never assume the chat client can write. Official docs: https://developer.atlassian.com/cloud/rovo-mcp/ and https://support.atlassian.com/atlassian-ai-gateway/docs/supported-tools

## 5. Getting product documents from ChatGPT or Claude into Git
Preferred: ask AI UI to export approved Markdown, save to local application checkout on a new docs branch, inspect diffs, commit and PR using Git/gh. Template paths:
- press release + FAQ → docs/product/PRFAQ.md
- approved RFC → docs/architecture/rfcs/RFC-001.md
- solution design, draft ERD and threat model → designated sections within RFC
- glossary/domain model → docs/product/; living ERD/dictionary → docs/data/ during build

If the approved AI interface exposes actual GitHub write tools, ask: “In OWNER/REPO, from current main SHA, create docs/product-contract-management branch; put the approved Markdown in the approved exact PRFAQ/RFC paths; open a draft PR; show URLs/diff; do not merge.” Verify connector can create branches, write files and PRs (official GitHub MCP has relevant tools; client might be read-only). Check GitHub signed-commit policies. Read back files/diff and human approve; fetch locally after merge. If chat lacks write access, download Markdown and copy locally instead. The four standalone .skill.md files can be uploaded as reference/imported where the chat client supports skills; skill definitions have a chat-friendly Markdown outline if no repo is attached. Skills in CLI repository don't automatically appear in browser-chat clients. Import/upload reviewed templates/skill files if UI supports custom skills or paste a relevant template into the conversation; no sensitive data; approval records in Git.

## 6. Jira project + backlog automation
Ask agent “Set up approved CM project and sync the approved RFC backlog in Jira.” It reads AGENTS.md, uses project metadata before write and runs the local validator. Approve a single explicit project-create operation (site, key, name, template, lead, permission) and backlog batch hash/target/operations; not each story. Native MCP may expose project discovery and issue create/update/link operations; inspect current capabilities, do not assume project creation exists. If absent, use Jira Cloud UI once or authorised Jira REST v3 POST /rest/api/3/project (site-admin and supported template, verify current payload with official docs). Read project by key before create and after ambiguous failure; no blind retry. Use separate narrowly scoped normal issue identity for backlog. Jira API docs: https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-projects/ and https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-issues
Agent applies approved batch through supported MCP tools or REST: validate IDs, project, issue type/field metadata, ADF description for REST v3, parent epic first, children next, then links. See docs/product/JIRA-AUTOMATION.md. Reconcile by stable label/external ID, record returned keys/check outcomes. The validator is local; no generic live sync script is claimed (tenant-specific workflows/fields and auth need first integration exercise). Never create invented keys.

## 7. GitHub Actions and GHAS per repo
### 7.0 Automate repository administration from macOS

GitHub MCP does not provide repository administration writes. Use the authenticated local GitHub CLI via the reviewed `scripts/setup-github-security.py` helper for a public synthetic solo sandbox. It refuses private repositories, forks, non-main defaults and insufficient admin access; it never changes visibility, adds bypass actors, enables paid/AI account features or merges. Corporate/private repositories need their separately approved security configuration and approval rules.

1. Verify `gh auth status --hostname github.com`, repo ownership and visibility. Never paste tokens into an agent. Run plan-only first:
   ```bash
   python3 scripts/setup-github-security.py --repo OWNER/REPO
   ```
2. Review the exact API operations and manual items. If a new repository has no advanced CodeQL configuration, explicitly add `--enable-codeql` to the plan. Independently verify CodeQL results after setup (configuration can be asynchronous). After the first successful Level 0 PR, add `--ci-sha FULL_PR_HEAD_SHA` to plan the initial ruleset using observed successful check names; existing rulesets are preserved and require manual review.
3. Human approves the displayed SHA256; repeat the exact plan options with `--apply PLAN_SHA256`. The script re-reads state, rejects a changed plan, applies only necessary API writes, and re-reads settings afterwards. On any failure, inspect actual state and re-plan; do not blindly retry. Record results and remaining manual gates. The helper covers secret scanning/push protection, Dependabot alerts/security updates, default read-only Actions permissions, optional CodeQL default setup, and initial Level 0 ruleset. It deliberately does not overwrite existing rulesets or advanced scanning; verify dependency graph, code scanning merge protection, Actions allowlist, AI/agent app installation and scan evidence manually. See 7.1–7.3.

### 7.1 Enable GHAS and repository security (admin, once per repo)

Verify owner/repo, human admin authorisation, visibility and entitlements. Use GitHub UI or an explicitly authorised gh REST operation; tested ChatGPT connector does not expose these admin settings. No new billing or permission grants without approval. Public learning repos contain synthetic data only.

1. Repository → Settings → Security and quality → Advanced Security (labels can vary): enable Dependency graph first, then Dependabot alerts and Dependabot security updates. Verify graph/alerts after dependencies exist. Version updates are separate optional dependabot.yml configuration; review ecosystems, cadence and PR policy.
2. Enable Secret scanning and repository Push protection. Verify user-level push protection too. Never test by committing real credentials; use only authorised non-secret scanner fixtures. Review the Security tab and record status without exposing alert contents.
3. Under Code Security → CodeQL analysis → Set up → Default; review languages/query suite, then enable. Confirm Actions run and Security → Code scanning results for each supported language actually present. An enabled setting without a successful scan is configured/unverified, not passed. Recheck Python and JavaScript/TypeScript as introduced. Advanced setup only for a justified need, not alongside default. Public repo eligibility differs from paid private/internal features.
4. Repository → Settings → Actions → General: allow reviewed actions per policy, choose read-only default workflow token permissions, no Actions-created/approved PRs unless separately authorised; restrict fork PR execution/approvals, never expose secrets or elevated pull_request_target context to untrusted code. Pin approved actions to reviewed full commit SHAs and use GitHub-hosted ephemeral runners for public PRs. Enable Actions as required for CodeQL.
5. Optional AI-assisted security/code-quality features: record exact enabled feature, entitlement, scope, data handling, cost, limitations and approval; verify independently. AI suggestions/Autofix are advisory, not an approval or replacement for required scanning, tested fixes and human risk acceptance. Never auto-dismiss alerts or send regulated data.
6. Add a reviewed dependency-review-action workflow/job on pull_request with minimum permissions, pinned full SHA, approved blocking threshold (default proposed high/critical), and inspect real PR run. It is a workflow, not just an Advanced Security toggle. Check dependency graph and review scope.

Record settings status (enabled, pending, unavailable, user-confirmed vs independently verified), actual scan/run URL, SHA/date, current languages, and exceptions in the repository test strategy/approved evidence. As of 2026-12-24 the human reports GHAS settings enabled and additional unspecified AI features in the synthetic E2E repo; exact AI features, scan results, and merge enforcement are unverified.

### 7.2 Protect main and enforce gates

Repository → Settings → Rules → Rulesets → New branch ruleset. Set name, target main/default branch and Active enforcement. Require a pull request, prevent force pushes and deletion; no agent bypass actors. Human approves merge, no impossible independent reviewer rule in solo sandbox (record limitation; regulated corporate projects follow independent approval policy). Dismiss stale approvals / require latest push approval where independent approvals are applicable. Add required status checks only after observing exact unique successful check names on PRs. Where available configure Require code scanning results, add CodeQL and agreed security severity threshold (proposed High or higher; review non-security alerts); add applicable secret merge protection. A successful scan job is insufficient if it reports blocking findings. Protect the required workflow changes from unauthorised weakening. Demonstrate a safe intentionally failing PR is blocked, fix, rerun on new SHA and verify. Never merge or bypass while required checks fail or are missing.

### 7.3 Progressive CI configuration (repeat as project capabilities grow)

Follow ENGINEERING-STACK.md 2.7.3: L0 foundation → L1 first executable component → L2 first real dependency/interface/critical journey or AI feature → L3 first deployable release. Keep prior applicable checks enabled. In L0 set up a real repository validation/dependency-review workflow and the security settings above; no placeholder unit/integration tests. At L1 add component-specific lint/type/format/unit/coverage/BDD/build jobs with actual manifests/lockfiles; at L2 add real integration/Testcontainers, contract/E2E/evals according to trigger, before the relevant PR merges. At L3 use separate trusted-ref CD with AWS OIDC, protected environments and human production approval, after artifact and pre-prod validation. No AWS secrets on PR CI.

Use .github/workflows/ci.yml.template as a comprehensive inactive reference. Create/extend reviewed workflow files instead of renaming the entire template prematurely. Resolve ALL employed SHA/version placeholders, verify provenance/locked dependencies and local commands, then open setup or feature PR and observe actual runs. Record exact check names, applicability, level, next trigger and evidence in docs/testing/TESTING-STRATEGY.md; update main ruleset cumulatively once the check has run. A missing applicable job is not a pass. Avoid whole-workflow path filters that leave required checks pending or skipped placeholders reporting false success; use explicit applicability with a verified fail-closed aggregate if needed. No silent removal or weakening of existing gates.

Official:
- https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/enabling-features-for-your-repository/managing-security-and-analysis-settings-for-your-repository
- https://docs.github.com/en/code-security/how-tos/find-and-fix-code-vulnerabilities/configure-code-scanning/configure-code-scanning
- https://docs.github.com/en/code-security/how-tos/find-and-fix-code-vulnerabilities/manage-your-configuration/set-merge-protection
- https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets
- https://docs.github.com/en/get-started/learning-about-github/about-github-advanced-security
See SECURITY-PRACTICE.md for scanner and security policy.

Failure path: while active, agent reads exact job logs/scan alert using approved access (sanitised), categorises code/test/config/security/infra; writes regression test and fixes same branch, reruns targeted/local suite, pushes and waits for exact new SHA CI. Security severity and exploitability reviewed; no scan suppression, test weakening, rerun-until-lucky or dismissal without authorised exception; if secret leak then contain/revoke/rotate first, investigate exposure, remove secret/history per policy. Escalate blocked dependencies and ambiguous issues. No promotion until gates pass or authorised documented exception and required controls permit it. Ordinary PR-related failures stay in the same story and are fixed immediately; unrelated existing nonblocking defects, distinct blockers or post-release issues get deduplicated Jira Bug/Security/Incident as appropriate under approved write scope. Ticket is not a waiver. If no agent is running alerts need human resume or separately approved scoped automation. See engineering standard 2.7.1.

## 8. Git worktree and post-merge sync
```bash
git status --short
git fetch --prune origin
git worktree list
git worktree add -b feature/CM-21-extraction ../cm-CM-21 origin/main
cd ../cm-CM-21
codex # or claude if explicitly selected; one writer in this directory
```
Lead records branch/path and base SHA, never changes another worktree. Each new story starts from latest fetched origin/main. After merge, in original main checkout only, with clean working tree:
```bash
git switch main
git pull --ff-only origin main
git status --short
git log -1 --oneline
git worktree list
```
Main locally does not update when remote merges; fetch alone updates remote-tracking refs, pull --ff-only updates local main. If worktree is dirty, branch diverges or main is checked out elsewhere, stop and reconcile; no reset/force-push. Remove completed clean worktree only after checking PR merged, evidence/log backed up as needed, and no uncommitted/unpushed work. git worktree remove ../cm-CM-21; git branch -d feature/CM-21-extraction (squash merge may not be recognised; verify manually, don't force-delete). Worktrees are shared Git state, not a security boundary.

## 9. First acceptance exercise
First complete the Codex connection sequence in section 1. Use synthetic CM project. Verify skill discovery, document PR, Jira integration and duplicate-safe retry, worktree, start/finish log, successful unit/integration CI, intentionally failing test, security alert exercise (synthetic non-secret test), remediation, merge/pull. Record exact versions, permissions and evidence in LEARNING-ACTIONS.md. Test only with authorised data.

## Context tooling and Jira memory
Use native search/rg/Git and scoped Jira/GitHub retrieval; stable context caching and client usage reporting only where supported. At story completion/block or meaningful transfer confirm authorised Jira comment access on the actual issue; post concise factual evidence links and read back. If not authorised or connector unavailable, leave a draft and report pending; no blind retries or status changes. No vector DB, graph DB, external memory service or automatic agent swapping as a prerequisite.

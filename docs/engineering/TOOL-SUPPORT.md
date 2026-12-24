# Tool support / setup README
One-time Mac and account setup; then repeatable bootstrap per project. No credentials, real contracts or restricted FS content in public repositories or unapproved AI clients. These are setup instructions; accounts, entitlements, integrations and package versions have not been configured or live-tested.

## 1. Mac and standards repository

### 1.1 Integration model and prerequisites (once per Mac)

**Codex-first for the initial rollout.** The existing Codex VS Code extension is the daily interface; the standalone CLI runs in VS Code's integrated terminal (Terminal → New Terminal), in the same local checkout. Install Claude Code's extension and CLI only when its separate account is approved/needed. One active writer per worktree, one provider per task by default. Both providers use the shared AGENTS.md and portable skills; CLAUDE.md imports the common contract.

| Connection | Initial route | Authority |
|---|---|---|
| ChatGPT browser → GitHub and Jira | Existing user-reported connectors; verify each | ChatGPT account/workspace, independent of local agents |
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
From the complete reviewed standards checkout or extracted v0.9 bundle (all sibling Markdown, skill and importer files):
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
- discovery → docs/product/PRODUCT-DISCOVERY.md
- press release + FAQ → docs/product/PRFAQ.md
- approved RFC → docs/architecture/rfcs/RFC-001.md
- agent's design → docs/architecture/SOLUTION-DESIGN.md
- ERD/dictionary → docs/data/; threat model → docs/security/THREAT-MODEL.md

If the approved AI interface exposes actual GitHub write tools, ask: “In OWNER/REPO, from current main SHA, create docs/product-contract-management branch; put the approved Markdown in the three exact paths; open a draft PR; show URLs/diff; do not merge.” Verify connector can create branches, write files and PRs (official GitHub MCP has relevant tools; client might be read-only). Check GitHub signed-commit policies. Read back files/diff and human approve; fetch locally after merge. If chat lacks write access, download Markdown and copy locally instead. The four standalone .skill.md files can be uploaded as reference/imported where the chat client supports skills; skill definitions have a chat-friendly Markdown outline if no repo is attached. Skills in CLI repository don't automatically appear in browser-chat clients. Import/upload reviewed templates/skill files if UI supports custom skills or paste a relevant template into the conversation; no sensitive data; approval records in Git.

## 6. Jira project + backlog automation
Ask agent “Set up approved CM project and sync the approved RFC backlog in Jira.” It reads AGENTS.md, uses project metadata before write and runs the local validator. Approve a single explicit project-create operation (site, key, name, template, lead, permission) and backlog batch hash/target/operations; not each story. Native MCP may expose project discovery and issue create/update/link operations; inspect current capabilities, do not assume project creation exists. If absent, use Jira Cloud UI once or authorised Jira REST v3 POST /rest/api/3/project (site-admin and supported template, verify current payload with official docs). Read project by key before create and after ambiguous failure; no blind retry. Use separate narrowly scoped normal issue identity for backlog. Jira API docs: https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-projects/ and https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-issues
Agent applies approved batch through supported MCP tools or REST: validate IDs, project, issue type/field metadata, ADF description for REST v3, parent epic first, children next, then links. See docs/product/JIRA-AUTOMATION.md. Reconcile by stable label/external ID, record returned keys/check outcomes. The validator is local; no generic live sync script is claimed (tenant-specific workflows/fields and auth need first integration exercise). Never create invented keys.

## 7. GitHub Actions and GHAS per repo
Initial setup: Settings → Actions restrict to approved actions; default read-only GITHUB_TOKEN. Settings → code security enable entitled CodeQL default setup or approved advanced workflow (not both), secret scanning/push protection, Dependabot alerts/updates, dependency review. Public repos often have available features; private/internal require appropriate Code Security and Secret Protection entitlements; verify. Choose exact severity policies and required checks; pin every third-party action to verified full commit SHA. Review CI template in .github/workflows/ci.yml.template. Fill ALL SHA/version placeholders; ensure project manifests and test scripts are real, run local checks; rename to ci.yml and open setup PR. A separate deployment workflow, trusted protected ref, AWS OIDC with scoped role and protected pre-prod/prod environment is project-specific. No AWS secrets on PR CI; no pull_request_target execution of untrusted code.
Create main ruleset (or branch protection): require PR, actual observed required check names including CodeQL where supported, dependency review, required approving reviews per policy, dismiss stale reviews/require latest push approved, prevent force pushes/deletion, restrict bypass. Solo sandbox cannot obtain independent human approval from itself; do not fake independence or bypass corporate controls. One-time setup may need admin intervention. Verify with deliberate failing synthetic PR. See https://docs.github.com/en/get-started/learning-about-github/about-github-advanced-security and SECURITY-PRACTICE.md.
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

# Claude Code project configuration

@AGENTS.md

## Claude-specific operating model

- Codex is the initial active engineering environment; use Claude Code only when explicitly selected for a task or review. Follow TOOL-SUPPORT.md for separate Claude installation/auth/MCP configuration; use the shared Git/gh identity subject to approved scopes. Act as the coordinating Engineering Lead unless the human assigns a specific role.
- Use native project subagents in `.claude/agents/` for specialist work; product-analyst, engineering-lead and security-engineer are defined; architecture belongs to Engineering Lead. Invoke only when delegation improves the result; simple tasks stay in the main session. Specialist prompts should specify issue key, relevant files, allowed tools, scope, expected evidence and stopping conditions.
- Keep the shared policies in AGENTS.md, not duplicate copies here. Read relevant portions of docs/engineering/ENGINEERING-STACK.md and AGENT-WORKFLOW.md only on demand.
- For each full-project story create or use dedicated Git worktrees and Jira-keyed branches with non-overlapping write scopes. Check the current branch, worktree and dirty state before editing. Worktree isolation is not security isolation.
- Ask a fresh QA/security review context to inspect actual diffs and test evidence for material changes; disclose same-model limitations.
- Read project profile and provenance first; apply the full or prototype workflow as defined by AGENTS.md. In full-project stories follow BDD → TDD RED → GREEN → REFACTOR → review → CI/security → human merge/release approval. Do not invent passing checks or change approved behaviour.
- Only for substantial handoffs return the structured Markdown handoff defined in AGENT-WORKFLOW.md. Use task entry/close and minimal agent logging from AGENTS.md. Keep context concise; locate before reading; reuse accepted plans and evidence.
- Prefer native tools and approved CLI workflows to extra MCP servers. Use Claude Code permissions and sandboxing to enforce least privilege; never use bypass-permissions modes. No external writes, new dependencies, secrets, production operations, risk exceptions or merges without appropriate human authorisation.
- No public repo artifact may contain confidential employer or customer data, credentials, private Jira contents or sensitive logs.

See https://code.claude.com/docs/en/sub-agents and https://code.claude.com/docs/en/memory for supported configuration. Validate local installed Claude Code version and permissions before use. Markdown guidance does not itself enforce permissions.

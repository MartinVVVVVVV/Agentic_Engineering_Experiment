# Project

First verify imported standards provenance and Full profile under docs/engineering/. Start with human-led product discovery, then PRFAQ and RFC. Use relevant product skill for coaching. See docs/engineering/ENGINEERING-STACK.md section 3.3; after RFC approval the Engineering Lead invokes solution-design skill and proposes solution design and Security Engineer reviews threats; after human approval use the Product Agent for Jira planning.

Start with [AGENTS.md](AGENTS.md), [engineering decisions](docs/engineering/ENGINEERING-STACK.md),
[commands](docs/engineering/COMMANDS.md), and the [testing strategy](docs/testing/TESTING-STRATEGY.md).

Scaffold only: reviewed dependency setup and CI templates are generated, not activated. Follow docs/engineering/TOOL-SUPPORT.md for Mac, Codex IDE/CLI, GitHub/Jira/Slack, optional Claude and project setup. Start from docs/engineering/ENGINEERING-OPERATING-MODEL.md.
Choose the language/framework, initialise Git if needed and populate the project-specific
documents before claiming the repository is ready.

GitHub prerequisite: install and authorize the ChatGPT/Codex GitHub App on the owning account for this repository; if using Claude remote GitHub features, authorize the relevant Claude GitHub App too. Limit access to selected repositories. Local Codex/Claude CLI sign-in and approved Git/gh authentication are separate. New repo provisioning uses docs/engineering/COMMANDS.md section 1.1 (GitHub CLI fallback when MCP cannot create repos).

Jira setup and sync are not configured. Validate a completed backlog locally; the blank plan intentionally fails until approved inputs are entered.

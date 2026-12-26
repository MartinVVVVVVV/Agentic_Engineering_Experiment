# Project

First verify imported standards provenance and the [Full project profile](docs/engineering/PROFILE.md). For AdvisorOne, the approved [PRFAQ](docs/product/PRFAQ.md) covers the customer problem, proposition and discovery assumptions. The [consolidated RFC](docs/architecture/rfcs/RFC-001.md) holds requirements, solution design, draft logical ERD and initial threat model; human approval of that revision/design and risk review precede Jira planning. The detailed data dictionary evolves during build. The project profile explicitly overrides only the imported product artefact layout/order; the remaining Engineering Stack gates still apply.

Start with [AGENTS.md](AGENTS.md), [engineering decisions](docs/engineering/ENGINEERING-STACK.md),
[commands](docs/engineering/COMMANDS.md), and the [testing strategy](docs/testing/TESTING-STRATEGY.md).

Scaffold only: reviewed dependency setup and CI templates are generated, not activated. Follow docs/engineering/TOOL-SUPPORT.md for Mac, Codex IDE/CLI, GitHub/Jira/Slack, optional Claude and project setup. Use the project profile for the approved artefact layout and the shared engineering operating model for delivery controls. The RFC is proposed for review; no application implementation or release is represented by these documents.

GitHub prerequisite: install and authorize the ChatGPT/Codex GitHub App on the owning account for this repository; if using Claude remote GitHub features, authorize the relevant Claude GitHub App too. Limit access to selected repositories. Local Codex/Claude CLI sign-in and approved Git/gh authentication are separate. New repo provisioning uses docs/engineering/COMMANDS.md section 1.1 (GitHub CLI fallback when MCP cannot create repos).

Jira setup and sync are not configured. Validate a completed backlog locally; the blank plan intentionally fails until approved inputs are entered.

Project vocabulary and domain relationships: [glossary](docs/product/GLOSSARY.md), [domain model](docs/product/DOMAIN-MODEL.md). Both are proposed reference maps derived from RFC v0.3, not product approvals. Consult relevant entries for every domain-affecting story.

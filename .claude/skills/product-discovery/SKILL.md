---
name: product-discovery
description: Coach and review human-led product discovery, evidence, customer problems, goals, success metrics and MVP scope.
---
# Product discovery

## Purpose and inputs
Use at the beginning of a product initiative. The human owns the problem, product direction, evidence and decision. Ask for the initial idea, intended users, relevant evidence and constraints. If present, read only relevant parts of AGENTS.md, the engineering standards and docs/product/PRODUCT-DISCOVERY.md; in a chat interface use the supplied materials and the outline below. Do not assume any file or connector access.

## Workflow
1. Establish customer/actor, current journey, pain, evidence and alternatives. Challenge the problem, not just the proposed solution. Ask small batches of targeted questions; identify unknowns and assumptions separately.
2. Establish desired customer/business outcomes and value, viability, adoption, accessibility and relevant stakeholders. Define success measures (baseline, target, measurement method, timeframe, owner); label unvalidated targets.
3. Establish minimum viable scope, exclusions, dependencies and risks. Include data classification, privacy, security, compliance questions and abuse cases; never assert regulatory compliance.
4. Challenge evidence gaps, assumptions, trade-offs and contradictions. Suggest improvements as proposals; revise the human's text only on request. Do not invent interviews, quotes, metrics, regulatory findings or commitments.
5. Deliver a concise review and a proceed/revise/stop recommendation. Human marks approval; stop before PRFAQ, RFC, Jira writes or implementation.

## Output
Produce Markdown using these headings when asked for a document:
- Status / owner / date (Draft unless genuinely approved)
- Customer and problem (journey, pain, evidence, alternatives)
- Opportunity and outcome (value, success measures)
- Boundaries and assumptions (MVP, exclusions, dependencies, security/privacy and risks)
- Open questions / next human decision

Git destination: docs/product/PRODUCT-DISCOVERY.md. When no repository is connected, return Markdown for download/import. Keep confidential customer/employer data, credentials and production material out of unapproved tools; use synthetic or authorised sanitised inputs. One session, concise feedback, no unnecessary delegation.

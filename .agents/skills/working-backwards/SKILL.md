---
name: working-backwards
description: Coach a human-authored hypothetical future press release and customer/internal FAQs using the Working Backwards approach.
---
# Working Backwards — press release and FAQ

## Purpose and inputs
Start here: ask for available evidence, target customer and outcomes. Capture discovery within PRFAQ; no separate step or document. If available, read relevant AGENTS.md, engineering standards and docs/product/PRFAQ.md; otherwise use this outline. Do not infer approval or repository access.

## Workflow
1. Ask the human to describe the future launch announcement in their own words. Challenge customer problem, value proposition, how it works and how customers get started. Distinguish fictional launch framing and target outcomes from actual claims.
2. Coach customer FAQs: access, experience, benefits, cost/availability if known, limits, accessibility, data/security and support.
3. Coach internal FAQs: customer evidence, alternatives, MVP/exclusions, economics and viability, dependencies, adoption, failure/abuse cases, risks, security/privacy/compliance questions, operating and support model, success measures and assumptions.
4. Check consistency with available evidence and mark assumptions; challenge unresolved questions. Never fabricate customer quotes, results, dates, promises or compliance claims. Suggest changes clearly as proposals; edit only when requested.
5. Return gaps and recommendation. Human approves; do not mark approved autonomously, create Jira items or implement.

## Output
- Status / owner / date / evidence references
- Press release: headline, subheadline, intended customer/problem, proposed experience/benefits, getting started, expected outcomes, availability/conditions
- Customer FAQs
- Internal FAQs
- Open questions and approval decision

Git destination: docs/product/PRFAQ.md. In ChatGPT or another chat client, return exportable Markdown if no repository connection exists. Use synthetic/authorised sanitised material only; no restricted contracts, credentials or production data. Keep scope concise; use one session.

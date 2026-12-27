# Lightweight data dictionary
One row per meaningful persisted field; add detail only where needed. Reference approved rules/retention policy rather than duplicate them. No real data examples.

| Entity.field | Meaning / type | Required / constraint | Classification | Source / owner | Retention or special handling (if applicable) |
|---|---|---|---|---|---|
| quote_workspace.id | Opaque workspace UUID | Primary key | Synthetic reference | Application | Approved local reset |
| quote_workspace.owner_adviser_id | Trusted adviser scope identifier | Required, non-empty | Protected synthetic identifier | Adviser session mapping | Used in every scoped workspace query |
| quote_workspace.status | Workflow state for the saved draft | Required, defaults to draft | Synthetic metadata | Workspace service | Includes no customer facts |
| quote_workspace.draft_age | Optional age in completed years at hypothetical inception | Whole years from 0 to 120 | Protected synthetic draft fact | Adviser | Confirm for product evaluation before pricing |
| quote_workspace.version | Optimistic write version | Required, positive | Synthetic metadata | Workspace store | Incremented atomically on successful save |
| quote_workspace.created_at | Server-side creation time | Required, UTC-capable timestamp | Synthetic metadata | Workspace store | Orders the adviser’s list of saved workspaces |

Scaffold only; populate just in time during implementation stories that introduce or change persisted fields. Update alongside schema/migrations and the logical ERD in the consolidated RFC; synthetic fixtures only. Not a prerequisite document for RFC approval.

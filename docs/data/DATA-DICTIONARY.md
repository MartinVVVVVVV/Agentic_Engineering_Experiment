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

## Life pricing release registry

| Entity.field | Meaning / type | Required / constraint | Classification | Source / owner | Retention or special handling (if applicable) |
|---|---|---|---|---|---|
| life_release_event.id | Monotonic event identifier | Generated primary key | Synthetic reference | Release registry | Keep previous events when the active release changes |
| life_release_event.release_id | Immutable synthetic package identifier | Required | Synthetic reference | Approved manifest | Contributes to historical pricing provenance |
| life_release_event.manifest_sha256 | Pinned manifest digest | 64 lowercase hex characters | Synthetic integrity metadata | Approved manifest | Checked before selection and evaluation |
| life_release_event.operation | Activation or rollback | Enumerated | Synthetic audit metadata | Release operator | Append in the same transaction as selection |
| life_release_event.actor_id | Trusted release operator identity | Required | Protected synthetic identifier | Adviser session and operator grant | Keep out of diagnostic logs |
| life_release_event.approval_ref | Human approval evidence | Required | Protected review reference | Trusted server configuration | Capture the approval applicable at the time of selection |
| life_release_event.regression_ref | Pricing regression evidence | Required | Protected test reference | Trusted server configuration | Capture the test evidence applicable at the time of selection |
| life_release_event.previous_event_id | Previously selected event | Nullable foreign key | Synthetic audit reference | Release registry | Preserve the previous event |
| life_release_event.occurred_at | Database event timestamp | Required | Synthetic audit metadata | Release registry | Record the time of the change |
| life_release_selection.active_event_id | Active release event | Nullable foreign key in the singleton row | Synthetic state reference | Release registry | Update atomically with the audit event |

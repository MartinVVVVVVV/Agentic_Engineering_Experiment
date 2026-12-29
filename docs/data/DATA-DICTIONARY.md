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

## Confirmed customer and prospect facts

| Entity.field | Meaning / type | Required / constraint | Classification | Source / owner | Retention or special handling (if applicable) |
|---|---|---|---|---|---|
| confirmed_fact_snapshot.id | Opaque snapshot UUID | Primary key | Synthetic reference | Workspace store | Immutable |
| confirmed_fact_snapshot.workspace_id | Owning workspace reference | Required foreign key | Protected synthetic reference | Workspace store | Scope through the owning adviser |
| confirmed_fact_snapshot.workspace_version | Workspace version after confirmation | Required, unique per workspace | Synthetic metadata | Workspace store | Set in the same transaction as confirmation |
| confirmed_fact_snapshot.mode | Explicit customer or prospect choice | Required | Protected synthetic metadata | Adviser | Never inferred from lookup failure |
| confirmed_fact_snapshot.confirmed_age | Confirmed age in whole years | Optional, 0–120 | Protected synthetic fact | Adviser | Separate from the draft age at hypothetical inception |
| confirmed_fact_snapshot.source and source_version | Source observation provenance | Required only for customer mode | Protected synthetic metadata | Customer adapter | Rechecked before confirmation |
| confirmed_fact_snapshot.observed_at | Time the source observed the fact | Required only for customer mode | Protected synthetic metadata | Customer adapter | UTC |
| confirmed_fact_snapshot.freshness | Source freshness at confirmation | Missing, fresh or stale in customer mode | Protected synthetic metadata | Customer adapter | Rechecked before confirmation |
| confirmed_fact_snapshot.confirmed_at | Server confirmation time | Required | Synthetic metadata | Workspace store | Immutable |
| customer_processing_exception.correlation_id | Opaque operation reference | Primary key | Synthetic diagnostic reference | Customer adapter | Safe to surface for support |
| customer_processing_exception.workspace_id | Owning workspace reference | Required foreign key | Protected synthetic reference | Workspace store | Used only after workspace ownership is established |
| customer_processing_exception.operation, occurred_at, attempt, safe_code | Safe operation detail and timestamp | Required | Synthetic diagnostic metadata | Customer confirmation flow | Excludes the external customer reference and fact values |

## Quote product sessions

| Entity.field | Meaning / type | Required / constraint | Classification | Source / owner | Retention or special handling (if applicable) |
|---|---|---|---|---|---|
| quote_product_session.id | Opaque product session UUID | Primary key | Synthetic reference | Quote platform | Resolve only in the owning adviser workspace |
| quote_product_session.workspace_id and snapshot_version | Confirmed snapshot reference inside the workspace | Required composite foreign key | Protected synthetic reference | Workspace store | Preserve the bound snapshot if a newer one is confirmed |
| quote_product_session.product_id | Platform product identifier | Required, unique with workspace and snapshot | Synthetic product metadata | Quote platform | Validate against the configured engine before evaluation |

## Life quote revisions

| Entity.field | Meaning / type | Required / constraint | Classification | Source / owner | Retention or special handling (if applicable) |
|---|---|---|---|---|---|
| quote_revision.id | Opaque revision UUID | Primary key | Synthetic reference | Quote platform | Keep until authorised reset |
| quote_revision.session_id, workspace_id, snapshot_version | Owning session and immutable confirmed snapshot | Required composite foreign keys within the same workspace | Protected synthetic references | Quote platform and workspace store | Validate current snapshot on write and preserve historical references |
| quote_revision.request_key | Explicit request UUID or legacy request fingerprint | Required, unique per session | Protected synthetic metadata | Quote platform | Validate the saved inputs and trusted context before replay |
| quote_revision.facts | Accepted synthetic engine inputs | Required JSON object | Protected synthetic facts | Adviser, owned confirmed snapshot and product contract | Keep out of diagnostic logs |
| quote_revision.outcome | Typed source response with product provenance | Required JSON object, quote present only for QUOTED | Protected synthetic quote data | Life engine or Endowment mock | Preserve exact source values through authorised reset. Life pins its release and valuation context. Endowment records its source, schema version and source quote ID when priced |
| quote_revision.created_at | Server insertion time | Required timestamp | Synthetic metadata | Quote platform | Orders the session history |

## Preferred Life quotes

| Entity.field | Meaning / type | Required / constraint | Classification | Source / owner | Retention or special handling (if applicable) |
|---|---|---|---|---|---|
| quote_preference.event_order | Database insertion order for selection history | Generated primary key | Synthetic metadata | Quote platform | Latest event is the only candidate for a current preference |
| quote_preference.reference | Opaque handoff reference | Unique UUID | Protected synthetic reference | Quote platform | Return only while the preference is current and valid |
| quote_preference.session_id, revision_id | Specific immutable revision in the same product session | Required composite foreign key | Protected synthetic references | Quote platform | Validate adviser scope on every operation |
| quote_preference.actor_adviser_id, selected_at | Trusted actor and server-side selection time | Required | Protected synthetic audit metadata | Adviser session and database | Retain past immutable selections until authorised reset |
| quote_preference.request_id, expected_preference | Idempotency key and the observed preceding selection version | UUID, unique request per session, nullable prior version | Protected synthetic metadata | Adviser workflow and quote platform | Reject stale or conflicting requests |

## Processing recovery

| Entity.field | Meaning / type | Required / constraint | Classification | Source / owner | Retention or special handling (if applicable) |
|---|---|---|---|---|---|
| processing_exception.correlation_id, workspace_id, session_id | Opaque failure and scope references | Unique correlation, session optional and workspace-bound | Protected synthetic references | Owned workspace operation | Authorised recovery reads only |
| processing_exception.operation, safe_code, created_at | Operation and classified technical evidence | Required | Safe diagnostic values in a protected record | Application and adapters | Retained to authorised experiment reset |
| processing_exception.state, attempts, retry_started_at | Recovery state and one durable retry claim | At most one retry | Protected operational metadata | Recovery service | Authorised operator commands |
| processing_exception.replay | Required inputs and trusted context for an eligible retry | Optional JSON | Protected synthetic facts | Initiating operation | Never in diagnostics or operator API output, cleared on resolution |
| processing_exception_event | Actor, action, time and optional linked revision or fact snapshot | Append-only | Protected audit evidence | Recovery service | Retained to authorised experiment reset |

## Experiment evidence

| Entity.field | Meaning / type | Required / constraint | Classification | Source / owner | Retention or special handling |
|---|---|---|---|---|---|
| customer_lookup_audit | Actor, workspace, opaque correlation and server event time | Append-only, unique correlation, owned workspace foreign key | Protected synthetic audit evidence | Customer lookup | Until authorised experiment reset |
| quote_product_session.last_activity_at | Server activity timestamp for opening an owned product session | Required, migration time for existing sessions | Protected synthetic metadata | Product session | Combined with latest recorded evaluation for the inactivity window |
| quote_revision.evaluation_ms, processing_exception.evaluation_ms | Synthetic machine evaluation time in whole milliseconds | Optional non-negative integer for durable outcomes | Safe timing within protected source records | Product evaluation | Aggregated by outcome, retained until authorised experiment reset |
| experiment_support_touch | Reviewer scope, idempotency UUID, elapsed minutes and recording time | Append-only, non-negative elapsed minutes, unique scope and request | Protected synthetic operational metadata | Explicit reviewer command | Only total touches and minutes exposed in measures, retained until authorised experiment reset |

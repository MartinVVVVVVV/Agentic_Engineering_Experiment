# Backend

Use Python 3.13.18 and uv 0.14.0. From this directory:

```sh
uv sync --locked --no-build
uv run --no-sync uvicorn app.main:app --host 127.0.0.1 --port 8000
```

`GET /health/live` checks that FastAPI is running. `GET /health/ready` checks PostgreSQL using the runtime `DATABASE_URL` and returns HTTP 503 when the database is unconfigured or unavailable. Inject the URL through your local runtime environment. The probe creates no tables.

### Workspace drafts

Before starting a local workspace environment, apply `migrations/001_create_quote_workspace.sql` once to its synthetic PostgreSQL database using the migration connection configured through runtime `PG*` settings and `psql -v ON_ERROR_STOP=1 -f migrations/001_create_quote_workspace.sql`. Startup does not apply migrations. The API uses its existing `DATABASE_URL` for normal runtime access. Reset the disposable environment to remove local synthetic drafts at the end of the experiment.

The authenticated workspace API starts, lists, opens and saves adviser-owned drafts under `/api/v1/workspaces`. A save accepts `version` and the optional `draft_age` value (`null` clears it). The server increments the version atomically and returns 409 for a stale save. Unknown or foreign workspace IDs yield the same 404. Customer lookup and evaluated quote history are added by their owning issues.

Run the unit, coverage and source checks:

```sh
uv run --no-sync pytest tests/unit --cov=app --cov-branch --cov-fail-under=80
uv run --no-sync ruff check app tests
uv run --no-sync ruff format --check app tests
```

For the AE-6 acceptance scenarios, run Docker and start the built frontend on loopback port 3100 as described in the [frontend README](../frontend/README.md). Then run `uv run --no-sync pytest tests/acceptance -q`. The suite starts and disposes its own PostgreSQL containers.

## Local synthetic adviser access

Use `bash tests/integration/run_adviser_oidc.sh` to verify the login, session and logout routes against disposable Keycloak. The two containers share a network namespace with no published provider port. The runner generates its own synthetic accounts and disposes of their credentials on exit. It also runs the backend checks on Linux, which supports the locked binary dependencies on Intel hosts.

For a manually configured synthetic environment, supply the exact OIDC discovery issuer in `ADVISOR_OIDC_ISSUER`, a same-origin HTTPS application URL in `ADVISOR_PUBLIC_ORIGIN`, and the confidential client's ID and secret in `ADVISOR_OIDC_CLIENT_ID` and `ADVISOR_OIDC_CLIENT_SECRET`. Register the exact `${ADVISOR_PUBLIC_ORIGIN}/api/v1/auth/callback` redirect and enable authorization code and PKCE S256. Supply `ADVISOR_OIDC_ADVISERS` as a JSON object mapping provider subject IDs to objects with `adviser_id` and `active` fields. Use synthetic mappings and inject the client secret at runtime. Use one API process for this local boundary. Its opaque sessions and sign-in state expire and are discarded on process restart.

Start sign-in at `GET /api/v1/auth/login`. `GET /api/v1/auth/session` returns the active adviser's ID. `POST /api/v1/auth/logout` requires the same application origin. Future protected routes use `require_adviser` and apply owner scope in the resource query before reading or writing any workspace or quote data.

## Confirm customer and prospect facts

Apply `migrations/003_create_confirmed_customer_facts.sql` to the local synthetic database after the workspace migration. Open a workspace, choose Existing customer or Prospect, and explicitly confirm the optional permitted age. The customer path reads the Customer mock and displays its source metadata and freshness. Confirmation rechecks that observation, then saves a new immutable snapshot with the workspace version in one transaction. The prospect path needs no Customer service. The confirmed age is independent of the draft age at hypothetical life inception.

The authenticated workspace endpoints are `POST /{id}/customer-lookup` and `POST /{id}/fact-confirmations` under `/api/v1/workspaces`. Both need the same application origin and an owned workspace. Reference and age inputs travel in the request body.

## Local synthetic life evaluation

Configure an authorised synthetic adviser as above. Extract the approved `synthetic-2026-v1` directory from `docs/product/life-quote-engine/AdvisorOne-Life-Quote-Engine-v0.1.zip` into a local ignored location. Supply its absolute path in `ADVISOR_LIFE_RELEASE_DIR`, the approved manifest SHA-256 in `ADVISOR_LIFE_RELEASE_MANIFEST_SHA256`, and the immutable application build identifier in `ADVISOR_LIFE_ENGINE_BUILD`. The `synthetic-2026-v1` manifest digest is `0858721b4082633bc885de0399fc5542d91a122e5e3ab943bdd272e2646ab874`.

From an authenticated same-origin client, send `POST /api/v1/life-quotes/evaluate` with JSON containing `schema_version` (`1.0`), `product_id` (`SYN_TERM_LIFE`), and the accumulated `facts`. The API accepts up to 8 KiB. It uses the server's UTC valuation date and verifies the configured release before evaluation. It stores no quote or workspace state. Only a `QUOTED` outcome includes the premium. Diagnostic failures carry a server-generated `X-Correlation-ID`.

Run `python3 tests/fixtures/verify_synthetic_life_pricing.py` to recalculate the seven reviewed synthetic fixtures. Run `bash tests/integration/run_adviser_oidc.sh` for the full local backend verification.

### Start a Life product session

Apply `migrations/004_create_product_session.sql` after migration 003. Under `/api/v1/workspaces/{workspace_id}/product-sessions`, send the same-origin authenticated POST `{"product_id":"SYN_TERM_LIFE"}`. The server binds the session to the workspace's latest confirmed snapshot. Repeating the request for the same product and snapshot resumes the same session. Retrieve an owned session with `GET /{session_id}` or evaluate with `POST /{session_id}/evaluate` and `{"facts":{}}` or the accumulated typed Life answers.

Use the Life engine configuration above. A confirmed age in the workspace records a permitted observation. Enter the hypothetical inception age separately for Life evaluation. The session returns the engine's existing typed result and exact pricing fields. Quote revision persistence and the dynamic question interface are tracked separately.

### Managed synthetic pricing releases

Apply `migrations/002_create_life_release_registry.sql` once to the local synthetic PostgreSQL database using its separate migration connection. With `ADVISOR_APPROVED_LIFE_RELEASES` present, evaluation uses the registry’s single selected release and fails closed if there is no usable selection. With that setting absent, the existing fixed release pin remains available for the original local demo.

An authorised administrator provisions `ADVISOR_APPROVED_LIFE_RELEASES` as a JSON object keyed by release ID. Each entry requires the immutable local `path`, `manifest_sha256`, the human `approval_ref` and the passing `regression_ref`. Include only reviewed synthetic packages. Preserve older packages and records while historical quote provenance depends on them. `ADVISOR_LIFE_RELEASE_OPERATORS` is a JSON list of separately authorised adviser IDs.

An active registered operator using the same application origin can call `POST /api/v1/life-quotes/releases/{release_id}/activate` or `/rollback`. Rollback is limited to an approved effective manifest previously selected. Changes update the single active pointer and append an audit event in the same transaction. Repeating the current selection has no additional effect.

## Local synthetic Customer HTTP service

Start the mock separately, for example `uv run --no-sync uvicorn app.customer_mock:create_mock_from_environment --factory --host 127.0.0.1 --port 8010 --no-access-log`. Configure the application with `ADVISOR_CUSTOMER_API_ORIGIN` pointing to the mock on loopback or the isolated `customer-mock` service. Inject the same dedicated synthetic workload token through `ADVISOR_CUSTOMER_SERVICE_TOKEN` on each side. The adapter accepts a 24–160 character URL-safe token. The token stays in server configuration and is never an adviser credential.

Supply synthetic `ADVISOR_CUSTOMER_GRANTS` as a JSON object mapping adviser scope IDs to arrays of explicitly allowed UUIDv4 references. The separate `ADVISOR_CUSTOMER_FIXTURES` JSON maps references to an optional observed `age`, `source`, `source_version` and an `observed_at` timestamp in UTC. A granted reference with no record exercises the no-match response. A fixture can instead provide `fault` with `delay`, `malformed` or `unavailable` for testing the adapter. The mock grants no access by default and never updates records.

The internal `CustomerAdapter` distinguishes found, denied, no match, invalid reference and technical failure. It classifies an observation as stale only when it is more than 30 days old. Each HTTP call has one elapsed-second budget, with no redirects, proxy inheritance, or retries. Correlation and failure logs contain only safe server-generated references and reason codes. AE-10 connects this adapter to the authorised adviser workspace.

## Local synthetic Endowment HTTP service

Run `uv run --no-sync uvicorn app.endowment_mock:create_mock_from_environment --factory --host 127.0.0.1 --port 8011 --no-access-log` as a separate process. Inject a dedicated 24–160 character URL-safe workload token through `ADVISOR_ENDOWMENT_SERVICE_TOKEN`. The v1 contract is `POST /v1/endowment/evaluate` with bearer authentication, `schema_version: "1.0"`, `product_id: "SYN_ENDOWMENT"` and a `facts` object. The approved fixture uses confirmed age 35, five years and ZAR 1,000.00 per month. It returns a synthetic, non-guaranteed ZAR 60,000.00 maturity illustration. The consumer has a one-second elapsed deadline.

For failure tests, start a separate instance with `ADVISOR_ENDOWMENT_MOCK_MODE` set to `delay`, `malformed`, or `unavailable`. The mode is controlled by the local operator at startup.

### Life quote revision history

Apply `migrations/005_create_quote_revision.sql` after migration 004. The owned session's `GET /{session_id}/revisions?offset=0` under the existing product-session collection returns the current confirmed snapshot ID and up to 20 revisions, newest first. Follow `next_offset` for older results.

For explicit evaluations, include `snapshot_id` and a fresh UUID `request_id` alongside `facts` in the evaluation POST. Reuse the request ID only when retrying the same submission. The server validates the current confirmed snapshot before evaluating or replaying a saved result. A stale snapshot, changed input or changed pricing context on replay returns 409. Previously evaluated revisions keep their own confirmed snapshot and original engine outcome. Recovery records for technical failures belong to AE-21.

### Preferred Life quote and handoff

Apply `migrations/006_create_quote_preference.sql` after migration 005. In an owned product session, `GET /{session_id}/preference` returns the current valid handoff reference and selection version. Select a priced revision with same-origin `POST /{session_id}/preference` and the revision UUID, a fresh request UUID, and the last observed preference version as `expected_preference` (null for the first selection). Use the same request UUID for a retry. The server rejects a stale selection and keeps the earlier event. Once confirmed facts change or the engine's exclusive validity date is reached, the historical event remains and the handoff reference is withheld. A new valid revision must be expressly selected.

### Endowment in an adviser workspace

Set `ADVISOR_ENDOWMENT_API_ORIGIN` to the isolated synthetic mock's origin and configure the same dedicated runtime `ADVISOR_ENDOWMENT_SERVICE_TOKEN` for the platform and the mock. After confirming the workspace facts, open the Endowment panel or start an owned product session with `{"product_id":"SYN_ENDOWMENT"}`. An evaluation sends the paired `snapshot_id` and `request_id` and a `facts` object containing `monthly_contribution` as exact decimal text and `term_years` as an integer. The server obtains the age from the confirmed workspace snapshot. If the age is missing, return to workspace fact confirmation. Pass `product_id` to the session collection GET to scope pagination to that product. Endowment shares the revision and preference storage with Life, scoped by product session. Stored Endowment outcomes carry the source identifier and schema version as provenance.

### Inspect and recover processing exceptions

Apply migration 007 after the quote history and preference migrations. Set `ADVISOR_RECOVERY_OPERATORS` to a JSON list of explicitly authorised synthetic adviser IDs. An operator can only recover cases in a workspace that they own. List and inspect cases under `/api/v1/workspaces/{workspace_id}/processing-exceptions`. The list and case detail return opaque references, safe codes, state and audit evidence. They exclude replay inputs.

Use a same-origin authenticated POST to `/{correlation}/retry` for the one permitted transient retry or `/{correlation}/resolve` to record manual resolution. Repeating a retry or resolve command returns the existing case, with one durable attempt or resolution effect. A changed workspace, source or valuation context requires a new authorised evaluation. Configuration faults, malformed responses and unexpected failures require manual resolution. Recovery clears replay inputs after resolution and keeps protected evidence through the authorised experiment reset.

### Synthetic experiment evidence

Apply migration 008 after migrations 001–007. Grant review access explicitly through the server-side `ADVISOR_EXPERIMENT_REVIEWERS` JSON array of active adviser IDs. A review grant covers the adviser's own workspace evidence and pricing release actions they performed.

- `GET /api/v1/experiment/audit` returns actor, action, scope, trusted time and a reference. Use the returned `next_offset` for pagination.
- `GET /api/v1/experiment/measures` returns scoped outcome and abandonment counts, mean evaluation milliseconds with sample counts, and separate support touches and minutes. Each stored evaluation revision and each durable product failure is counted once. An incomplete session qualifies after 30 minutes from its last open or recorded evaluation. Older sessions without activity timestamps start at the migration time. Historical outcomes without a measured duration contribute only to counts.
- `POST /api/v1/experiment/support` accepts a synthetic UUID `request_id` and non-negative decimal `elapsed_minutes`. Repeating a request with the same duration records a single touch. A changed duration for the same key returns a conflict. The write requires the existing same-origin adviser session.

Machine timings use monotonic time for product evaluation through the persisted outcome boundary. The lifecycle counts measure synthetic activity. Retain the protected evidence and measurements until the authorised experiment reset.

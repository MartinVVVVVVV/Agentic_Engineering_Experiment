BEGIN;

CREATE TABLE processing_exception (
    correlation_id uuid PRIMARY KEY,
    workspace_id uuid NOT NULL REFERENCES quote_workspace (id),
    session_id uuid,
    operation text NOT NULL CHECK (
        operation IN ('customer_lookup', 'customer_confirmation', 'life', 'endowment')
    ),
    safe_code text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    state text NOT NULL DEFAULT 'OPEN' CHECK (
        state IN ('OPEN', 'RETRYING', 'MANUAL_REQUIRED', 'RESOLVED')
    ),
    retry_started_at timestamptz,
    attempts smallint NOT NULL DEFAULT 0 CHECK (attempts IN (0, 1)),
    replay jsonb,
    FOREIGN KEY (session_id, workspace_id)
        REFERENCES quote_product_session (id, workspace_id)
);

CREATE INDEX processing_exception_workspace_idx
    ON processing_exception (workspace_id, created_at DESC, correlation_id DESC);

CREATE TABLE processing_exception_event (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    correlation_id uuid NOT NULL REFERENCES processing_exception (correlation_id),
    actor_adviser_id text NOT NULL,
    action text NOT NULL CHECK (
        action IN ('RETRY_CLAIMED', 'RETRY_SUCCEEDED', 'RETRY_FAILED', 'MANUALLY_RESOLVED')
    ),
    happened_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    result_revision_id uuid REFERENCES quote_revision (id),
    result_snapshot_id uuid REFERENCES confirmed_fact_snapshot (id)
);

CREATE TRIGGER processing_exception_event_immutable
    BEFORE UPDATE OR DELETE ON processing_exception_event
    FOR EACH ROW EXECUTE FUNCTION reject_quote_revision_mutation();

ALTER TABLE customer_processing_exception RENAME TO legacy_customer_processing_exception;
INSERT INTO processing_exception
    (correlation_id, workspace_id, operation, safe_code, created_at, state)
SELECT correlation_id, workspace_id, operation, safe_code, occurred_at, 'MANUAL_REQUIRED'
FROM legacy_customer_processing_exception;

CREATE VIEW customer_processing_exception AS
SELECT correlation_id, workspace_id, operation, created_at AS occurred_at, 1 AS attempt,
       'CUSTOMER_UNAVAILABLE'::text AS safe_code
FROM processing_exception
WHERE operation IN ('customer_lookup', 'customer_confirmation');

COMMIT;

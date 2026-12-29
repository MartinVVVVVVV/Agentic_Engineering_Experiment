BEGIN;

ALTER TABLE quote_product_session
    ADD COLUMN last_activity_at timestamptz NOT NULL DEFAULT clock_timestamp();

ALTER TABLE quote_revision
    ADD COLUMN evaluation_ms bigint CHECK (evaluation_ms >= 0);

ALTER TABLE processing_exception
    ADD COLUMN evaluation_ms bigint CHECK (evaluation_ms >= 0);

CREATE TABLE customer_lookup_audit (
    correlation_id uuid PRIMARY KEY,
    workspace_id uuid NOT NULL REFERENCES quote_workspace (id),
    actor_adviser_id text NOT NULL CHECK (actor_adviser_id <> ''),
    occurred_at timestamptz NOT NULL DEFAULT clock_timestamp()
);

CREATE TABLE experiment_support_touch (
    adviser_id text NOT NULL CHECK (adviser_id <> ''),
    request_id uuid NOT NULL,
    elapsed_minutes numeric NOT NULL CHECK (
        elapsed_minutes >= 0 AND elapsed_minutes < 'Infinity'::numeric
    ),
    occurred_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY (adviser_id, request_id)
);

CREATE TRIGGER customer_lookup_audit_immutable
    BEFORE UPDATE OR DELETE ON customer_lookup_audit
    FOR EACH ROW EXECUTE FUNCTION reject_quote_revision_mutation();

CREATE TRIGGER experiment_support_touch_immutable
    BEFORE UPDATE OR DELETE ON experiment_support_touch
    FOR EACH ROW EXECUTE FUNCTION reject_quote_revision_mutation();

COMMIT;

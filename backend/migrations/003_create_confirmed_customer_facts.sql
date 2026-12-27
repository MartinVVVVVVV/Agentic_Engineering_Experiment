CREATE TABLE confirmed_fact_snapshot (
    id uuid PRIMARY KEY,
    workspace_id uuid NOT NULL REFERENCES quote_workspace (id),
    workspace_version bigint NOT NULL CHECK (workspace_version >= 2),
    mode text NOT NULL CHECK (mode IN ('customer', 'prospect')),
    confirmed_age smallint CHECK (confirmed_age BETWEEN 0 AND 120),
    source text,
    source_version text,
    observed_at timestamptz,
    freshness text CHECK (freshness IN ('MISSING', 'FRESH', 'STALE')),
    confirmed_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (workspace_id, workspace_version),
    CHECK (
        (mode = 'prospect' AND source IS NULL AND source_version IS NULL AND observed_at IS NULL AND freshness IS NULL)
        OR
        (mode = 'customer' AND source IS NOT NULL AND source_version IS NOT NULL AND observed_at IS NOT NULL AND freshness IS NOT NULL)
    )
);

CREATE OR REPLACE FUNCTION reject_confirmed_fact_mutation() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'Confirmed fact snapshots are immutable';
END;
$$;

CREATE TRIGGER confirmed_fact_snapshot_immutable
BEFORE UPDATE OR DELETE ON confirmed_fact_snapshot
FOR EACH ROW EXECUTE FUNCTION reject_confirmed_fact_mutation();

CREATE TABLE customer_processing_exception (
    correlation_id uuid PRIMARY KEY,
    workspace_id uuid NOT NULL REFERENCES quote_workspace (id),
    operation text NOT NULL CHECK (operation IN ('customer_lookup', 'customer_confirmation')),
    occurred_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
    attempt smallint NOT NULL CHECK (attempt > 0),
    safe_code text NOT NULL CHECK (safe_code = 'CUSTOMER_UNAVAILABLE')
);

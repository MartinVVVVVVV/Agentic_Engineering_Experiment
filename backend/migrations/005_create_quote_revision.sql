BEGIN;

ALTER TABLE quote_product_session
    ADD CONSTRAINT quote_product_session_workspace_key UNIQUE (id, workspace_id);

CREATE TABLE quote_revision (
    id uuid PRIMARY KEY,
    session_id uuid NOT NULL,
    workspace_id uuid NOT NULL,
    snapshot_version bigint NOT NULL,
    request_key text NOT NULL,
    facts jsonb NOT NULL CHECK (jsonb_typeof(facts) = 'object'),
    outcome jsonb NOT NULL CHECK (
        outcome ? 'status' AND outcome ? 'provenance'
        AND (outcome ->> 'status') IS NOT NULL
        AND (outcome ->> 'status') IN ('QUOTED', 'INFORMATION_REQUIRED', 'REFERRAL_REQUIRED', 'UNAVAILABLE')
        AND (outcome ->> 'status' = 'QUOTED') = (outcome ? 'quote')
        AND jsonb_typeof(outcome -> 'provenance') = 'object'
    ),
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    FOREIGN KEY (session_id, workspace_id) REFERENCES quote_product_session (id, workspace_id),
    FOREIGN KEY (workspace_id, snapshot_version)
        REFERENCES confirmed_fact_snapshot (workspace_id, workspace_version),
    UNIQUE (session_id, request_key)
);

CREATE INDEX quote_revision_history_idx
    ON quote_revision (session_id, created_at DESC, id DESC);

CREATE FUNCTION reject_quote_revision_mutation() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'Quote revisions are immutable';
END;
$$;

CREATE TRIGGER quote_revision_immutable
BEFORE UPDATE OR DELETE ON quote_revision
FOR EACH ROW EXECUTE FUNCTION reject_quote_revision_mutation();

COMMIT;

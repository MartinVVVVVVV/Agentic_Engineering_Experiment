BEGIN;

ALTER TABLE quote_revision
    ADD CONSTRAINT quote_revision_session_key UNIQUE (id, session_id);

CREATE TABLE quote_preference (
    event_order bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    reference uuid NOT NULL UNIQUE,
    session_id uuid NOT NULL,
    revision_id uuid NOT NULL,
    actor_adviser_id text NOT NULL CHECK (actor_adviser_id <> ''),
    selected_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    request_id uuid NOT NULL,
    expected_preference uuid,
    FOREIGN KEY (revision_id, session_id) REFERENCES quote_revision (id, session_id),
    UNIQUE (session_id, request_id)
);

CREATE INDEX quote_preference_current_idx
    ON quote_preference (session_id, event_order DESC);

CREATE FUNCTION reject_quote_preference_mutation() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'Quote preferences are immutable';
END;
$$;

CREATE TRIGGER quote_preference_immutable
BEFORE UPDATE OR DELETE ON quote_preference
FOR EACH ROW EXECUTE FUNCTION reject_quote_preference_mutation();

COMMIT;

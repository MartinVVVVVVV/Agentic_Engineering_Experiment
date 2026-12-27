BEGIN;

CREATE TABLE life_release_event (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    release_id TEXT NOT NULL,
    manifest_sha256 TEXT NOT NULL CHECK (manifest_sha256 ~ '^[0-9a-f]{64}$'),
    operation TEXT NOT NULL CHECK (operation IN ('activate', 'rollback')),
    actor_id TEXT NOT NULL CHECK (actor_id <> ''),
    approval_ref TEXT NOT NULL CHECK (approval_ref <> ''),
    regression_ref TEXT NOT NULL CHECK (regression_ref <> ''),
    previous_event_id BIGINT REFERENCES life_release_event (id),
    occurred_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX life_release_event_history_idx
    ON life_release_event (release_id, manifest_sha256);

CREATE TABLE life_release_selection (
    id SMALLINT PRIMARY KEY CHECK (id = 1),
    active_event_id BIGINT REFERENCES life_release_event (id)
);

INSERT INTO life_release_selection (id) VALUES (1);

COMMIT;

BEGIN;

CREATE TABLE quote_workspace (
    id UUID PRIMARY KEY,
    owner_adviser_id TEXT NOT NULL CHECK (owner_adviser_id <> ''),
    status TEXT NOT NULL DEFAULT 'draft',
    draft_age SMALLINT CHECK (draft_age BETWEEN 0 AND 120),
    version BIGINT NOT NULL DEFAULT 1 CHECK (version > 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX quote_workspace_owner_created_idx
    ON quote_workspace (owner_adviser_id, created_at DESC, id DESC);

COMMIT;

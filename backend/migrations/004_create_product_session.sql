BEGIN;

CREATE TABLE quote_product_session (
    id uuid PRIMARY KEY,
    workspace_id uuid NOT NULL,
    snapshot_version bigint NOT NULL,
    product_id text NOT NULL CHECK (product_id <> ''),
    FOREIGN KEY (workspace_id, snapshot_version)
        REFERENCES confirmed_fact_snapshot (workspace_id, workspace_version),
    UNIQUE (workspace_id, snapshot_version, product_id)
);

COMMIT;

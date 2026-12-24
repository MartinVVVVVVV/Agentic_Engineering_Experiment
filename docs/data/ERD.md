# Living entity relationship diagram
RFC / revision: TBD | Last reviewed: TBD

Keep one version-controlled domain/logical model across stories; update here with each approved data-impact change. Replace the example with approved entities, cardinality, identifiers, ownership and constraints. Physical PostgreSQL schema/migrations or DynamoDB table definitions remain implementation artefacts.

```mermaid
erDiagram
    ENTITY_EXAMPLE ||--o{ RELATED_EXAMPLE : relates_to
```

Example only; not an approved data model. For DynamoDB, also record the relevant access patterns, partition/sort keys and indexes in the RFC or this file as necessary; an ERD alone does not specify a DynamoDB design.

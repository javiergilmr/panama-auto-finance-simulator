---
name: postgresql-data-modeling
description: Schema conventions and migration steps. Use when changing tables, constraints or indexes.
---

# Schema conventions

- `dim_*` hold current state, `fact_*` hold events. A price row is written only when the price changes.
- Money is `NUMERIC(12,2)`; times are `timestamptz`.
- Rules the data must always meet are constraints in the database, not only checks in Python.
- Every foreign key has an index.

# Changing the schema
1. Edit the model.
2. Generate the migration with the source mounted:
   `docker compose -f docker-compose.yml -f docker-compose.dev.yml run --rm migrate alembic -c backend/alembic.ini revision --autogenerate -m "message"`
3. Read and correct the generated file. Never edit a migration that has been released.
4. Run `scripts/test-backend.sh` and update the diagram in `docs/DATA_MODEL.md`.

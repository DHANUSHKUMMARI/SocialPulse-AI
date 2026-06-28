# Migrations Documentation

This document describes how to manage database schema migrations with **Alembic** in the SocialPulse AI project.

## Alembic Configuration
- The Alembic configuration lives in `alembic.ini` and the `alembic/` directory.
- The `sqlalchemy.url` is overridden at runtime by the `POSTGRES_URL` environment variable (set by the Testcontainers fixture).

## Typical Workflow
1. **Create a new revision**
   ```bash
   alembic revision -m "Add new column to fact_post"
   ```
2. **Edit the migration script** in `alembic/versions/` to implement the schema change.
3. **Upgrade the database**
   ```bash
   alembic upgrade head
   ```
4. **Downgrade (optional)**
   ```bash
   alembic downgrade -1
   ```

## Testing Migrations
- The integration test `tests/alembic/test_migration_verification.py` performs a full upgrade‑downgrade‑upgrade cycle against a temporary PostgreSQL container.
- Ensure Docker is available; otherwise the test is skipped.

## CI Integration
- The GitHub Actions workflow runs the Alembic smoke test after the PostgreSQL integration job.
- This guarantees that migrations remain valid in CI.

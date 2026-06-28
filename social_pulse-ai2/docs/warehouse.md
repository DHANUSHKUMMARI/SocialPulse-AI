# Warehouse Documentation

This document provides an overview of the data warehouse schema used by **SocialPulse AI**.

## Schema Overview
- **Dimension Tables**: `dim_platform`, `dim_category`, `dim_content_type`, `dim_date`
- **Fact Table**: `fact_post`
- **Staging Table**: `staging_post`
- **Metadata Tables**: `etl_run`, `stage_metrics`, `ingestion_log`

Each dimension table stores a unique key and descriptive attributes. The fact table references these dimensions via foreign keys and stores engineered metrics for each post.

## Primary Keys & Constraints
- Surrogate integer primary keys on all tables.
- Unique constraints on natural keys such as `canonical_id` in `fact_post`.
- Foreign key constraints enforce referential integrity across dimensions.

## Indexes
- Primary key indexes are automatically created.
- Additional indexes are defined in the Alembic migrations (e.g., indexes on `canonical_id`).

## Usage
The warehouse is accessed through the `social_pulse_ai.warehouse` module, which provides a SQLAlchemy engine via `connection.get_engine()` and a repository layer for CRUD operations.

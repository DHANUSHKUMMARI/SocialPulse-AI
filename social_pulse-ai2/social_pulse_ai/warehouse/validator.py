# -*- coding: utf-8 -*-
"""WarehouseValidator performs post‑load integrity checks.

It validates foreign‑key integrity, uniqueness of ``canonical_id`` within a run,
and row‑count consistency between the staging and fact tables. If any check fails,
it raises ``RuntimeError`` causing the pipeline to abort.
"""

import logging
from typing import Mapping
from sqlalchemy.orm import Session
from sqlalchemy import func

from .models import FactPost, StagingPost

logger = logging.getLogger(__name__)


class WarehouseValidator:
    """Validator for warehouse load integrity."""

    def validate(
        self,
        session: Session,
        run_id: str,
        expected_skip_counts: Mapping[str, int] | None = None,
    ) -> dict:
        """Run all checks for the specified ``run_id``.

        Args:
            session: SQLAlchemy session.
            run_id: Identifier of the ETL run.
            expected_skip_counts: Mapping of skip reasons to counts (e.g.,
                {"missing_dimension": 15, "duplicates": 2, "quality_gate": 0}).
                Used to verify expected row skips.
        """
        # Initialise expected skip counts with known categories
        defaults: dict[str, int] = {
            "missing_dimension": 0,
            "duplicates": 0,
            "quality_gate": 0,
            "validation": 0,
        }
        if expected_skip_counts:
            defaults.update(expected_skip_counts)
        expected_skip_counts = defaults

        # 1. No NULL foreign keys in FactPost for this run
        null_fk_count = (
            session.query(FactPost)
            .filter(FactPost.run_id == run_id)
            .filter(
                (FactPost.platform_key.is_(None))
                | (FactPost.category_key.is_(None))
                | (FactPost.content_type_key.is_(None))
                | (FactPost.date_key.is_(None))
            )
            .count()
        )
        if null_fk_count:
            raise RuntimeError(
                f"WarehouseValidator: {null_fk_count} FactPost rows have NULL foreign keys for run {run_id}."
            )

        # 2. Canonical ID uniqueness within this run
        duplicate_canonical = (
            session.query(FactPost.canonical_id)
            .filter(FactPost.run_id == run_id)
            .group_by(FactPost.canonical_id)
            .having(func.count() > 1)
            .count()
        )
        if duplicate_canonical:
            raise RuntimeError(
                f"WarehouseValidator: {duplicate_canonical} duplicate canonical_id values found for run {run_id}."
            )

        # 3. Row count consistency between staging and fact tables for this run
        staging_count = (
            session.query(func.count())
            .select_from(StagingPost)
            .filter(StagingPost.run_id == run_id)
            .scalar()
        )
        fact_count = (
            session.query(func.count())
            .select_from(FactPost)
            .filter(FactPost.run_id == run_id)
            .scalar()
        )
        # a) Fact rows must not exceed staging rows
        if fact_count > staging_count:
            raise RuntimeError(
                f"WarehouseValidator: fact rows ({fact_count}) exceed staging rows ({staging_count}) for run {run_id}."
            )

        actual_skipped = staging_count - fact_count
        expected_skipped = sum(expected_skip_counts.values())

        if actual_skipped != expected_skipped:
            raise RuntimeError(
                f"WarehouseValidator: expected {expected_skipped} skipped rows but observed {actual_skipped} for run {run_id}."
            )

        if actual_skipped > 0:
            logger.warning(
                "Warehouse load skipped %d rows (expected).",
                actual_skipped,
            )

        # Validation summary
        logger.info(
            "Warehouse validation passed | staging=%d | facts=%d | skipped=%d",
            staging_count,
            fact_count,
            actual_skipped,
        )

        # Return statistics for downstream use
        return {
            "staging_rows": staging_count,
            "fact_rows": fact_count,
            "rows_skipped": actual_skipped,
            "expected_skipped": expected_skipped,
            "status": "SUCCESS_WITH_WARNINGS" if actual_skipped else "SUCCESS",
        }

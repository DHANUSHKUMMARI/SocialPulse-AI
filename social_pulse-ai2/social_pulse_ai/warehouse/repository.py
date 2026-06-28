# -*- coding: utf-8 -*-
"""DataWarehouseRepository centralizes persistence operations for the warehouse.
It provides methods to create an ETL run record, upsert dimension tables,
load fact rows, and store stage metrics. Concurrency handling for
IntegrityError is built‑in.
"""

import uuid
from typing import Dict, Tuple, Any
import pandas as pd
from sqlalchemy.orm import Session

from .models import (
    ETLRun,
    StageMetrics,
)
from .dimension_loader import (
    upsert_platforms,
    upsert_categories,
    upsert_content_types,
    upsert_dates,
)
from .fact_loader import load_facts


class DataWarehouseRepository:
    """Repository abstraction for warehouse interactions.

    The repository groups related CRUD operations and isolates retry logic.
    """

    def __init__(self):
        pass

    def save_etl_run(
        self, session: Session, pipeline_version: str, dataset_version: str
    ) -> ETLRun:
        """Create and persist an ETLRun record; return the ORM instance."""
        run = ETLRun(
            run_id=str(uuid.uuid4()),
            pipeline_version=pipeline_version,
            dataset_version=dataset_version,
            started_at=pd.Timestamp.utcnow().to_pydatetime(),
        )
        session.add(run)
        session.flush()
        session.commit()
        return run

    def save_dimensions(
        self, session: Session, df: pd.DataFrame
    ) -> Tuple[Dict[str, int], Dict[str, int], Dict[str, int], Dict[Any, int]]:
        """Upsert all dimension tables and return their key mappings.
        Returns mappings in the order: platform, category, content_type, date.
        """
        platform_map = upsert_platforms(
            session, df["platform"].dropna().unique().tolist()
        )
        category_map = upsert_categories(
            session, df["category"].dropna().unique().tolist()
        )
        content_type_map = upsert_content_types(
            session, df["content_type"].dropna().unique().tolist()
        )
        dates = (
            pd.to_datetime(df["posted_at"], utc=True, errors="coerce")
            .dt.date.dropna()
            .unique()
            .tolist()
        )
        date_map = upsert_dates(session, dates)
        return platform_map, category_map, content_type_map, date_map

    def save_facts(
        self,
        session: Session,
        run_id: str,
        dimension_maps: Tuple[Dict[Any, int], ...],
        batch_size: int = 1000,
    ) -> dict:
        """Load FactPost rows for the given ``run_id`` using the fact loader.

        Returns a dictionary with detailed statistics:
        - ``inserted``: number of fact rows successfully inserted
        - ``missing_dimension``: rows skipped due to missing foreign keys
        - ``duplicates``: rows skipped due to duplicate key violations (currently always 0)
        - ``validation``: placeholder for validation‑related skips (currently always 0)
        """
        stats = load_facts(
            session,
            run_id=run_id,
            dimension_maps=dimension_maps,
            batch_size=batch_size,
        )
        # ``load_facts`` now returns a dict with the required keys.
        return stats

    def save_stage_metrics(
        self, session: Session, run_id: str, stage_name: str, metrics: dict
    ) -> None:
        """Persist StageMetrics for a given stage."""
        session.add(StageMetrics(run_id=run_id, stage_name=stage_name, metrics=metrics))

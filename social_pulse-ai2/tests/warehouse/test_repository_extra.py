# -*- coding: utf-8 -*-
"""Additional tests for DataWarehouseRepository.
Covers:
- Transaction rollback on IntegrityError
- Empty dataframe handling in save_dimensions
- Duplicate upserts do not create extra rows
- Failed commit propagation
"""

import datetime
import pytest
from unittest.mock import patch
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from social_pulse_ai.warehouse.models import (
    Base,
    DimPlatform,
    DimCategory,
    DimContentType,
    DimDate,
    StagingPost,
    FactPost,
)
from social_pulse_ai.warehouse.repository import DataWarehouseRepository
from social_pulse_ai.warehouse.dimension_loader import (
    upsert_platforms,
    upsert_categories,
    upsert_content_types,
    upsert_dates,
)


@pytest.fixture(scope="function")
def session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    sess = Session()
    yield sess
    sess.close()


def test_transaction_rollback_on_integrity_error(session):
    repo = DataWarehouseRepository()
    run = repo.save_etl_run(session, pipeline_version="v1", dataset_version="d1")
    dim_maps = (
        upsert_platforms(session, ["p"]),
        upsert_categories(session, ["c"]),
        upsert_content_types(session, ["t"]),
        upsert_dates(session, [datetime.date(2023, 1, 1)]),
    )
    # Insert a good staging row
    good = StagingPost(
        run_id=run.run_id,
        canonical_id="c_good",
        platform="p",
        category="c",
        content_type="t",
        posted_at=datetime.datetime(2023, 1, 1, 0, 0),
        platform_post_id="pp_good",
    )
    session.add(good)
    # Insert a duplicate canonical_id to trigger IntegrityError on fact insert
    dup = StagingPost(
        run_id=run.run_id,
        canonical_id="c_good",
        platform="p",
        category="c",
        content_type="t",
        posted_at=datetime.datetime(2023, 1, 1, 0, 0),
        platform_post_id="pp_dup",
    )
    session.add(dup)
    session.flush()
    stats = repo.save_facts(session, run.run_id, dim_maps, batch_size=2)
    assert stats["duplicates"] == 1
    # Simulate a failure that forces a rollback of the whole transaction
    session.rollback()
    assert session.query(FactPost).count() == 0


def test_save_dimensions_empty_dataframe(session):
    repo = DataWarehouseRepository()
    import pandas as pd

    empty_df = pd.DataFrame(
        columns=["platform", "category", "content_type", "posted_at"]
    )
    platform_map, category_map, ct_map, date_map = repo.save_dimensions(
        session, empty_df
    )
    assert platform_map == {}
    assert category_map == {}
    assert ct_map == {}
    assert date_map == {}


def test_duplicate_upserts_do_not_create_extra_rows(session):
    repo = DataWarehouseRepository()
    # First upsert
    df1 = __import__("pandas").DataFrame(
        {
            "platform": ["p"],
            "category": ["c"],
            "content_type": ["t"],
            "posted_at": [datetime.datetime(2023, 1, 1)],
        }
    )
    maps1 = repo.save_dimensions(session, df1)
    # Second upsert with same values
    df2 = __import__("pandas").DataFrame(
        {
            "platform": ["p"],
            "category": ["c"],
            "content_type": ["t"],
            "posted_at": [datetime.datetime(2023, 1, 1)],
        }
    )
    maps2 = repo.save_dimensions(session, df2)
    # Ensure no duplicate rows exist in any dimension table
    assert session.query(DimPlatform).count() == 1
    assert session.query(DimCategory).count() == 1
    assert session.query(DimContentType).count() == 1
    assert session.query(DimDate).count() == 1
    # Maps should be identical
    assert maps1 == maps2


def test_failed_commit_propagates_exception(session):
    repo = DataWarehouseRepository()
    # Patch session.commit to raise an exception
    with patch.object(session, "commit", side_effect=Exception("Commit failed")):
        with pytest.raises(Exception, match="Commit failed"):
            repo.save_etl_run(session, pipeline_version="v1", dataset_version="d1")

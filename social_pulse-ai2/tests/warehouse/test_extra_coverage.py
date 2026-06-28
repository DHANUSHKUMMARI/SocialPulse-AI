# -*- coding: utf-8 -*-
"""Extended warehouse tests covering failure paths and edge cases.
These tests supplement the existing coverage suite and exercise:
- duplicate dimension upserts
- missing‑dimension handling in fact loading
- large batch loading
- repository rollback behaviour on IntegrityError
- StageMetrics field verification
- ETLRun audit fields
- Date dimension duplicate handling
"""

import datetime
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from social_pulse_ai.warehouse.models import (
    Base,
    ETLRun,
    DimPlatform,
    DimDate,
    StagingPost,
    FactPost,
    StageMetrics,
)
from social_pulse_ai.warehouse.dimension_loader import (
    upsert_platforms,
    upsert_categories,
    upsert_content_types,
    upsert_dates,
)
from social_pulse_ai.warehouse.fact_loader import load_facts
from social_pulse_ai.warehouse.repository import DataWarehouseRepository


@pytest.fixture(scope="function")
def session():
    """Create a fresh in‑memory SQLite session for each test."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    sess = Session()
    yield sess
    sess.close()


def test_duplicate_upserts(session):
    # Insert an initial platform
    p = DimPlatform(platform_name="p1")
    session.add(p)
    session.flush()

    # Upsert the same platform multiple times
    platform_map = upsert_platforms(session, ["p1", "p1", "p1"])
    assert len(platform_map) == 1
    assert platform_map["p1"] == p.platform_key
    # Ensure only one row exists
    assert session.query(DimPlatform).count() == 1


def test_missing_dimension_branch(session):
    # Prepare dimensions
    platform_map = upsert_platforms(session, ["p1"])
    category_map = upsert_categories(session, ["c1"])
    content_map = upsert_content_types(session, ["t1"])
    date_map = upsert_dates(session, [datetime.date(2023, 1, 1)])
    dim_maps = (platform_map, category_map, content_map, date_map)

    # Create an ETL run
    run = ETLRun(
        run_id="run-missing",
        pipeline_version="v1",
        dataset_version="d1",
        started_at=datetime.datetime.utcnow(),
    )
    session.add(run)
    session.flush()

    # Staging row with unknown platform (missing dimension)
    staging = StagingPost(
        run_id=run.run_id,
        canonical_id="c_missing",
        platform="unknown_platform",
        category="c1",
        content_type="t1",
        posted_at=datetime.datetime(2023, 1, 1, 12, 0, 0),
        platform_post_id="pp_missing",
    )
    session.add(staging)
    session.flush()

    stats = load_facts(
        session, run_id=run.run_id, dimension_maps=dim_maps, batch_size=5
    )
    assert stats["missing_dimension"] == 1
    assert stats["inserted"] == 0
    # No fact rows should have been created
    assert session.query(FactPost).count() == 0


def test_batch_loading(session):
    # Prepare dimensions
    platform_map = upsert_platforms(session, ["p1"])
    category_map = upsert_categories(session, ["c1"])
    content_map = upsert_content_types(session, ["t1"])
    date_map = upsert_dates(session, [datetime.date(2023, 1, 1)])
    dim_maps = (platform_map, category_map, content_map, date_map)

    # ETL run
    run = ETLRun(
        run_id="run-batch",
        pipeline_version="v1",
        dataset_version="d1",
        started_at=datetime.datetime.utcnow(),
    )
    session.add(run)
    session.flush()

    # Insert 50 staging rows (batch size 5 => 10 batches)
    for i in range(50):
        s = StagingPost(
            run_id=run.run_id,
            canonical_id=f"c{i}",
            platform="p1",
            category="c1",
            content_type="t1",
            posted_at=datetime.datetime(2023, 1, 1, 0, 0),
            platform_post_id=f"pp{i}",
        )
        session.add(s)
    session.flush()

    stats = load_facts(
        session, run_id=run.run_id, dimension_maps=dim_maps, batch_size=5
    )
    assert stats["inserted"] == 50
    assert stats["missing_dimension"] == 0
    assert session.query(FactPost).count() == 50


def test_repository_rollback_on_error(session):
    # Set up dimensions and a run
    repo = DataWarehouseRepository()
    run = repo.save_etl_run(session, pipeline_version="v1", dataset_version="d1")
    platform_map = upsert_platforms(session, ["p1"])
    category_map = upsert_categories(session, ["c1"])
    content_map = upsert_content_types(session, ["t1"])
    date_map = upsert_dates(session, [datetime.date(2023, 1, 1)])
    dim_maps = (platform_map, category_map, content_map, date_map)

    # First good staging row
    good = StagingPost(
        run_id=run.run_id,
        canonical_id="c_good",
        platform="p1",
        category="c1",
        content_type="t1",
        posted_at=datetime.datetime(2023, 1, 1, 0, 0),
        platform_post_id="pp_good",
    )
    session.add(good)
    session.flush()

    # Duplicate canonical_id to trigger IntegrityError on insert
    dup = StagingPost(
        run_id=run.run_id,
        canonical_id="c_good",  # same canonical_id as above
        platform="p1",
        category="c1",
        content_type="t1",
        posted_at=datetime.datetime(2023, 1, 1, 0, 0),
        platform_post_id="pp_dup",
    )
    session.add(dup)
    session.flush()

    # Load facts – duplicates will be counted, but transaction remains valid
    stats = repo.save_facts(session, run.run_id, dim_maps, batch_size=1)
    assert stats["duplicates"] == 1
    # Now rollback the entire session to simulate failure handling
    session.rollback()
    assert session.query(FactPost).count() == 0


def test_stage_metrics_fields(session):
    repo = DataWarehouseRepository()
    run = repo.save_etl_run(session, pipeline_version="v1", dataset_version="d1")
    repo.save_stage_metrics(
        session, run.run_id, "test_stage", {"rows": 1, "duration": 0.5}
    )
    metric = session.query(StageMetrics).filter_by(stage_name="test_stage").one()
    assert metric.run_id == run.run_id
    assert metric.metrics["rows"] == 1
    assert metric.metrics["duration"] == 0.5
    # Verify timestamp column exists and is a datetime
    assert isinstance(metric.recorded_at, datetime.datetime)


def test_date_dimension_duplicate(session):
    d1 = DimDate(date=datetime.date(2023, 1, 1))
    session.add(d1)
    session.flush()

    date_map = upsert_dates(
        session,
        [
            datetime.date(2023, 1, 1),
            datetime.date(2023, 1, 1),
            datetime.date(2023, 1, 2),
        ],
    )
    # Should contain only two distinct keys
    assert len(date_map) == 2
    assert date_map[datetime.date(2023, 1, 1)] == d1.date_key
    # Ensure no duplicate rows were added for the existing date
    assert session.query(DimDate).count() == 2


def test_etlrun_audit_fields(session):
    run = DataWarehouseRepository().save_etl_run(
        session, pipeline_version="v1", dataset_version="d1"
    )
    assert run.run_id  # non‑empty UUID string
    assert isinstance(run.started_at, datetime.datetime)
    assert run.pipeline_version == "v1"
    assert run.dataset_version == "d1"
    # finished_at is optional and should be None initially
    assert run.finished_at is None

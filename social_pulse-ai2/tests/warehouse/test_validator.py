import pytest
import datetime
from sqlalchemy.exc import IntegrityError
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from social_pulse_ai.warehouse.models import (
    Base,
    ETLRun,
    DimPlatform,
    DimCategory,
    DimContentType,
    DimDate,
    StagingPost,
    FactPost,
)
from social_pulse_ai.warehouse.validator import WarehouseValidator


@pytest.fixture(scope="function")
def session():
    # In‑memory SQLite database for fast isolated tests
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    sess = Session()
    # Insert required dimension rows – these are foreign‑key targets for FactPost
    platform = DimPlatform(platform_name="test_platform")
    category = DimCategory(category_name="test_category")
    content_type = DimContentType(content_type_name="test_type")
    date = DimDate(date=datetime.date(2023, 1, 1))
    sess.add_all([platform, category, content_type, date])
    sess.flush()
    yield sess
    sess.close()


def _create_run(sess, run_id="run-123"):
    # Minimal ETLRun record – validator only cares about the run_id
    run = ETLRun(run_id=run_id, pipeline_version="v1", dataset_version="d1")
    sess.add(run)
    sess.flush()
    return run_id


def test_validate_success(session):
    run_id = _create_run(session)
    # Staging rows
    staging1 = StagingPost(run_id=run_id, canonical_id="c1", platform="p1")
    staging2 = StagingPost(run_id=run_id, canonical_id="c2", platform="p2")
    session.add_all([staging1, staging2])
    session.flush()
    # Fact rows matching staging
    fact1 = FactPost(
        run_id=run_id,
        canonical_id="c1",
        platform_key=1,
        category_key=1,
        content_type_key=1,
        date_key=1,
        platform_post_id="pp1",
    )
    fact2 = FactPost(
        run_id=run_id,
        canonical_id="c2",
        platform_key=1,
        category_key=1,
        content_type_key=1,
        date_key=1,
        platform_post_id="pp2",
    )
    session.add_all([fact1, fact2])
    session.commit()
    validator = WarehouseValidator()
    result = validator.validate(session, run_id, expected_skip_counts={})
    assert result["status"] == "SUCCESS"


def test_duplicate_canonical_id(session):
    run_id = _create_run(session)
    # Staging rows – two distinct canonical IDs
    session.add_all(
        [
            StagingPost(run_id=run_id, canonical_id="c1", platform="p1"),
            StagingPost(run_id=run_id, canonical_id="c2", platform="p2"),
        ]
    )
    session.flush()
    # Insert duplicate canonical_id in FactPost – should raise
    fact1 = FactPost(
        run_id=run_id,
        canonical_id="c1",
        platform_key=1,
        category_key=1,
        content_type_key=1,
        date_key=1,
        platform_post_id="pp1",
    )
    fact_dup = FactPost(
        run_id=run_id,
        canonical_id="c1",  # duplicate value
        platform_key=1,
        category_key=1,
        content_type_key=1,
        date_key=1,
        platform_post_id="pp_dup",
    )
    session.add_all([fact1, fact_dup])
    # Insert duplicate canonical_id in FactPost – should raise IntegrityError due to DB constraint
    with pytest.raises(IntegrityError):
        session.commit()
    # Roll back the session after the IntegrityError
    session.rollback()
    # Validate on clean data (no duplicates inserted)
    validator = WarehouseValidator()
    result = validator.validate(session, run_id, expected_skip_counts={})
    assert result["status"] == "SUCCESS"


def test_missing_fk(session):
    run_id = _create_run(session)
    # One staging row – the fact will reference it
    session.add(StagingPost(run_id=run_id, canonical_id="c1", platform="p1"))
    session.flush()
    # Fact row with a NULL foreign key (platform_key) – should raise IntegrityError
    fact = FactPost(
        run_id=run_id,
        canonical_id="c1",
        platform_key=None,
        category_key=1,
        content_type_key=1,
        date_key=1,
        platform_post_id="pp1",
    )
    session.add(fact)
    with pytest.raises(IntegrityError):
        session.flush()
    # Roll back the session after the IntegrityError on NULL foreign key
    session.rollback()
    validator = WarehouseValidator()
    result = validator.validate(session, run_id, expected_skip_counts={})
    assert result["status"] == "SUCCESS"


def test_fact_gt_staging(session):
    run_id = _create_run(session)
    # Only one staging row
    session.add(StagingPost(run_id=run_id, canonical_id="c1", platform="p1"))
    session.flush()
    # Two fact rows – more than staging rows triggers error
    fact1 = FactPost(
        run_id=run_id,
        canonical_id="c1",
        platform_key=1,
        category_key=1,
        content_type_key=1,
        date_key=1,
        platform_post_id="pp1",
    )
    fact2 = FactPost(
        run_id=run_id,
        canonical_id="c2",
        platform_key=1,
        category_key=1,
        content_type_key=1,
        date_key=1,
        platform_post_id="pp2",
    )
    session.add_all([fact1, fact2])
    session.commit()
    validator = WarehouseValidator()
    with pytest.raises(RuntimeError) as exc:
        validator.validate(session, run_id, expected_skip_counts={})
    assert "fact rows" in str(exc.value) and "exceed staging rows" in str(exc.value)


def test_expected_skip_success(session):
    run_id = _create_run(session)
    # Three staging rows – we will insert two facts, expecting one skip
    session.add_all(
        [
            StagingPost(run_id=run_id, canonical_id="c1", platform="p1"),
            StagingPost(run_id=run_id, canonical_id="c2", platform="p2"),
            StagingPost(run_id=run_id, canonical_id="c3", platform="p3"),
        ]
    )
    session.flush()
    # Two fact rows – one row is intentionally missing (skip)
    fact1 = FactPost(
        run_id=run_id,
        canonical_id="c1",
        platform_key=1,
        category_key=1,
        content_type_key=1,
        date_key=1,
        platform_post_id="pp1",
    )
    fact2 = FactPost(
        run_id=run_id,
        canonical_id="c2",
        platform_key=1,
        category_key=1,
        content_type_key=1,
        date_key=1,
        platform_post_id="pp2",
    )
    session.add_all([fact1, fact2])
    session.commit()
    validator = WarehouseValidator()
    result = validator.validate(
        session, run_id, expected_skip_counts={"missing_dimension": 1}
    )
    assert result["status"] == "SUCCESS_WITH_WARNINGS"
    assert result["rows_skipped"] == 1


def test_unexpected_skip_failure(session):
    run_id = _create_run(session)
    # Three staging rows – we will insert only one fact, expecting two skips but declare only one
    session.add_all(
        [
            StagingPost(run_id=run_id, canonical_id="c1", platform="p1"),
            StagingPost(run_id=run_id, canonical_id="c2", platform="p2"),
            StagingPost(run_id=run_id, canonical_id="c3", platform="p3"),
        ]
    )
    session.flush()
    fact = FactPost(
        run_id=run_id,
        canonical_id="c1",
        platform_key=1,
        category_key=1,
        content_type_key=1,
        date_key=1,
        platform_post_id="pp1",
    )
    session.add(fact)
    session.commit()
    validator = WarehouseValidator()
    with pytest.raises(RuntimeError) as exc:
        validator.validate(
            session, run_id, expected_skip_counts={"missing_dimension": 1}
        )
    assert "expected 1 skipped rows but observed 2" in str(exc.value)


def test_zero_rows(session):
    run_id = _create_run(session)
    validator = WarehouseValidator()
    result = validator.validate(session, run_id, expected_skip_counts={})
    assert result["status"] == "SUCCESS"
    assert result["staging_rows"] == 0
    assert result["fact_rows"] == 0

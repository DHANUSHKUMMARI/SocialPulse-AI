import pytest
import pandas as pd
from unittest.mock import MagicMock, patch
from sqlalchemy.exc import OperationalError

from social_pulse_ai.warehouse.loader import WarehouseLoaderStage, StageStatus
from social_pulse_ai.etl.context import PipelineContext


class DummyContext(PipelineContext):
    def __init__(self):
        self.pipeline_version = "test-pipeline"
        self.dataset_version = "test-dataset"
        self.dataframe = pd.DataFrame()
        self.logger = MagicMock()
        self.metadata = {}
        self.metrics = {}


class DummyOrig:
    def __init__(self, pgcode=None, sqlstate=None):
        self.pgcode = pgcode
        self.sqlstate = sqlstate


def make_fake_session(raise_on_first=False, pgcode=None, sqlstate=None):
    """Factory returning a FakeSession class.
    If raise_on_first is True, the first call to begin() will raise an OperationalError
    with the provided pgcode/sqlstate. Subsequent calls succeed.
    """
    call = {"attempt": 0}

    class FakeSession:
        def __init__(self):
            pass

        def begin(self):
            if raise_on_first and call["attempt"] == 0:
                call["attempt"] += 1
                orig = DummyOrig(pgcode=pgcode, sqlstate=sqlstate)
                raise OperationalError("temporary", None, orig)
            return self

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def close(self):
            pass

        def rollback(self):
            pass

    return FakeSession()


def test_loader_retry_with_retryable_sqlstate(monkeypatch):
    """Loader should retry when OperationalError has a retryable SQLSTATE (e.g., 40001)."""
    context = DummyContext()
    loader = WarehouseLoaderStage()

    # Mock repository and validator to avoid DB interactions
    mock_repo = MagicMock()
    mock_repo.save_dimensions.return_value = ({}, {}, {}, {})
    mock_repo.save_facts.return_value = {
        "inserted": 1,
        "missing_dimension": 0,
        "duplicates": 0,
        "validation": 0,
    }
    mock_repo.save_stage_metrics.return_value = None
    loader.repo = mock_repo

    mock_validator = MagicMock()
    mock_validator.validate.return_value = {
        "status": "SUCCESS",
        "staging_rows": 1,
        "fact_rows": 1,
        "rows_skipped": 0,
    }
    loader.validator = mock_validator

    # Stub _stage_data to avoid actual DB work
    monkeypatch.setattr(loader, "_stage_data", lambda session, df, run_id: 0)

    # Patch SessionLocal to use our fake session that raises on first attempt with retryable pgcode
    with patch(
        "social_pulse_ai.warehouse.loader.SessionLocal",
        side_effect=lambda: make_fake_session(raise_on_first=True, pgcode="40001"),
    ):
        result_context = loader.run(context)

    # Verify retry count recorded as 1 and overall success
    assert result_context.metrics[loader.name]["retry_count"] == 1
    assert result_context.metrics[loader.name]["status"] == StageStatus.SUCCESS.value


def test_loader_no_retry_on_non_retryable_sqlstate(monkeypatch):
    """Loader should not retry when OperationalError has a non‑retryable SQLSTATE (e.g., 23505)."""
    context = DummyContext()
    loader = WarehouseLoaderStage()

    # Mock repo/validator as before
    mock_repo = MagicMock()
    mock_repo.save_dimensions.return_value = ({}, {}, {}, {})
    mock_repo.save_facts.return_value = {
        "inserted": 1,
        "missing_dimension": 0,
        "duplicates": 0,
        "validation": 0,
    }
    mock_repo.save_stage_metrics.return_value = None
    loader.repo = mock_repo

    mock_validator = MagicMock()
    mock_validator.validate.return_value = {
        "status": "SUCCESS",
        "staging_rows": 1,
        "fact_rows": 1,
        "rows_skipped": 0,
    }
    loader.validator = mock_validator

    monkeypatch.setattr(loader, "_stage_data", lambda session, df, run_id: 0)

    # Patch SessionLocal to raise a non‑retryable error on first attempt
    with patch(
        "social_pulse_ai.warehouse.loader.SessionLocal",
        side_effect=lambda: make_fake_session(raise_on_first=True, pgcode="23505"),
    ):
        with pytest.raises(OperationalError):
            loader.run(context)

    # Ensure no retry metric was set
    assert "retry_count" not in context.metrics.get(loader.name, {})

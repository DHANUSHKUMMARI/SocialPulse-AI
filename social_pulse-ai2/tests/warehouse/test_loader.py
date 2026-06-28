import pandas as pd
from sqlalchemy.exc import OperationalError
from unittest.mock import MagicMock, patch

from social_pulse_ai.warehouse.loader import WarehouseLoaderStage, StageStatus
from social_pulse_ai.etl.context import PipelineContext


class DummyContext(PipelineContext):
    def __init__(self):
        # Minimal required attributes
        self.pipeline_version = "test-pipeline"
        self.dataset_version = "test-dataset"
        self.dataframe = pd.DataFrame()
        self.logger = MagicMock()
        self.metadata = {}
        self.metrics = {}


def test_loader_success(monkeypatch):
    """Loader should run successfully and record metrics."""
    context = DummyContext()
    loader = WarehouseLoaderStage()

    # Mock repository methods to avoid DB interactions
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

    # Mock validator to return a successful validation dict
    mock_validator = MagicMock()
    mock_validator.validate.return_value = {
        "status": "SUCCESS",
        "staging_rows": 1,
        "fact_rows": 1,
        "rows_skipped": 0,
    }
    loader.validator = mock_validator

    # Patch the internal _stage_data to do nothing and return 0 rows inserted
    monkeypatch.setattr(loader, "_stage_data", lambda session, df, run_id: 0)

    # Run the loader
    result_context = loader.run(context)

    # Verify that metrics were recorded
    assert "warehouse_loader" in result_context.metadata
    loader_metrics = result_context.metadata["warehouse_loader"].metadata[
        "loader_metrics"
    ]
    assert loader_metrics["rows_inserted"] == 0
    assert loader_metrics["fact_rows_loaded"] == 1
    assert result_context.metrics[loader.name]["status"] == StageStatus.SUCCESS.value


def test_loader_retry(monkeypatch):
    """Loader should retry on a transient OperationalError and succeed."""
    context = DummyContext()
    loader = WarehouseLoaderStage()

    # Mock repository and validator as in the success test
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

    # Simulate OperationalError on the first session.begin() call
    call_count = {"attempt": 0}

    def fake_session_local():
        class FakeSession:
            def __init__(self):
                pass

            def begin(self):
                if call_count["attempt"] == 0:
                    call_count["attempt"] += 1
                    raise OperationalError("temporary", None, None)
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

    # Patch SessionLocal used in loader.run
    with patch(
        "social_pulse_ai.warehouse.loader.SessionLocal", side_effect=fake_session_local
    ):
        result_context = loader.run(context)

    # Ensure that a retry was recorded
    assert result_context.metrics[loader.name]["retry_count"] == 1
    assert result_context.metrics[loader.name]["status"] == StageStatus.SUCCESS.value

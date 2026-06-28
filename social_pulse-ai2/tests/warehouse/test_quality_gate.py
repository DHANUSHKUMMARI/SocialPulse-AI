import pandas as pd
import pytest
from social_pulse_ai.warehouse.quality_gate import QualityGateStage
from social_pulse_ai.etl.context import PipelineContext


class DummyLogger:
    def info(self, *args, **kwargs):
        pass

    def exception(self, *args, **kwargs):
        pass

    def warning(self, *args, **kwargs):
        pass


class DummyContext(PipelineContext):
    def __init__(self):
        self.logger = DummyLogger()
        self.dataframe = pd.DataFrame()
        self.metadata = {}
        self.stage = None

    def set_stage(self, name):
        self.stage = name

    def log_warning(self, msg):
        self.logger.warning(msg)


@pytest.fixture
def context():
    return DummyContext()


def test_nan_detection(context):
    df = pd.DataFrame({"col1": [1, None], "viral_score": [None, None]})
    context.dataframe = df
    stage = QualityGateStage()
    with pytest.raises(RuntimeError):
        stage.run(context)


def test_infinite_detection(context):
    df = pd.DataFrame({"col1": [1, float("inf")], "viral_score": [1, 2]})
    context.dataframe = df
    stage = QualityGateStage()
    with pytest.raises(RuntimeError):
        stage.run(context)


def test_percentile_range(context):
    df = pd.DataFrame(
        {"views_percentile": [0.5, 1.2], "engagement_rate_percentile": [0.3, 0.7]}
    )
    context.dataframe = df
    stage = QualityGateStage()
    with pytest.raises(RuntimeError):
        stage.run(context)


def test_canonical_unique(context):
    df = pd.DataFrame({"canonical_id": ["a", "a"]})
    context.dataframe = df
    stage = QualityGateStage()
    with pytest.raises(RuntimeError):
        stage.run(context)


def test_feature_metrics_match(context):
    df = pd.DataFrame({"canonical_id": ["a"], "new_feature": [1]})
    context.dataframe = df
    context.metadata["feature_engineering"] = {
        "input_columns": ["canonical_id"],
        "derived_features": ["new_feature"],
    }
    stage = QualityGateStage()
    result = stage.run(context)
    assert result.metadata["quality_gate"].status == "completed"

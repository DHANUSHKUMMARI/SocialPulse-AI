import pytest
from social_pulse_ai.etl.orchestrator import ETLPipeline
from social_pulse_ai.etl.stages.bronze import BronzeStage
from social_pulse_ai.etl.stages.validation import ValidationStage
from social_pulse_ai.etl.stages.cleaning import CleaningStage
from social_pulse_ai.etl.stages.normalization import NormalizationStage
from social_pulse_ai.etl.stages.feature_engineering import FeatureEngineeringStage
from social_pulse_ai.warehouse.loader import WarehouseLoaderStage
from social_pulse_ai.etl.context import PipelineContext


@pytest.mark.integration
@pytest.mark.postgres
def test_indexes_exist(engine, sample_posts_df, get_inspector):
    """Run the ETL pipeline and verify that expected indexes are created on the fact table.
    The test is skipped when Docker is unavailable via the conftest hook.
    """
    context = PipelineContext(dataframe=sample_posts_df, dataset_version="test")
    pipeline = ETLPipeline(
        stages=[
            BronzeStage(),
            ValidationStage(),
            CleaningStage(),
            NormalizationStage(),
            FeatureEngineeringStage(),
            WarehouseLoaderStage(),
        ]
    )
    pipeline.run(context)
    inspector = get_inspector(engine)
    indexes = inspector.get_indexes("fact_post")
    index_names = {idx["name"] for idx in indexes}
    # Example expected indexes – adjust to match actual schema creation logic
    assert any("platform_key" in name for name in index_names)
    assert any("category_key" in name for name in index_names)
    assert any("content_type_key" in name for name in index_names)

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
def test_foreign_key_constraints(engine, sample_posts_df, get_inspector):
    """Run the full pipeline and verify that foreign‑key constraints are present.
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
    # Example foreign key from fact_post.platform_id -> dim_platform.id
    fks = inspector.get_foreign_keys("fact_post")
    fk_names = {fk["referred_table"] for fk in fks}
    assert "dim_platform" in fk_names
    assert "dim_topic" in fk_names
    assert "dim_content_type" in fk_names

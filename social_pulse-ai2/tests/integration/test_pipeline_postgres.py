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
def test_full_etl_pipeline_postgres(engine, sample_posts_df):
    """Run the complete ETL pipeline against PostgreSQL and verify tables are populated."""
    # Build context with deterministic sample data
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
    result_context = pipeline.run(context)
    # After successful run, check that fact table has rows
    insp = get_inspector(engine)
    # Verify fact table exists
    assert "fact_post" in insp.get_table_names()
    # Verify at least one dimension entry exists (platforms)
    platforms = insp.get_table_names()
    assert "dim_platform" in platforms
    # Simple row count check via raw SQL
    with engine.connect() as conn:
        count = conn.execute("SELECT COUNT(*) FROM fact_post").scalar()
        assert count > 0
